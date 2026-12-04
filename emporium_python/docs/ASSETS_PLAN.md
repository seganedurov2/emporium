# Plan: fonts and graphics on Windows 11

All UI text is rendered by Tk with system fonts. Assets are loaded through Pillow,
so the exe never needs a browser, a CDN or the web fonts used by the Flask templates.

## Fonts (from theme.py)

| Role | Family | Size | Weight |
|---|---|---|---|
| Display / titles | `Segoe UI Variable Display` (Windows 11 default), fallback `Segoe UI` | 22 / 16 | Bold |
| Body | `Segoe UI Variable Text`, fallback `Segoe UI` | 10.5 pt | Normal |
| Numbers (money, prices) | `Cascadia Mono`, `Consolas` fallback | 11 pt | Bold |
| Micro labels | `Segoe UI` | 8.5 pt | Normal, muted colour |

- `theme.fonts()` builds `tkinter.font.Font` objects once and caches them; every widget
  takes fonts from the theme, never a literal family.
- No `.ttf` files are bundled: `Segoe UI` ships with Windows 10/11, `Cascadia` with
  Windows Terminal. If a family is missing, fall back to `TkDefaultFont` (a probe runs
  `tkinter.font.families()` at startup and logs the chosen family).
- Text is not scaled by a global multiplier. Instead the shell reads the Windows DPI
  (`ctypes.windll.shcore.GetScaleFactorForDevice`) and sets
  `tk scaling = dpi / 72`, so 125 % and 150 % look proportional without clipping.

## Icons (from tools/prepare_assets.py)

- 96×96 transparent PNGs in `assets/icons/` (36 state icons), drawn with Pillow
  (no emoji, no font dependencies): every glyph is a line/shape drawing.
- Tinted at draw time with `ImageOps.colorize` (gold, red, muted).
- Needed for: dashboard, market, each venue, staff, school, finances, regions,
  buildings, slaves, supply, auction, caravans, hospital, security, calendar, saves.
- Window icon: `assets/emporium.ico` (16/32/48/256) for the exe and the taskbar.

## Portraits

- Web sources: `app/public/portraits/<region>/<sex>/*.webp` (~2.5 MB per region-sex),
  referenced by `app/engines/portraits.py`.
- The exe cannot reach outside its bundle, so `tools/prepare_assets.py` produces
  **baseline JPEG copies** (long side 512 px, quality 82) into
  `emporium_python/assets/portraits/`. Measured: **2432 files**.
- Loading: `Avatar` widget opens the file, resizes to 96×96 (Lanczos) and caches by
  path in `portrait_cache.py`; a `ImageTk.PhotoImage` must be kept on the widget
  (garbage-collected images render blank — classic Tk trap).
- Missing portrait → initials tile (first letters of the name on a colour hash).
- Portrait quality setting in Настройки: `мини (192 px)` / `средне (512 px)` /
  `полный (оригинал)`.

## Theme tokens (from theme.py)

| Token | Value | Use |
|---|---|---|
| `BG` | `#0b0d12` | window background |
| `PANEL` | `#141821` | cards |
| `PANEL_ALT` | `#1c2230` | hover / selected row |
| `BORDER` | `#262d3a` | 1 px separators |
| `TEXT` | `#e8ecf3` | primary text |
| `MUTED` | `#8a93a6` | secondary text |
| `GOLD` | `#d4a017` | accents, primary buttons |
| `POS` / `NEG` | `#3fbf7f` / `#e0555a` | money delta |
| `WARN` | `#f0b429` | warnings, low health |

Rounded cards use `customtkinter` (12 px radius); contents placed inside with
`create_window`. Hover states redraw only the card outline.

## Acceptance

- On 100 %, 125 % and 150 % Windows scaling no text is clipped and no table column
  overflows its card.
- A character with a portrait shows the image; a character without one shows initials,
  never an empty grey box.
- The exe runs with the network adapter disabled.