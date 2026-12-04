# Plan: desktop UX and navigation

The desktop app reproduces the information architecture of the web client
(`app/src/appNavigation.ts`, 37 game tabs), plus 4 shell tabs (saves,
settings, log, help) = 41 total.

## Shell

```
┌───────────────────────────────────────────────────────────────────────────┐
│ ЭМПОРИУМ   Кампания «…»   Неделя 7 · День 3        145 000 ₽   Ур. 4  +2 100₽│  ← header
│                                                   [Следующая неделя →]     │
├──────────────┬────────────────────────────────────────────────────────────┤
│ ОСНОВНОЕ     │  Командный центр                                           │
│  ▸ Центр     │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  ▸ Рынок     │  │ Казна    │ │ Доход    │ │ Ростер   │ │ Репутация│       │
│ ЗАВЕДЕНИЯ    │  │ 145 000  │ │ +2 100   │ │ 18 / 48  │ │ 62       │       │
│  ▸ Дом       │  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
│  ▸ Стрип     │  ┌──────────────────────────────────────────────────┐      │
│  ▸ Салон     │  │ Отчёт недели 7 — статьи, суммы, итог             │      │
│ ПЕРСОНАЛ     │  └──────────────────────────────────────────────────┘      │
│ ЭКОНОМИКА    │                                                            │
│ ТОРГОВЛЯ     │                                                            │
│ СЕРВИС       │                                                            │
│ РАЗВИТИЕ     │                                                            │
│ СИСТЕМА      │                                                            │
└──────────────┴────────────────────────────────────────────────────────────┘
```

- Sidebar 232 px, collapsible to 56 px icon rail (`Ctrl+B`).
- Header is sticky; treasury turns red below zero, week/day from the calendar.
- Status bar (bottom, 22 px): last autosave, save slot, engine version, warnings count.

## Tab groups → screens

Реальные группы из `emporium_core/project/ui/navigation.py`:

| Group | Tabs (id) | Source of data |
|---|---|---|
| ОСНОВНОЕ | dashboard, market, global_market, region_profiles | `CampaignState` + `WeeklyFinanceReport` |
| ЗАВЕДЕНИЯ | roster, pleasure_house_prisoners, trait_chats, strip_club, salon | venue engines |
| ПЕРСОНАЛ | facilities_staff, staff, hiring, school, school_kindergarten, correction_center, self_development | `employees`, `market_pool`, `school` |
| ЭКОНОМИКА | finances, regions, buildings, auction_house, decrees, board | `funds`, `market_demand`, `auxiliary_buildings` |
| ТОРГОВЛЯ | slave_market, supply_contracts, contracts, caravans, capture_ops | `slave_contracts`, `contracts`, `caravans` |
| СЕРВИС | hospital, rest_zone, security_service, bdsm_room | `hospital`, guards |
| РАЗВИТИЕ | race, wasteland, meta, bondage_arena, arena_career, arena_management, training_grounds, arena_spectator | `race`, `shooter_career`, `day_calendar`, `meta_progress` |
| СИСТЕМА | saves, settings, log, help | save slots, settings, `log` |

Реализованные классы в `tabs.py` (17): `DashboardTab`, `MarketTab`,
`MaterialsStoreTab`, `WarehouseTab`, `VenueTab`, `StaffTab`, `PoolTab`,
`FinancesTab`, `RegionsTab`, `SavesTab`, `SettingsTab`, `LogTab`,
`HospitalTab`, `CalendarTab`, `PolicyTab`, `HelpTab`, `SchoolTab`.
Остальные 24 — `PlaceholderTab` с причиной из `tabs.REASONS`.

## Behaviour

- A tab is built on first visit and cached; switching back calls `refresh(state)` only.
- «Следующая неделя →» asks for confirmation when the treasury would go negative, shows
  a modal report after the tick, and refreshes the visible tab.
- Roster-style screens use the grid + pager (8 per page); sorting persists per tab.
- Any `CampaignState` change goes through `CampaignService`, then the shell emits
  `refresh_all()` so the header numbers never drift from the body.
- Nothing is modal-by-default: modals only for confirmations, save/load and the weekly
  report.

## Accessibility and keyboard

- `Tab` order follows the reading order; focused buttons have a gold 2 px ring.
- Contrast ≥ 4.5:1 for body text on `PANEL`; muted text only for secondary labels.
- All actions available from the «Меню» button in the header (keyboard-only path).

## Definition of Done

- 17 tabs implemented in 2.0.0, 24 listed as «в разработке» with a reason.
- Header always matches the body (test: after each service call the header fields equal
  the state fields).
- Window remembers size/position and sidebar state across restarts.