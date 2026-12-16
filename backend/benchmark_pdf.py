"""Sample end-to-end API extraction wall time and process-tree RSS on Windows."""
import argparse
import json
import threading
from pathlib import Path
from time import perf_counter, sleep

import httpx
import psutil

from tests.pdf_matrix import matrix


def measure(client, process, case, legacy):
    starts = {}
    ocr_times = []
    peak = 0
    child_peak = 0
    main_peak = 0
    stop = threading.Event()

    def sample():
        nonlocal peak, child_peak, main_peak
        while not stop.is_set():
            root = process.memory_info().rss
            children = 0
            for child in process.children(recursive=True):
                try:
                    if "resource_tracker" not in " ".join(child.cmdline()):
                        children += child.memory_info().rss
                except psutil.Error:
                    continue
            peak = max(peak, root + children)
            child_peak = max(child_peak, children)
            main_peak = max(main_peak, root)
            stop.wait(0.05)

    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()
    entered = perf_counter()
    text, error, reported_ocr = "", "", None
    pages = []
    headers = {"Content-Type": "application/octet-stream"}
    try:
        if legacy:
            with client.stream("POST", "/api/documents/progress?kind=pdf", content=case.data, headers=headers) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    event = json.loads(line)
                    page = event.get("completed")
                    if event.get("phase") == "ocr":
                        starts[page + 1] = perf_counter()
                    if event.get("phase") == "page" and page in starts:
                        ocr_times.append(perf_counter() - starts.pop(page))
                    if event["type"] == "result":
                        text = event["text"]
                    if event["type"] == "error":
                        error = event["message"]
        else:
            response = client.post("/api/documents/jobs?kind=pdf", content=case.data, headers=headers)
            response.raise_for_status()
            key = response.json()["id"]
            try:
                while True:
                    result = client.get("/api/documents/jobs/" + key)
                    result.raise_for_status()
                    state = result.json()
                    if state["status"] not in {"queued", "running"}:
                        text, error = state["text"], state["error"] or ""
                        pages = state["pages"]
                        ocr_times = [page["ocr_seconds"] for page in pages if page["ocr_seconds"] is not None]
                        reported_ocr = len(ocr_times)
                        break
                    sleep(0.06)
            finally:
                client.delete("/api/documents/jobs/" + key + "/data")
    finally:
        elapsed = perf_counter() - entered
        stop.set()
        monitor.join()
    positions = [text.lower().find(marker.lower()) for marker in case.markers]
    return {
        "case": case.name, "seconds": round(elapsed, 3), "ocr_pages": reported_ocr if reported_ocr is not None else len(ocr_times),
        "ocr_seconds_per_page": round(sum(ocr_times) / len(ocr_times), 3) if ocr_times else None,
        "peak_total_MiB": round(peak / 2**20, 1), "peak_worker_MiB": round(child_peak / 2**20, 1),
        "peak_server_MiB": round(main_peak / 2**20, 1),
        "matched_pages": sum(position >= 0 for position in positions), "expected_pages": len(positions),
        "pages_ordered": all(a < b for a, b in zip(positions, positions[1:])),
        "readable_pages": sum(page["readable"] for page in pages) if pages else None,
        "page_issues": [page for page in pages if page["issue"]],
        "error": error,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    parser.add_argument("--legacy", action="store_true")
    parser.add_argument("--case", action="append", help="Measure only the named case. Can be repeated.")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    results = []
    with httpx.Client(base_url=args.base, timeout=120, trust_env=False) as client:
        for case in matrix():
            if args.case and case.name not in args.case:
                continue
            result = measure(client, psutil.Process(args.pid), case, args.legacy)
            results.append(result)
            print(json.dumps(result), flush=True)
    args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

