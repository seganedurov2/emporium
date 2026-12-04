# План: Windows 11 desktop (Python port)

Рабочий документ по `emporium_python` как нативному приложению Windows 11.
Основа — измеренное состояние на 2026-11-30 (Python 3.15.2).

## 1. Что есть сейчас

| Слой | Состояние |
|---|---|
| `emporium_core/engines` | 40 движков — рабочие |
| `emporium_core/calendar` | `day_calendar.py`, `day_calendar_tabs.py` — портированы |
| `emporium_core/support` | `portrait.py`, `shared.py` — портированы |
| `emporium_core/security` | `threat_analysis.py` — портирован |
| `emporium_core/campaign` | `campaign_script.py`, `campaign_goal_advance.py`, `campaign_persistence.py`, `arena_season.py` — портированы |
| `emporium_core/save` | **пустой каталог** (логика в `emporium_core/save_state.py`) |
| `emporium_core/project/ui` | `app.py`, `theme.py`, `widgets.py`, `tabs.py` (17 классов), `navigation.py` (41 вкладка), `dialogs.py`, `portrait_cache.py`, `preload.py` |
| `emporium_core/project/desktop` | `service.py` (`CampaignService`, `next_week`, `save`, `load`), `preferences.py` |
| Тесты | `pytest` — **493 passed** (60 файлов) |
| `emporium.spec` | `console=False`, folder build, icon, version, `PIL._tkinter_finder` |

Вывод: **десктопный слой готов**. 17 вкладок реализованы, 24 — заглушки
(`PlaceholderTab` с причиной из `tabs.REASONS`). Flask (`app/`) оставлен как
legacy-просмотрщик за переключателем `LEGACY`.

## 2. Решение по графике

**Tkinter + ttk + customtkinter, тёмная тема, Pillow для портретов.**

- `emporium_core/project/ui/theme.py` — палитра (`BG #0b0d12`, `GOLD #d4a017`),
  шрифты Segoe UI Variable / Cascadia, `ttk.Style`, rounded cards.
- `widgets.py` — `Avatar`, `StatTile`, `Card`, `DataTable`, `Progress`, `Pager`.
- `tabs.py` — `DashboardTab`, `MarketTab`, `MaterialsStoreTab`, `WarehouseTab`,
  `VenueTab`, `StaffTab`, `PoolTab`, `FinancesTab`, `RegionsTab`, `SavesTab`,
  `SettingsTab`, `LogTab`, `HospitalTab`, `CalendarTab`, `PolicyTab`,
  `HelpTab`, `SchoolTab`.
- `navigation.py` — `NAVIGATION` (37 веб-вкладок в 8 группах) + `EXTRA_TABS`
  (saves, settings, log, help) = 41 вкладка. `LEGACY_ALIASES` маппит старые
  Flask-id на веб-id.

Альтернативы отклонены: PySide6 (+150 МБ), Electron/webview (снова браузер),
pygame (нет форм).

## 3. Архитектура

```
emporium_python/
├─ main.py                          # точка входа exe: DPI → mainloop, --smoke
├─ emporium_core/
│  ├─ engines/…                     # 40 движков
│  ├─ calendar/                    # day_calendar, day_calendar_tabs
│  ├─ support/                     # portrait, shared
│  ├─ security/                    # threat_analysis
│  ├─ campaign/                    # campaign_script, goal_advance, persistence
│  ├─ save_state.py                # save/load/migrate (пакет save/ пуст)
│  ├─ project/
│  │  ├─ desktop/service.py         # CampaignService: new_game, next_week, save, load
│  │  ├─ desktop/preferences.py     # настройки
│  │  └─ ui/
│  │     ├─ app.py                 # EmporiumApp(tk.Tk), шапка, роутер вкладок
│  │     ├─ theme.py               # палитра, шрифты, ttk.Style
│  │     ├─ widgets.py             # Avatar, StatTile, Card, DataTable, Progress, Pager
│  │     ├─ tabs.py                # 17 TabView + REASONS для 24 заглушек
│  │     ├─ navigation.py          # NAVIGATION + EXTRA_TABS + LEGACY_ALIASES
│  │     ├─ dialogs.py             # модальные окна
│  │     ├─ portrait_cache.py      # кэш аватарок
│  │     └─ preload.py             # предзагрузка
│  └─ ...
├─ assets/
│  ├─ emporium.ico
│  ├─ icons/*.png                  # 36 иконок 96×96
│  └─ portraits/<region>/<sex>/*.jpg  # 2432 baseline
├─ emporium.spec                   # PyInstaller
├─ build_offline.ps1 / .cmd        # сборка офлайн-пакета
└─ launch_emporium.bat / .ps1       # интерактивное меню
```

Правило: **вкладка не содержит игровой логики**. `TabView.build(parent)` рисует,
`refresh(state)` обновляет, данные готовит `CampaignService`. Тесты вкладок —
без окна, через `view_*` helpers.

## 4. Этапы и оценки

| Этап | Работа | Оценка | Статус |
|---|---|---|---|
| W1 | `theme.py` + `widgets.py` + shell | 1–2 дня | Готово |
| W2 | 17 вкладок на движках | 5–7 дней | Готово |
| W3 | Портреты, сетка, пагинация | 2–3 дня | Готово |
| W4 | Сейвы/автосейв/настройки | 1–2 дня | Готово |
| W5 | `calendar`, `support`, `security`, `campaign` | 3–4 дня | Готово |
| W6 | PyInstaller, иконка, `build_offline.ps1`, smoke | 1 день | Готово |
| W7 | Оставшиеся 24 вкладки, полировка | 5–8 дней | Частично (заглушки) |

## 5. Риски

1. **Пустой `save/`** — логика в `save_state.py`, пакет не выделен. Митигация:
   перенести в `save/` при следующем рефакторинге.
2. **24 заглушки** — вкладки (Арена, Караваны, Аукцион и др.) без реализации.
   Митигация: W7 закрывает по мере порта.
3. **DPI/шрифты** — Segoe UI Variable в Windows 11, моно для цен. Тест на 125 % и 150 %.
4. **PyInstaller + Python 3.15** — проверено, работает.

## 6. Definition of Done

- `Emporium.exe` запускается на чистой Windows 11, офлайн, с портретами.
- 17 вкладок на реальных сейвах, «Следующая неделя» пересчитывает казну и обновляет UI.
- Сохранение → перезапуск → загрузка даёт идентичное состояние.
- `pytest` ≥ 493 в зелёном, `ruff` без замечаний, zip-релиз с чек-суммой.