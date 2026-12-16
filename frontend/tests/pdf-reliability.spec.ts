import { execFileSync } from 'node:child_process'
import { join, resolve } from 'node:path'
import { expect, test, type Page } from '@playwright/test'

type Fixture = { name: string; markers: string[]; ocrPages: number }
type JobSummary = {
  phase: string; status: string; completed: number; text: string;
  pages: { page: number; readable: boolean; ocr_seconds: number | null }[]
}
const backend = resolve('..', 'backend')

async function browse(page: Page, path: string) {
  const chooser = page.waitForEvent('filechooser')
  await page.getByRole('button', { name: 'Browse files' }).click()
  await (await chooser).setFiles(path)
}

test('PDF matrix completes through the browser with real page counts and local-only requests', async ({ page }, info) => {
  test.setTimeout(260_000)
  const target = info.outputPath('pdf-matrix')
  const fixtures = JSON.parse(execFileSync(resolve('..', '.venv', 'Scripts', 'python.exe'),
    ['-m', 'tests.pdf_matrix', target], { cwd: backend, encoding: 'utf8' })) as Fixture[]
  const editor = page.getByRole('textbox', { name: 'Original text' })
  const errors: string[] = []
  const outside: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('request', request => {
    const targetUrl = new URL(request.url())
    if (targetUrl.protocol.startsWith('http') && targetUrl.origin !== 'http://127.0.0.1:8765') outside.push(targetUrl.origin)
  })
  await page.goto('/#workspace')
  for (const item of fixtures) {
    const entered = Date.now()
    const terminal = page.waitForResponse(async response => {
      if (response.request().method() !== 'GET' || !/\/api\/documents\/jobs\/[^/]+$/.test(response.url()) || !response.ok()) return false
      const snapshot = await response.json() as JobSummary
      return !['queued', 'running'].includes(snapshot.status)
    }, { timeout: 90_000 })
    await browse(page, join(target, item.name + '.pdf'))
    const summary = await (await terminal).json() as JobSummary
    if (item.markers.length === 0) {
      await expect(page.getByRole('alert')).toContainText(item.name === 'corrupt' ? 'could not be opened' : 'password-protected')
      console.log(item.name, Date.now() - entered, 'ms; expected rejection')
      continue
    }
    expect(summary.completed).toBe(item.markers.length)
    expect(summary.pages.every(result => result.readable)).toBe(true)
    expect(summary.pages.filter(result => result.ocr_seconds !== null)).toHaveLength(item.ocrPages)
    await expect(editor).toHaveValue(summary.text)
    const matches = item.markers.map(marker => summary.text.toLowerCase().indexOf(marker.toLowerCase()))
    expect(matches.every(position => position >= 0)).toBe(true)
    expect(matches).toEqual([...matches].sort((a, b) => a - b))
    if (item.ocrPages) expect(summary.text).toContain('receipt.audit@example.org')
    console.log(item.name, Date.now() - entered, 'ms;', summary.completed, 'readable pages;', matches.filter(position => position >= 0).length, 'exact markers')
  }
  const terminal = page.waitForResponse(async response => {
    if (response.request().method() !== 'GET' || !/\/api\/documents\/jobs\/[^/]+$/.test(response.url()) || !response.ok()) return false
    const job = await response.json() as JobSummary
    return job.status === 'running' && job.completed >= 1
  })
  await browse(page, join(target, 'scan-10.pdf'))
  await terminal
  await page.getByRole('button', { name: 'Cancel extraction' }).click()
  await expect(page.getByText(/Extraction cancelled/)).toBeVisible()
  await expect(editor).toHaveValue(/Receipt record/)
  expect((await page.request.get('/api/ready')).ok()).toBe(true)
  expect(outside).toEqual([])
  expect(errors).toEqual([])
})

