# 001 — UI Theme & Widget Architecture

## Why this shape

The goal is a UI that's genuinely DRY: adding a 6th theme, or a new button variant, should
never mean touching a stylesheet by hand across a dozen widgets. The answer (borrowed in
*shape*, not in code or palette, from `pixeval/src/modern_ui`) is three layers:

1. **Design tokens** — one frozen dataclass (`ThemeTokens`) holding every color/radius/font
   value the whole app can reference. A theme is just one instance of this dataclass.
2. **One shared QSS template** — a single `string.Template` block with `$token` placeholders,
   substituted per theme. Every visual rule lives here exactly once, regardless of how many
   themes exist.
3. **Thin widget subclasses as pure QSS selectors** — `class Card(QFrame): pass`,
   `class PrimaryButton(Button): pass`, etc. carry no styling logic in Python; the QSS
   template targets them by class name (`Card { ... }`, `PrimaryButton { ... }`). Style
   changes happen in one template, not by walking every instantiation site.

This means: 5 themes today, a 6th tomorrow, is one new zero-arg builder function — never a
new stylesheet to maintain.

## Layers, concretely

### `ui/theme.py`

- `ThemeTokens` (frozen dataclass): `primary`, `primary_hover`, `bg`, `surface`, `border`,
  `text`, `text_muted`, semantic colors (`success`/`warning`/`danger`/`info` + `_soft`
  variants), `sidebar_*` colors, radii, font family/size.
- `Theme` (frozen dataclass): `key`, `label`, `tokens`, `is_dark`; `.stylesheet()` fills the
  shared template.
- `ThemeFactory`: `@ThemeFactory.register("key")` decorates a zero-arg builder returning a
  `Theme`. `ThemeFactory.create(key)` / `.keys()` / `.labels()` for the theme picker.
- `ThemeManager(QApplication)`: holds current theme key, `.apply(key)` sets
  `app.setStyleSheet(...)` and emits a `changed` signal so any widget (e.g. the sidebar's
  theme picker) can react.
- `set_variant(widget, prop, value)`: sets a Qt dynamic property then calls
  `style().unpolish()`/`.polish()` — the mechanism that makes `Badge[tone="danger"]`-style
  QSS attribute selectors actually re-render after the property changes at runtime (Qt
  caches style results per widget otherwise).

### 5 themes (all original — no piXeval hex values reused)

| Key | Label | Mood | Dark? |
|---|---|---|---|
| `paper` | Paper | light, neutral, exam-paper white — **default** | no |
| `graphite` | Graphite | dark, cool-gray, professional | yes |
| `meadow` | Meadow | light, fresh green/teal accent | no |
| `chalkboard` | Chalkboard | dark green-black, chalk-white text, amber accent | yes |
| `dusk` | Dusk | dark navy/plum, warm coral/gold accent | yes |

### `ui/widgets/`

Each file groups one concern, mirroring how the QSS template is organized into sections:

- `base.py` — `elevate(widget, level)` drop-shadow helper shared by every elevated surface.
- `typography.py` — `Title`, `Subtitle`, `Eyebrow`, `Text[tone]`, `Badge[tone]`.
- `buttons.py` — `Button` (base), `PrimaryButton`, `OutlinedButton`, `GhostButton`,
  `IconButton`, `NavButton` (checkable, sidebar), `Chip` (checkable filter pill), `Switch`,
  `SegmentedControl` (for the Anonymous/Roster mode toggle).
- `surfaces.py` — `Surface` (bordered block), `Card` (padded+elevated container with
  `.add()`/`.addLayout()` helpers), `Divider`, `Section` (title+subtitle+action header over
  a body layout — the one header shape every screen needs).
- `inputs.py` — `FieldRow` (label above input, the standard form-row shape), `Select`,
  `SearchField`, `FileDropZone` (drag/drop or browse target — reused for roster Excel,
  correction-matrix Excel, and scanned-sheet upload; these differ only in accepted
  extensions/copy, not layout).
- `feedback.py` — `EmptyState`, `Banner[tone]`.
- `table.py` — `DataTable` (styled `QTableWidget` wrapper) for the results/roster preview.

### `ui/shell/`

- `sidebar.py` — brand label, two `NavButton`s (Generate, Grade) in one `QButtonGroup` for
  exclusive selection, a theme-picker `Select`, bottom-anchored via a stretch + `Divider`.
- `topbar.py` — page eyebrow/title, reserved space for later contextual actions.
- `app_shell.py` — `AppShell` composes sidebar + topbar + a `QStackedWidget`; `navigate(key)`
  swaps the visible page and syncs the sidebar's checked button.

### `ui/screens/`

`generate_screen.py` and `grade_screen.py` are compositions of `Section`/`Card`/`FieldRow`/
`FileDropZone` — no bespoke layout code, no logic yet (static placeholders, per the "UI
first, not functional yet" plan).

## What's deliberately not copied from piXeval

- No piXeval hex values, icon assets, or QSS rule text — original palette and original QSS
  authored from scratch against this app's own widget set.
- No auth/login screen — `AppShell` is the whole app, since SnapGrade has no multi-tenant
  concept (per `pre-docs/flagship-snapgrade.md` guardrails).
- Icons via `qtawesome` (MIT), not piXeval's bundled icon set.
