"""Render and recognize document images in memory using local CPU engines."""
import base64
from contextlib import nullcontext
from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
import json
from math import isfinite
import os
import re
from statistics import median
import struct
import subprocess
from threading import Lock

from PIL import Image, ImageFilter, ImageOps

MAX_IMAGE_PIXELS = 25_000_000
OCR_SIDE = 2400
OCR_LOCK = Lock()
SPACE_TOKEN_PATTERN = re.compile(r"[A-Za-z]{18,}")

_WIN_OCR_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function Await($WinRtTask, $ResultType) {
    $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
    $netTask = $asTask.Invoke($null, @($WinRtTask))
    $netTask.Wait(-1) | Out-Null
    $netTask.Result
}
[Windows.Globalization.Language, Windows.Globalization, ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime] | Out-Null
[Windows.Storage.Streams.DataWriter, Windows.Storage.Streams, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime] | Out-Null
[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null

$ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('en-US'))
if (-not $ocr) { $ocr = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if (-not $ocr) { throw 'Windows OCR unavailable' }

$stdin = [Console]::OpenStandardInput()
$reader = New-Object System.IO.BinaryReader($stdin)
Write-Output 'READY'
[Console]::Out.Flush()

while ($true) {
    try {
        $len = $reader.ReadInt32()
    } catch { break }
    if ($len -le 0) { break }
    $bytes = $reader.ReadBytes($len)
    if ($bytes.Length -ne $len) { break }
    $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
    $writer = New-Object Windows.Storage.Streams.DataWriter($stream)
    $writer.WriteBytes($bytes)
    $null = Await ($writer.StoreAsync()) ([uint32])
    $writer.DetachStream() | Out-Null
    $writer.Dispose()
    $stream.Seek(0)
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bmp = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $res = Await ($ocr.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $bmp.Dispose()
    $stream.Dispose()
    $lines = @()
    foreach ($line in $res.Lines) {
        $words = @()
        foreach ($word in $line.Words) {
            $r = $word.BoundingRect
            $words += @{ t = $word.Text; x = $r.X; y = $r.Y; w = $r.Width; h = $r.Height }
        }
        $lines += ,$words
    }
    $payload = @{ angle = $res.TextAngle; lines = $lines } | ConvertTo-Json -Depth 5 -Compress
    Write-Output $payload
    [Console]::Out.Flush()
}
"""


class OcrError(ValueError):
    pass


class _WinOcrSession:
    """Persistent in-memory Windows.Media.Ocr worker with zero temp files."""

    def __init__(self):
        self._proc: subprocess.Popen | None = None
        self._unavailable = os.name != "nt"

    def close(self):
        proc, self._proc = self._proc, None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.write(struct.pack("<i", 0))
                proc.stdin.flush()
                proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=1.0)
        except Exception:
            proc.kill()
            proc.wait(timeout=1.0)

    def _ensure(self):
        if self._unavailable:
            return None
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        encoded = base64.b64encode(_WIN_OCR_SCRIPT.encode("utf-16-le")).decode("ascii")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            ready = proc.stdout.readline().decode("utf-8", errors="replace").strip() if proc.stdout else ""
            if ready != "READY":
                proc.kill()
                proc.wait(timeout=1.0)
                self._unavailable = True
                return None
            self._proc = proc
            return proc
        except OSError:
            self._unavailable = True
            return None

    def recognize(self, image: Image.Image) -> dict | None:
        proc = self._ensure()
        if proc is None or proc.stdin is None or proc.stdout is None:
            return None
        buf = BytesIO()
        try:
            image.save(buf, format="BMP")
            raw = buf.getvalue()
        finally:
            buf.close()
        try:
            proc.stdin.write(struct.pack("<i", len(raw)))
            proc.stdin.write(raw)
            proc.stdin.flush()
            line = proc.stdout.readline().decode("utf-8", errors="replace")
            if not line:
                self.close()
                return None
            return json.loads(line)
        except (OSError, ValueError):
            self.close()
            return None


_WIN_OCR = _WinOcrSession()


def close_ocr_backends():
    _WIN_OCR.close()


def _reconstruct_win_lines(lines_data: list) -> str:
    words = [w for line in lines_data for w in line if w.get("t")]
    if not words:
        return ""
    med_h = max(8.0, median(w["h"] for w in words))
    words.sort(key=lambda w: w["y"] + w["h"] / 2)
    rows = []
    for word in words:
        yc = word["y"] + word["h"] / 2
        if not rows or abs(yc - rows[-1]["yc"]) > 0.55 * med_h:
            rows.append({"yc": yc, "items": [word]})
        else:
            row = rows[-1]
            row["items"].append(word)
            row["yc"] = sum(item["y"] + item["h"] / 2 for item in row["items"]) / len(row["items"])

    prepared = []
    for row in rows:
        items = sorted(row["items"], key=lambda w: w["x"])
        top = min(w["y"] for w in items)
        bottom = max(w["y"] + w["h"] for w in items)
        parts = []
        for idx, word in enumerate(items):
            if idx == 0:
                parts.append(word["t"])
                continue
            prev = items[idx - 1]
            gap = word["x"] - (prev["x"] + prev["w"])
            no_space = gap <= 0.12 * med_h and (
                word["t"][0] in ",.:;)>]"
                or prev["t"][-1] in "([<"
                or (prev["t"].endswith(",") and word["t"][0].isdigit())
            )
            parts.append(("" if no_space else " ") + word["t"])
        prepared.append((top, bottom, "".join(parts)))

    positive_gaps = [
        prepared[i][0] - prepared[i - 1][1]
        for i in range(1, len(prepared))
        if prepared[i][0] > prepared[i - 1][1]
    ]
    typical_gap = median(positive_gaps) if positive_gaps else med_h * 0.5
    para_threshold = max(med_h * 1.15, typical_gap * 1.65)

    output = []
    prev_bottom = None
    for top, bottom, line_text in prepared:
        if prev_bottom is not None and (top - prev_bottom) > para_threshold:
            output.append("")
        output.append(line_text)
        prev_bottom = bottom
    return "\n".join(output)


@lru_cache(maxsize=1)
def engine():
    import cv2
    import onnxruntime
    from rapidocr_onnxruntime import RapidOCR

    cv2.setNumThreads(1)
    onnxruntime.disable_telemetry_events()
    threads = min(4, max(1, (os.cpu_count() or 2) // 2))
    return RapidOCR(
        intra_op_num_threads=threads,
        inter_op_num_threads=1,
        rec_rec_batch_num=4,
        cls_cls_batch_num=4,
        max_side_len=OCR_SIDE,
    )


def decode_image(data: bytes, kind: str) -> Image.Image:
    try:
        with Image.open(BytesIO(data)) as image:
            if image.format != {"png": "PNG", "jpg": "JPEG", "jpeg": "JPEG"}[kind]:
                raise OcrError("The image contents do not match the file extension.")
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise OcrError("The image is too large to scan. Resize it to 25 megapixels or less.")
            oriented = ImageOps.exif_transpose(image)
            if "A" in oriented.getbands() or "transparency" in oriented.info:
                rgba = oriented.convert("RGBA")
                oriented = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
            return oriented.convert("RGB")
    except Image.DecompressionBombError:
        raise OcrError("The image is too large to scan. Resize it to 25 megapixels or less.") from None
    except (OSError, SyntaxError):
        raise OcrError("This image could not be read. Export a clear PNG or JPEG and try again.") from None


def render_bitmap(page, dpi: int, max_side: int) -> Image.Image:
    longest = max(page.get_size())
    if not isfinite(longest) or longest <= 0:
        raise OcrError("The PDF has an invalid page size.")
    scale = min(max(dpi / 72, 1200 / longest), max_side / longest)
    bitmap = page.render(scale=scale, grayscale=True)
    try:
        return bitmap.to_pil().copy()
    finally:
        bitmap.close()


@dataclass(frozen=True)
class Reading:
    text: str
    confidence: float
    quality: float
    sideways: bool

    @property
    def rank(self):
        return self.quality * (0.30 if self.sideways else 1.0)

    @property
    def usable(self):
        return not self.sideways and self.confidence >= 0.80 and self.quality >= 8

    @property
    def crowded_words(self):
        # A dense printed line occasionally loses word gaps despite high glyph
        # confidence. Check both long lines and collapsed multi-word tokens.
        lines = [line.strip() for line in self.text.splitlines() if line.strip()]
        long_lines = [line for line in lines if len(line) >= 50 and line.count(".") <= 2]
        if long_lines and sum(line.count(" ") * 16 < len(line) for line in long_lines) * 2 >= len(long_lines):
            return True
        collapsed = sum(
            1 for line in lines
            if "@" not in line and "://" not in line and SPACE_TOKEN_PATTERN.search(line)
        )
        return collapsed >= 2


def _read_win_ocr(frame: Image.Image) -> Reading | None:
    payload = _WIN_OCR.recognize(frame)
    if payload is None:
        return None
    text = _reconstruct_win_lines(payload.get("lines") or [])
    chars = sum(c.isalnum() for c in text)
    if not chars:
        return Reading("", 0.0, 0.0, False)
    angle = payload.get("angle")
    sideways = isinstance(angle, (int, float)) and 45 < abs(angle) < 135
    return Reading(text, 0.94, float(chars) * 0.94, sideways)


def _read_rapid_ocr(frame: Image.Image) -> Reading:
    import numpy as np

    pixels = np.asarray(frame)
    found, _ = engine()(pixels, use_det=True, use_cls=True, use_rec=True)
    lines = [item for item in (found or []) if item[1].strip() and item[2] >= 0.5]
    quality = sum(len(item[1]) * item[2] for item in lines)
    characters = sum(len(item[1]) for item in lines)
    sideways = sum(
        abs(box[3][1] - box[0][1]) > 1.35 * abs(box[1][0] - box[0][0])
        for box, _, _ in lines
    )
    return Reading(
        "\n".join(line[1].strip() for line in lines),
        quality / characters if characters else 0.0,
        quality,
        bool(lines) and sideways * 2 >= len(lines),
    )


def _best_with_rotations(normalized: Image.Image, reader, *, angles: bool) -> Reading | None:
    best = reader(normalized)
    if best is None:
        return None
    if angles and (not best.text or best.sideways):
        for rotation in (Image.Transpose.ROTATE_270, Image.Transpose.ROTATE_90):
            with normalized.transpose(rotation) as rotated:
                candidate = reader(rotated)
            if candidate is not None and candidate.rank > best.rank:
                best = candidate
            if best.usable:
                break
    return best


def read_image(image: Image.Image, *, angles: bool = True, prefer_rapid: bool = False) -> Reading:
    with (nullcontext(image) if image.mode == "L" else image.convert("L")) as gray:
        low, high = gray.getextrema()
        if high - low < 12:
            return Reading("", 0.0, 0.0, False)
        with (ImageOps.autocontrast(gray) if high - low < 100 else nullcontext(gray)) as contrasted, OCR_LOCK:
            if not prefer_rapid:
                win_best = _best_with_rotations(contrasted, _read_win_ocr, angles=angles)
                if win_best is not None and win_best.usable and not win_best.crowded_words:
                    return win_best
            with contrasted.filter(ImageFilter.UnsharpMask(radius=1.0, percent=50, threshold=2)) as sharpened:
                rapid_best = _best_with_rotations(sharpened, _read_rapid_ocr, angles=angles)
            if not prefer_rapid and win_best is not None and win_best.rank >= rapid_best.rank:
                return win_best
            return rapid_best


def recognize(image: Image.Image) -> str:
    image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
    return read_image(image).text