test('7-page ~2.4 MB scanned correspondence PDF extracts all pages cleanly, auto-populates, and scans accurately', async ({ page }, info) => {
  test.setTimeout(90_000)
  const samplePath = info.outputPath('correspondence-7page.pdf')
  const meta = JSON.parse(execFileSync(resolve('..', '.venv', 'Scripts', 'python.exe'), [
    '-c',
    `
import json
from io import BytesIO
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfWriter

font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 34)
writer = PdfWriter()
for p in range(1, 8):
    img = Image.new("RGB", (2100, 2970), "white")
    draw = ImageDraw.Draw(img)
    lines = [
        f"Correspondence Page {p} of 7",
        "From: Priya Nair <priya.nair@example.org>",
        "Dear Sir or Madam,",
        "Please verify the updated KYC and payment dossier below.",
        "Mobile: +91 98765 43210 | Aadhaar: 2345 6789 0124 | PAN: ZZZPZ0123Z",
        "Bank account number: 4135 2678 9024 | IFSC: FICT0000420 | UPI ID: priya.demo@okicici",
    ] + [
        f"Line {i:02d} (Page {p}): Monthly branch settlement audit reference TXN-2026-{p}{i:02d}."
        for i in range(1, 22)
    ] + [
        "Warm Regards,",
        "Customer Support",
    ]
    y = 110
    for line in lines:
        draw.text((110, y), line, fill="#1a1a1a", font=font)
        y += 88
    buf = BytesIO()
    img.save(buf, format="PDF", resolution=240, quality=88)
    img.close()
    writer.append(BytesIO(buf.getvalue()))
out = BytesIO()
writer.write(out)
data = out.getvalue()
Path(${JSON.stringify(samplePath)}).write_bytes(data)
print(json.dumps({"bytes": len(data)}))
    `,
  ], { cwd: backend, encoding: 'utf8' })) as { bytes: number }
  expect(meta.bytes).toBeGreaterThan(1_500_000)
  expect(meta.bytes).toBeLessThan(4_900_000)

  await page.goto('/#workspace')
  await expect(page.locator('.engine-credit')).toHaveText('PrivacyShield AI — Local Privacy Engine')
  const editor = page.getByRole('textbox', { name: 'Original text' })
  const started = Date.now()
  const done = page.waitForResponse(async response => {
    if (response.request().method() !== 'GET' || !/\/api\/documents\/jobs\/[^/]+$/.test(response.url()) || !response.ok()) return false
    const snapshot = await response.json() as JobSummary
    return !['queued', 'running'].includes(snapshot.status)
  }, { timeout: 60_000 })
  await browse(page, samplePath)
  const summary = await (await done).json() as JobSummary
  const elapsedMs = Date.now() - started
  console.log('7-page dense correspondence PDF:', meta.bytes, 'bytes;', elapsedMs, 'ms; status=', summary.status)
  expect(summary.status).toBe('complete')
  expect(summary.completed).toBe(7)
  expect(summary.pages.every(p => p.readable && p.ocr_seconds !== null)).toBe(true)

  // Automatically populates the editor without clicking "Review extracted text".
  await expect(page.getByRole('button', { name: 'Review extracted text' })).toHaveCount(0)
  await expect(editor).toHaveValue(/Correspondence Page 1 of 7[\s\S]*Correspondence Page 7 of 7/)
  await expect(editor).toHaveValue(/2345 6789 0124/)
  await expect(editor).toHaveValue(/ZZZPZ0123Z/)
  await expect(page.locator('.import-meta')).toContainText('7 of 7 pages · 7 extracted')
  await expect(page.locator('.import-pages')).not.toHaveAttribute('open', '')

  // Scan immediately without any extra confirmation button.
  await page.getByRole('button', { name: 'Scan for sensitive data' }).click()
  const output = page.getByRole('textbox', { name: 'Sanitized text' })
  await expect(output).toHaveValue(/\[\[AADHAAR_/)
  await expect(output).toHaveValue(/\[\[PAN_/)
  await expect(output).toHaveValue(/\[\[EMAIL_/)
  await expect(output).toHaveValue(/Warm Regards,/)
  await expect(output).toHaveValue(/Customer Support/)
})

