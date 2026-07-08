# Flagship Project: SnapGrade

One merged capstone (no more separate Project 1/2/3) — a small PySide6 desktop app with
two modes, **Anonymous** and **Roster**, covering the full generate → grade → export
loop from piXeval's core workflow, scaled down to portfolio size.

---

## Modes

- **Anonymous** — no student data at generation time. Each sheet gets a random sheet ID
  encoded as a barcode/QR. Grading matches results back to that ID only.
- **Roster** — a student list is imported first (Excel). Each sheet is prefilled with a
  student's name/ID, and the barcode/QR encodes the student ID instead of a random one.

Both modes share the same generation engine, grading engine, and export step — only the
identity source differs.

---

## Workflow

### 1. Setup / Generate

- **Anonymous:** a form collects school name, exam name, exam instructions, number of
  questions, number of answer options per question.
- **Roster:** import a student roster from Excel (fixed columns you define — e.g. full
  name, student ID, class), validate it (missing fields, duplicate IDs), then generate
  one sheet per student using the same academic fields as above.
- Output either way: one print-ready PDF per sheet, with a barcode/QR (sheet ID or
  student ID) and a bubble grid sized to the question count.

### 2. Grade / Correct

- **Correction matrix upload:** instead of typing the answer key on screen, the user
  uploads a separate Excel file — the correction matrix — with two columns:
  - `Question Number`
  - `Correct Answer` (option letter, e.g. A/B/C/D)
- The app validates the matrix: question numbers must be sequential and match the
  sheet's question count, and each answer letter must be within the valid option range
  for that sheet (e.g. reject `E` on a 4-option sheet).
- The user then scans/uploads the filled sheets. Each sheet goes through the same
  preprocessing chain a real scanning pipeline needs, not a "count black pixels" toy
  grader:
  1. **Deskew** — Canny edges + Hough line transform to find the dominant rotation angle,
     then rotate the image straight before any region analysis runs.
  2. **Locate the content region** — adaptive thresholding + morphological cleanup +
     contour extraction to find the sheet/bubble-grid boundary, so it's robust to scan
     crop and orientation instead of assuming a fixed pixel offset.
  3. **Decode identity** — read the barcode/QR (pyzbar) to resolve the sheet ID or
     student ID.
  4. **Classify each bubble by ink-fill ratio** (HSV channel, not a flat pixel-count
     threshold) — more tolerant of scan lighting/exposure variance, and distinguishes a
     genuine fill from a stray pencil mark or smudge.
  5. **Score** — compare marks against the correction matrix, produce a per-question
     right/wrong/blank result, and flag ambiguous sheets (e.g. two bubbles filled on one
     question) instead of silently guessing.

### 3. Export

- **Anonymous:** one Excel row per sheet ID, with total score and a column per question.
- **Roster:** results merged back into the original roster — name, ID, class, total
  score, per-question breakdown — exported as a single Excel file.

---

## Core skills demonstrated

- PDF generation with dynamic layout (ReportLab) — bubble grid geometry computed from
  question/option counts, not a hardcoded template.
- Barcode/QR generation and reading (pyzbar), including handling decode failures on
  skewed or low-quality scans.
- A real OMR preprocessing chain: skew correction (Hough transform), adaptive-threshold +
  contour-based region detection, HSV ink-ratio bubble classification — the same shape of
  pipeline a production scanner needs, reimplemented from scratch with public libraries.
- Excel import + validation (roster and correction matrix), and Excel export (openpyxl)
- Desktop GUI with multiple modes/tabs (PySide6)

## Scope guardrails (keep it small, keep it clear of piXeval)

- Single exam/session per run — no multi-version sheets, no historical tracking across
  exams, no institution/license management, no statistical/psychometric analysis engine
  (piXeval's actual commercial differentiators stay untouched).
- Local-only, no client deployment, no support model — a demo, not a product.
- Your own fixed, simple Excel formats (roster columns, correction-matrix columns) and
  sheet layout — not derived from or compatible with DINATEN's file formats or
  templates.
- Built from scratch using only public libraries (PySide6, OpenCV, ReportLab, openpyxl,
  qrcode) — no DINATEN code, assets, or templates involved.

## Suggested build order

1. Generation engine + Anonymous mode end to end (form → PDF sheet with barcode).
2. Grading engine: correction-matrix upload/validation + OMR + scoring, tested against
   Anonymous-mode sheets.
3. Export step for Anonymous mode.
4. Roster mode: Excel import/validation, sheet prefill, and merge-on-export — reusing
   the generation/grading/export core from steps 1-3.
