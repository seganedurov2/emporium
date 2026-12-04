# Plan: UI forms and validation

Every screen in the desktop app is built from the same primitives defined in
`emporium_core/project/ui/widgets.py`. This document fixes their behaviour so
the 17+ tabs stay consistent and testable.

## Primitives (from widgets.py)

| Widget | Behaviour |
|---|---|
| `Card(title, subtitle)` | rounded panel (customtkinter), optional badge, scrollable body |
| `StatTile(label, value, delta)` | one KPI; `delta` coloured green/red with arrow |
| `DataTable(headers, rows)` | `ttk.Treeview` + zebra rows, click-to-sort, `Ctrl+F` filter |
| `Pager(page, pages)` | 8 rows per page; «‹ 1 2 3 ›» with input box |
| `ProgressBar(value, max)` | health, skill, exhaustion, loyalty |
| `Avatar(path, initials, sex)` | 96×96 image, sex ring colour, lazy load |
| `SearchBox` | debounce 200 ms, filters bound table |
| `MoneyInput(default)` | accepts `1 000`, `1_000`, `1.000`, `1,5`; clamps to min/max |
| `PrimaryButton` / `GhostButton` | gold filled / outlined; disabled greyed with tooltip reason |

## Input rules (shared)

1. **Money** — parsed by `parse_money()` (keeps digits, one separator, up to 2 decimals).
   Negative values allowed only where the engine accepts them. Invalid → red border,
   inline hint, button stays disabled.
2. **Integers** (quantity, weeks, count) — 1..100 000; empty means default.
3. **Selects** (venue, region, difficulty, employee specialty) — closed lists from
   engine enums, never free text.
4. **Names** — 1..48 chars, trimmed, no control characters.
5. **Confirmations** — destructive actions (dismiss, sell, release, delete save) always
   open a modal with the object's name in the title.

Validation lives in `emporium_core/project/ui/validators.py` (planned) and returns
`(value, error_or_none)` so it can be unit-tested without Tk.

## Screens in 2.0.0

| Screen | Tab class | Form controls | Validation |
|---|---|---|---|
| Командный центр | `DashboardTab` | — (read-only) | — |
| Биржа труда | `MarketTab` | region, product, quantity; arb calculator | quantity ≤ stock |
| Гипермаркет | `MaterialsStoreTab` | material select, qty, «Купить» | funds ≥ price |
| Склад | `WarehouseTab` | building select, «Строить» | warehouse stock |
| Заведение | `VenueTab` | roster grid, «Перевести из пула», dismiss | venue capacity |
| Сотрудники | `StaffTab` | candidate list, hire, buy slot | funds; slot cap 99 |
| Кадры | `PoolTab` | region select, gender filter, «Сгенерировать», «Купить» | funds ≥ price, free slot |
| Финансы | `FinancesTab` | loan amount, repay | limit from engine |
| Регионы | `RegionsTab` | — (read-only) | — |
| Сохранения | `SavesTab` | 10 slots, save / load / delete / export | existing slot for load |
| Настройки | `SettingsTab` | language, theme, autosave, portrait quality, window | immediate apply |
| Журнал | `LogTab` | — (read-only) | — |
| Больница | `HospitalTab` | admit, discharge, upgrade beds | free bed, doctor present |
| Календарь | `CalendarTab` | — (read-only) | — |
| Указы | `PolicyTab` | decree list, enact | funds, prereqs |
| Справка | `HelpTab` | — (read-only) | — |
| Школа | `SchoolTab` | course list, enrol | funds, prereqs |

## Errors and messages

- Engine functions return either a result or a dict with `error`. The UI maps known
  error keys to Russian text in `ui/strings.py` (planned); unknown keys are shown
  verbatim and logged to `%APPDATA%\Emporium\logs\ui.log`.
- Success/failure feedback is a toast at the bottom-right (3 s, click to dismiss),
  except for destructive confirmations.
- No exception may escape a tab: `TabView.refresh()` is wrapped in `app.py:346`
  and renders an error modal with «Ошибка вкладки».

## Keyboard

`Ctrl+N` new game, `Ctrl+S` save, `Ctrl+O` load, `Ctrl+Enter` next week,
`Ctrl+F` search current table, `Ctrl+B` toggle sidebar, `F1` help, `Esc` closes
the topmost modal.

## Acceptance

- Every form can be driven by keyboard only; focus order follows reading order.
- A disabled button shows why in its tooltip (e.g. «Нужно 500 ₽, в казне 300 ₽»).
- `tests/test_validators.py` covers money parsing, ranges and the confirm flow.