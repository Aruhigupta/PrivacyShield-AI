# PrivacyShield AI — 2–3 Minute Demo Video Script

**Target Duration:** ~2 minutes 30 seconds  
**Recommended Screen Setup:** Clean desktop browser open to `http://127.0.0.1:8765`, terminal hidden or minimized once server is started via `START_PRIVACYSHIELD.bat`. Use only synthetic sample fixtures!

---

### [0:00 – 0:25] Hook & Problem Setup (Landing Page)
**Visual:** Show the PrivacyShield AI landing page (`01-landing-hero.png` / live hero section with the Guardian mascot animating a prompt transfer).  
**Voiceover:**  
> "Every day, professionals paste client complaints, medical notes, invoices, and KYC documents straight into generative AI tools—often leaking names, bank numbers, Aadhaar IDs, and phone numbers in a single click. We built **PrivacyShield AI**, a local-first privacy gateway from Team Glitch Force for AI Vibeathon 1.0. Nothing leaves your laptop until you review and protect it."

### [0:25 – 0:50] Interactive How It Works & Local Architecture
**Visual:** Click **See How It Works** (`#how-it-works`), click **Next stage**, then click **Run live detection** so the mascot highlights entities in real time.  
**Voiceover:**  
> "Let's quickly see how the six-stage pipeline operates—Import, Detect, Review, Protect, Share, and Restore. Everything runs over `127.0.0.1:8765` using our local FastAPI backend, Microsoft Presidio, spaCy's offline English NER model, and India-specific recognizers. Notice zero external API calls leave the browser."

### [0:50 – 1:25] Multi-Page Scanned PDF Upload & Hybrid OCR
**Visual:** Click **Launch Workspace** (`#workspace`). Upload the 3-page or 7-page synthetic scanned correspondence PDF (`synthetic-demo-3page.pdf`). Show the compact progress indicator (filename, page X of Y, elapsed time, extracted count) and watch extracted text appear automatically inside the **Original Text** editor without any extra confirmation click. Click the collapsed page breakdown briefly to show per-page status.  
**Voiceover:**  
> "Real-world workflows often start with scanned documents, not clean text. Uploading this multi-page scanned PDF kicks off a background worker that extracts native text first and runs local CPU OCR only where needed—right around a few hundred milliseconds per page. As each page finishes, its reconstructed text streams cleanly into the editor in exact page order."

### [1:25 – 2:00] Privacy Profiles, Detection, Scoring & Guided Review
**Visual:** Click the **Business email** fictional sample (or scan the extracted text), select **Scan for sensitive data**. Point to highlighted entities (`Asha Rao`, `INV-042`, email/PAN/UPI), the **Privacy Exposure Score**, and inspect one highlight to demonstrate **Ignore** / **Keep as-is** / **Mark selection**, then inspect the **Sanitized preview**.  
**Voiceover:**  
> "With one click, our hybrid engine scores exposure risk and highlights sensitive spans. Suppose we want the AI to keep a harmless reference or catch an unusual detail—we have full interactive control: accept, ignore false positives, keep as-is, or highlight missed text manually. On the right, sensitive details become consistent, collision-safe placeholders like `[[PERSON_01_…]]`—safe to copy to any external AI."

### [2:00 – 2:30] Response Restoration, Session Cleanup & Close
**Visual:** Switch to **Response restore**, click **Load fictional AI reply** (showing an external AI reply written with the placeholders), click **Restore placeholders**, point to original values returning cleanly (`Dear Asha Rao`, `invoice INV-042`), and finally click **Clear session** -> **Clear all session data**.  
**Voiceover:**  
> "Once the external AI answers using those placeholders, we paste the reply back into **Response restore**. PrivacyShield AI restores every valid session token locally in a single pass—and warns us if a model altered a token. Clicking **Clear session** wipes the in-memory map immediately. Share your questions, not your identity—thank you!"
