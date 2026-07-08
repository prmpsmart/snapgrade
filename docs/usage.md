# Usage Guide

The intended end-to-end workflow — what SnapGrade looks like to use once the pieces in
the [Roadmap](../README.md#roadmap) are wired together. Screens referenced below are
built and running today; the generation/grading logic behind them is in active
development — see the README's Status note for exactly what's live right now.

## 1. Generate answer sheets

Open the **Generate** screen and choose a mode:

- **Anonymous** — fill in the exam details (school, exam name, instructions, question
  count, options per question) and generate. Each sheet gets a sequential ID (e.g.
  `1001`, `1002`, ...) encoded in its barcode — no student data involved at all.
- **Roster** — import a student list (Excel) first. One sheet per student is generated,
  prefilled with their name/ID, with the barcode encoding their student ID instead of a
  sequential count.

Either way, the output is a print-ready PDF: a header with the school/exam name, the
identity barcode and metadata QR, a "how to mark" legend, and the bubble grid itself —
sized and laid out automatically from the question/option counts (see
[Architecture](architecture.md#sheet-layout-fixed-cells-never-shrunk) for how that
sizing works).

![Generate screen](screenshots/generate.png)
*(screenshot pending)*

## 2. Print, administer, collect

Print the generated sheets, run the exam, collect the filled-in sheets. No special
paper or hardware required — a laser/inkjet printer and a normal scanner or phone
camera are enough.

## 3. Grade

Open the **Grade** screen:

1. Upload the **correction matrix** — an Excel file mapping question number to the
   correct answer letter.
2. Upload the **scanned sheets** — a folder of images or a single multi-page PDF.
3. *(Roster mode, optional)* Upload the **student roster** again here — independent of
   whichever roster was used at generation time — so detected student IDs get matched
   back to names/classes in the final export.
4. Run grading.

Each sheet is read via its barcode (identity) and QR (expected question/option layout),
every bubble is classified by ink-fill ratio, and each question resolves to answered,
blank, or — if more than one option reads as filled — flagged ambiguous for manual
review rather than guessed at. See
[Architecture](architecture.md#omr-how-a-filled-in-sheet-becomes-a-score) for the full
detection pipeline and how its fill threshold was calibrated against real measured
data.

![Grade screen](screenshots/grade.png)
*(screenshot pending)*

## 4. Export results

One Excel file, one row per sheet:

- **Anonymous** — sheet ID, total score, a column per question.
- **Roster** — name, student ID, class, total score, per-question breakdown, merged
  from whichever roster was supplied at grading time.

Any sheet with an ambiguous or undecodable question is called out separately so it can
be checked by hand before the results are treated as final.

---

For the reasoning behind these design choices — the sheet-layout algorithm, the OMR
fill-threshold calibration, why identity and metadata live in two separate codes — see
[Architecture](architecture.md).
