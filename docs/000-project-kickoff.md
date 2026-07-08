# 000 — Project Kickoff & Build Order

## Why this doc exists

This is the first entry in an ongoing decision log for SnapGrade. Every future session
should be able to read `docs/NNN-*.md` in order and reconstruct what was decided, and why,
without re-deriving it from scratch. `pre-docs/` holds the earlier ideation (scope,
guardrails, stack) and stays as-is; `docs/` is the build log from here on.

Source of scope/guardrails: `pre-docs/flagship-snapgrade.md`. Nothing here changes that
scope — this doc is about *build order* and *tooling/architecture* decisions for
implementation.

## Build order (agreed)

1. **UI** — full modern styling, dynamic theming, reusable widgets, DRY architecture. Not
   wired to real logic yet — this phase is "make it look and navigate like a finished app."
2. **Sheet generation/rendering** — possibly multiple sheet types (not decided yet — revisit
   together when we get here).
3. **Sheet grading (OMR)**.
4. **Student-data import** (roster Excel) — used two independent ways:
   - during generation, for bulk prefilled sheets (Roster mode).
   - during grading/export, to match a detected student ID back to a name/class in the
     final export.
5. **Correction-matrix import** (Excel) — used during grading to know the right answer per
   question.

Only Excel import for roster/correction-matrix — no exam-data backend, per the guardrails
in `pre-docs/flagship-snapgrade.md`.

## Decisions locked this session (phase 1 — UI)

- **Tooling:** `uv` + `pyproject.toml`, Python 3.13.3, `src/` layout, console-script entry
  point (`snapgrade`). See `001-ui-theme-and-widgets.md` for the architecture this enables.
- **Theming:** 5 original theme concepts, switchable at runtime, not just light/dark:
  **Paper** (light neutral, default), **Graphite** (dark cool-gray), **Meadow** (light
  green/teal), **Chalkboard** (dark green-black, amber accent), **Dusk** (dark navy/plum,
  coral/gold accent).
- **Navigation:** exactly 2 flat, independent top-level sections — **Generate** and
  **Grade**. No wizard/stepper coupling between them; the user can start from either one.
  - Roster import and correction-matrix import are NOT standalone nav sections — they're
    steps inside Generate and Grade respectively.
  - Generate's roster import (for prefill) and Grade's roster import (for export matching)
    are independent of each other — using one doesn't require or imply the other.
- **Icons:** `qtawesome` (MIT-licensed) instead of any hand-authored or piXeval-derived icon
  assets — clean provenance, standard in the PySide6 ecosystem.

## Inspiration vs. reuse

Architecture pattern (token-based dynamic QSS theming, thin QWidget subclasses as pure QSS
selectors, sidebar+topbar+stacked-content shell) is inspired by
`pixeval/src/modern_ui`. Palette, code, icons, and copy are original — no piXeval assets or
exact styling are reused. Detail in `001-ui-theme-and-widgets.md`.
