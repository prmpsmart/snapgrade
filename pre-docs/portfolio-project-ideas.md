# Portfolio Project Ideas (from piXeval experience)

Grounded in the real piXeval stack (PySide6, OpenCV/OMR, ReportLab, openpyxl, matplotlib,
PyPDF2). No ML/TensorFlow — focused on the exam/grade/student/sheet management domain,
since that's the actual "essence" of the product and the easiest to demo convincingly.

Each idea can be built standalone, or you can mix pieces (e.g. take the grading engine
from #2 and the PDF report from #4) into one combined capstone project.

---

## 1. Bubble Sheet Grader (OMR)

Upload a photo of a filled multiple-choice answer sheet → detect the bubble grid via
contour/perspective transform → compare against an answer key → output a score and an
annotated image highlighting correct/incorrect/blank marks.

**Why it works:** direct, IP-safe distillation of the OMR pipeline — proves you understand
image alignment, thresholding, and translating pixels into a grade.

---

## 2. Exam Grading Engine (core domain logic, no GUI required)

A pure-Python library/CLI that models an exam: questions, weights, correct answers,
partial credit rules, penalty-for-wrong-answer schemes. Takes a set of student responses
and produces per-student and per-question statistics (average, pass rate, difficulty
index, discrimination index).

**Why it works:** this is the actual brain of piXeval — the scoring/statistics logic —
decoupled from OMR and GUI. Shows domain modeling and clean separation of concerns,
which reads well in a code review.

---

## 3. Student Roster & Exam Records Manager (desktop GUI, PySide6)

A small desktop app to manage students, groups/classes, and exam sittings: add/edit
students, assign them to an exam, record scores, filter/search, view a student's history
across multiple exams.

**Why it works:** demonstrates real CRUD desktop UX (tables, forms, filtering) on the
exact kind of academic-records data model piXeval manages — very relatable to a recruiter
without needing any of the CV complexity.

---

## 4. Exam Report & Scorecard Generator (ReportLab + openpyxl)

Feed in a roster + scores (from a CSV/Excel file), and generate: (a) one PDF scorecard
per student, and (b) a class-level PDF report with grade distribution charts
(matplotlib) and a per-question statistics table.

**Why it works:** mirrors piXeval's scorecard/performance-matrix generation directly —
very screenshot-friendly for a portfolio/README, and shows PDF templating plus Excel I/O
in one project.

---

## 5. Answer Sheet Template Designer

A GUI tool to lay out a printable answer sheet: define number of questions, bubbles per
question, header fields (name, ID, class), then export a print-ready PDF template with
positioning metadata (e.g. a JSON/YAML file describing bubble coordinates) that a grader
tool (like #1) could later read to know where to look.

**Why it works:** covers the "other half" of an OMR system that most tutorials skip —
generating the template, not just reading it. Pairs naturally with #1 into a full
"design sheet → print → scan → grade" demo.

---

## 6. Question Bank Manager

An app/library to store a bank of exam questions (text, options, correct answer,
subject/topic tags, difficulty), and randomly assemble multiple exam versions from it
(shuffled question order and/or option order per version), exporting each version to
PDF or Excel.

**Why it works:** reflects the subject/question-bank and multi-version-sheet concepts in
piXeval, and is a satisfying, self-contained CRUD + generation project.

---

## 7. Bulk Excel Import/Export Pipeline for Academic Records

CLI or small GUI that ingests messy multi-sheet Excel workbooks (e.g. exports from a
school's existing system), validates and normalizes student/exam data, merges duplicate
records, and re-exports clean, structured Excel/CSV output plus a validation report.

**Why it works:** this "boring but essential" data-wrangling piece is exactly what
Automation/Data Engineer interviewers probe for, and maps to the openpyxl-heavy import
pipelines in piXeval.

---

## Suggested combo if you build one flagship project

Combine **#5 (design a sheet) → #1 (scan & grade it) → #2 (score/stats engine) → #4
(PDF report output)** into a single "Mini Exam Grading System" repo with clear module
boundaries. That one repo alone demonstrates CV, domain modeling, and document
generation — the full breadth of what piXeval actually does — without ever touching
DINATEN's proprietary code.
