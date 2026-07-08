# Notable libraries in piXeval (beyond stdlib/generic utils)

## Desktop GUI

- PySide6 (Essentials + Addons) — Qt bindings, the whole UI layer

## Computer Vision / Scanning

- opencv-python (cv2) — bubble/contour detection, image alignment (OMR)
- pyzbar — barcode/QR code reading
- numpy — array ops backing OpenCV
- Pillow (PIL) — image loading/manipulation

## Documents & Reports

- reportlab — PDF generation (sheets, scorecards)
- weasyprint — HTML/CSS → PDF rendering
- PyPDF2 — PDF merge/split/manipulation
- python-docx — Word document generation
- docx2python — Word document parsing/extraction
- matplotlib — charts embedded in reports

## Spreadsheets

- openpyxl — Excel read/write
- xlsxwriter — Excel write w/ formatting/charts
- pylightxl — lightweight Excel reader (alt path)

## Networking / Services

- fastapi + uvicorn — local API/server layer
- zeep — SOAP/XML web service client

## i18n

- deep-translator, googletrans, google-cloud-translate — machine translation

## Misc domain-specific

- pygiftparser — parses Moodle GIFT quiz format
- rlottie-python — Lottie animation rendering in the UI
- cryptography — encryption (likely licensing/data protection)
- pyinstaller — packaging the app into a distributable .exe
- (tensorflow also appears in older digit-recognition code — excluded here since you're steering away from the ML angle)

---

## Other project ideas — different domain, same toolkit

Reusing this stack outside the exam/grading space signals range, not a one-trick repo.

1. **Warehouse/Inventory Barcode Tracker** — PySide6 GUI, scan item barcodes via webcam (cv2+pyzbar) to check items in/out, import/export stock lists (openpyxl), print shipping labels/pick-lists (reportlab). Same CV+GUI+Excel+PDF combo, totally different domain.
2. **Event Check-In System** — attendees get a QR badge (reportlab to generate, pyzbar+cv2 to scan at the door), live attendance log, export to Excel, auto-generate PDF certificates of attendance for each person. Almost the same tech shape as SnapGrade but for events, not exams — good proof that your skills generalize.
3. **PDF Toolkit App** — small GUI wrapping PyPDF2/weasyprint: merge, split, watermark, reorder pages, convert HTML/Markdown reports to PDF, batch-process a folder. Pure document-utility angle, very demo-friendly.
4. **Ad-hoc Reporting Dashboard** — feed it any CSV/Excel dataset, it profiles the columns, generates summary stats + charts (matplotlib), and exports a polished PDF/Excel report (reportlab/xlsxwriter). Generic "turn raw data into a report" tool — broadly relatable to non-academic hiring managers.
5. **Batch Document Translator** — takes a folder of Word/PDF docs, translates content (deep-translator/googletrans), and re-exports formatted translated versions (python-docx/weasyprint). Shows the i18n side of your stack, a domain most candidates never touch.
6. **Headless Report-Generation API** — a fastapi+uvicorn service: POST JSON data, get back a generated PDF or Excel file. Same reportlab/openpyxl engine as your desktop work, but packaged as a web API instead of a GUI — useful if you also want a backend-facing project for roles that aren't desktop-specific.

If picking one to pair with SnapGrade: #2 (Event Check-In) is the closest "same shape, different label" project and #6 (Report API) is the best complement since it proves you're not only a desktop-app developer.
