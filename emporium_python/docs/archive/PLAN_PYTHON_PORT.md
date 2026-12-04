# План: порт emporium-app на Python (v2)

> v2: scope расширен по решению «всё переноси» — переносим **всю детерминированную
> логику за всеми 37 вкладками** живого сайта `https://seganedurov2.github.io/`
> (репозиторий `origin` = `seganedurov2.github.io`), а не только 34 `*Engine.ts`.
> Инвентарь и границы пересчитаны по фактическому дереву `src/` (ветка `zbh-app`).

## 1. Цель и рамки

Портировать **детерминированное игровое ядро** emporium-app на Python как самостоятельный
headless-пакет с тестами на pytest. «Всё что на сайте» = вся логика, которая делает 37 вкладок
`appNavigation.ts` играбельными: движки, арена/Bondage Arena, служба безопасности, календарь,
кампания/неделя, сейвы и миграции, RNG, типы, валюта.

**Почему не весь React/TS-код 1:1:** визуальный/платформенный слой (React-компоненты, three.js,
shooter-рендер, Capacitor, Telegram, TON, PWA, звук, 3D-портреты, i18n) — это не детерминированная
логика, а рендер и платформенные API; в headless-ядре они не воспроизводимы и не нужны. В scope
входит **вся логика**, в вне scope — **рендер и платформа** (см. §2.4, Tier C).

**Объём:** ~22.2k строк детерминированной логики (34 движка = 12,316; shooter/arena = 5,207;
прочая логика ≈ 4,707). Это больше, чем «12.3k движков» из v1, ровно на величину арены/безопасности/
календаря/кампании, которые v1 не учитывал.

**В scope (Tier A+B):** типы, RNG, currency, assetUrl-заглушка, все `*Engine.ts`, shooter/arena
логика, threatAnalysis, dayCalendar, campaign*, saveState + миграции, support-калькуляторы, тесты-паритет.
**Вне scope (Tier C):** React-компоненты, 3D-рендер, shooter-рендер (`.tsx`), TON/блокчейн, Telegram,
Capacitor/PWA, звук, 3D-портреты, i18n, бэкапы/импорт-экспорт файлов, modLoader.

## 2. Инвентарь (фактический, `src/`)

### 2.1 Движки — 34 файла, 12,316 строк
Тесты есть у **19**: auctionHouse, beautySalon, buildings, captureOps, caravanRaids, chiefDoctor,
decrees, employees, events, exhaustion, expansionEvents, hospital, marketEconomy, marketImprovements,
metaProgress, race, restZone, school, slaveContracts.
Тестов **нет** у **15** (нужны свежие Python-тесты, паритета нет): administrator, bankruptcy,
contracts, correction, event, game, hierarchy, pleasureHouse, pregnancy, prisonerNarrative,
psychologist, selfDevelopment, stripClub, synergy, wound.

### 2.2 Арена / shooter-логика — 7 файлов, 5,207 строк (вне `*Engine.ts`, но в scope)
`matchEngine.ts` (2105), `weapons.ts` (951), `career.ts` (836), `matchScoreboard.ts` (598),
`types.ts` (421), `replayStore.ts` (187), `arenaLeaderboard.ts` (109). Все имеют `*.test.ts`.

### 2.3 Прочая детерминированная логика — ≈4,707 строк
`campaignWeek.ts` (1212), `saveState.ts` (998), `dayCalendar.ts` (549), `campaignScript.ts` (328),
`threatAnalysis.ts` (243), `expansionTypes.ts` (203), `campaignPersistence.ts` (179),
`campaignGoalAdvance.ts` (134), `rosterSort.ts` (111), `settings.ts` (91), `currency.ts` (81),
`terminology.ts` (81), `staffingCalculator.ts` (65), `titleScreen.ts` (63), `weekRandom.ts` (50),
`supplyRisk.ts` (49), `dayCalendarTabs.ts` (44), `marketRefreshLogic.ts` (42), `escapeStack.ts` (38),
`campaignWeekConstants.ts` (20), `multiplayerConfig.ts` (116), `assetUrl.ts` (10).

### 2.4 Tier C — вне scope (рендер/платформа/IO), не переносится
`telegram.ts` (362), `dataProtection.ts` (217), `portraitAssets.ts` (183), `i18n.ts` (180),
`backup.ts` (146), `modLoader.ts` (123), `sound.ts` (120), `multiplayerConfig`*(сетевой слой)*,
`tonFinance.ts` (91), `pwaInstall.ts` (83), `portrait3dSupport/Flag`, `saveImportExport.ts` (37),
`useBtcRate/useBinRate` (React-хуки), `appNavigation.ts` (50, используется только как матрица
покрытия 37 вкладок, не портируется).

## 3. Архитектура пакета

```
python_core/
  pyproject.toml              # setuptools/hatch, requires-python >=3.11
  src/emporium_core/
    __init__.py
    rng.py                    # SeededRandom, create_seeded_random (бит-в-бит LCG)
    types.py                  # expansion_types + game types → dataclass/Literal/Enum
    asset_url.py              # identity-заглушка
    currency.py               # format_money и пр.
    engines/                  # 34 движка, по модулю на файл
      employees.py buildings.py game.py ... (см. §2.1)
    arena/                    # shooter-логика: match.py weapons.py career.py
                              #   scoreboard.py replay.py leaderboard.py types.py
    security/                 # threat_analysis.py
    calendar/                 # day_calendar.py, tabs.py
    campaign/                 # week.py script.py persistence.py goal_advance.py constants.py
    support/                  # roster_sort.py staffing.py settings.py terminology.py
                              #   title_screen.py supply_risk.py escape_stack.py
                              #   market_refresh.py multiplayer_config.py
    save/
      state.py migrations.py
  tests/
    test_employees.py ...     # зеркала *.test.ts (19 шт.)
    test_<engine>_fresh.py    # для 15 движков без TS-теста
    test_week_fixtures.py     # golden-фикстуры недели
    test_tab_coverage.py      # матрица 37 вкладок → модули
```

## 4. Конвенции TS → Python
- `type X = 'a' | 'b'` → `Literal['a','b']` (или `Enum`, где важен набор).
- `interface Foo { ... }` → `@dataclass(slots=True)` / `frozen=True` для value-объектов.
- `RandomFn = () => number` → `Callable[[], float]`.
- `assetUrl(path)` → `lambda p: p` (identity).
- `import type` → `from __future__ import annotations` + `TYPE_CHECKING`.
- Чистые функции → модульные функции без классов (как в TS).
- `readonly`/`?` → `field(default=...)` / `T | None`.
- Числа: TS `number` = float; денежные/штучные — `int` там, где TS делает `Math.round`.

## 5. Детерминизм (критично)
`rng.py` повторяет `weekRandom.ts` **бит-в-бит**: LCG `MULTIPLIER=6364136223846793005`,
`INCREMENT=1442695040888963407`, маска 64 бита (`BigInt.asUintN(64, …)`), `state==0 → INCREMENT`,
вывод `(state >> 11) / 2**53`. Проверяется golden-фикстурой недели: одинаковый seed → одинаковая
последовательность и одинаковый итог недели, как в `weekFixtures.test.ts`. Без этого порт
бессмысленен для баланса/ИИ. Тот же LCG уже используется в Unity-порте
(`Emporium.Core.Abstractions.SeededRandomSource`) — Python становится третьей эталонной реализацией.

## 6. Порядок портирования (по зависимостям)
1. **Фундамент:** `rng`, `types` (expansion + game), `asset_url`, `currency`.
2. **Листья-движки:** employees, buildings, beautySalon, stripClub, pleasureHouse, school, restZone,
   race, metaProgress, marketEconomy, marketImprovements, bankruptcy, decrees, events/event,
   exhaustion, wound, synergy, contracts, hierarchy, pregnancy, psychologist, selfDevelopment.
3. **Средний слой:** hospital, pregnancy, hierarchy, contracts, slaveContracts, captureOps,
   caravanRaids, correction, chiefDoctor, administrator, auctionHouse, expansionEvents, prisonerNarrative.
4. **Арена:** arena/types → weapons → match → scoreboard → replay → leaderboard → career.
5. **Безопасность/календарь:** threat_analysis, day_calendar(+tabs).
6. **Кампания:** campaignWeek(+constants) → campaignScript → campaignGoalAdvance → campaignPersistence.
7. **Агрегатор:** `game` (gameEngine.ts).
8. **Сейвы:** `save.state` + `save.migrations` (последними).
9. **Support:** roster_sort, staffing, settings, terminology, title_screen, supply_risk, escape_stack,
   market_refresh, multiplayer_config.

Каждый движок/модуль портируется вместе со своим `*.test.ts` → `tests/test_*.py`; где TS-теста нет —
пишется свежий Python-тест.

## 7. Фазы
- **Phase 0 — каркас:** pyproject, структура пакета, `rng.py` + тест паритета LCG, `types.py`,
  `currency.py`, `asset_url.py`. Критерий: `pytest` зелёный, LCG совпадает с TS.
- **Phase 1 — движки (34):** по списку §6.2–6.3, каждый с тестом (19 паритет + 15 свежих).
- **Phase 2 — арена + безопасность + календарь:** shooter-логика, threatAnalysis, dayCalendar.
- **Phase 3 — кампания + агрегатор:** campaignWeek/Script/persistence/goalAdvance, gameEngine.
- **Phase 4 — сейвы и миграции:** saveState, обратная совместимость старых слотов.
- **Phase 5 — golden-фикстуры + покрытие:** weekFixtures, матрица 37 вкладок, сверка с TS-эталоном.

## 8. Верификация
- `pytest` в `python_core/` — зелёный; для 19 движков число тестов ≥ числа в `*.test.ts`;
  для 15 без-тестовых — непустой свежий набор.
- Golden-фикстура недели: для набора seed'ов итог недели совпадает с TS-эталоном
  (экспорт эталона из `weekFixtures.test.ts` в JSON, сравнение в pytest).
- **Матрица покрытия 37 вкладок** (`test_tab_coverage.py`): каждая вкладка `appNavigation.ts`
  ссылается минимум на один портированный модуль (см. §9).
- Ручная сверка 2–3 сценариев (найм, продвижение недели, банкротство) между TS-дев-сервером и Python.
- Линт: `ruff check` + `mypy` (strict) — зелёные.

## 9. Матрица покрытия вкладок → модули (37 вкладок `appNavigation.ts`)
| Вкладка | Модули |
|---|---|
| dashboard | engines.game |
| market | engines.employees, engines.market_economy |
| roster | engines.pleasure_house |
| pleasure_house_prisoners | engines.pleasure_house, engines.prisoner_narrative |
| trait_chats | engines.prisoner_narrative |
| strip_club | engines.strip_club |
| school_kindergarten / school | engines.school |
| correction_center | engines.correction |
| self_development | engines.self_development |
| caravans | engines.caravan_raids |
| race | engines.race |
| capture_ops | engines.capture_ops |
| security_service | security.threat_analysis |
| bdsm_room | arena.match, engines.prisoner_narrative |
| hospital | engines.hospital |
| rest_zone | engines.rest_zone |
| salon | engines.beauty_salon |
| buildings | engines.buildings |
| facilities_staff / staff / hiring | engines.employees, support.staffing |
| slave_market | engines.slave_contracts, engines.market_economy |
| supply_contracts | engines.slave_contracts, support.supply_risk |
| contracts | engines.contracts |
| auction_house | engines.auction_house |
| decrees | engines.decrees |
| board | engines.hierarchy, engines.administrator |
| finances | engines.market_economy, engines.bankruptcy |
| regions | engines.market_economy, engines.expansion_events |
| meta | engines.meta_progress |
| wasteland | engines.events, engines.expansion_events |
| bondage_arena | arena.match, arena.scoreboard |
| arena_career | arena.career |
| arena_management | arena.career, arena.leaderboard |
| training_grounds | arena.career, arena.weapons |
| arena_spectator | arena.replay, arena.scoreboard |

## 10. Состояние на 2026-12-01 (сверено с `app/python_core`, не по оценкам)

Canonical-ядро `E:\emporium\app\python_core\src\emporium_core` (зеркало в `emporium_python/emporium_core`)
уже закрывает **большую часть** этого плана. Расхождение с §2 — в том, что инвентарь плана описывает
TS-исходники, а не то, что уже портировано рядом с игрой.

| Блок §2 | В плане (TS) | Факт в `python_core` | Статус |
|---|---|---|---|
| 2.1 движки | 34 файла / 12,316 строк | 34 файла / **8,643** строк | портированы все 34 |
| 2.2 арена | 7 файлов / 5,207 | 7 файлов / **3,352** | портированы все 7 |
| 2.3 прочая логика | ≈4,707 | `calendar` 2/528, `campaign` 5/743, `security` 1/229, `support` 2/637, `content` 1/149, `save_state` 410, `types` 194, `rng` 52, `currency` 50, `asset_url` 9 | частично |
| `engines/game.py` | 1 файл | **есть** | портирован |

### 10.1 Что осталось (фактический бэклог)

1. **Кампания/неделя — главное расхождение.** `campaignWeek.ts` (1212 строк) **не имеет Python-порта**:
   в `campaign/` лежат только `campaign_constants`, `campaign_script`, `campaign_goal_advance`,
   `campaign_persistence`, `arena_season`; функции `advance_campaign_week` нет нигде в пакете.
   Это Phase 3 — единственный крупный недопорт. Следствие: golden-фикстуры недели (§5, §8 Phase 5)
   нечем сверять, пока неделя не портирована и `test_week_fixtures.py` не написан.
2. **Сейвы/миграции:** есть один `save_state.py` (410 строк), нет разделения `save/state.py` +
   `save/migrations.py` из §3 — миграции старого формата слотов не выделены.
3. **Support-калькуляторы:** модулей `roster_sort`, `staffing`, `settings`, `terminology`,
   `title_screen`, `supply_risk`, `escape_stack`, `market_refresh`, `multiplayer_config` нет;
   `support/` = `portrait.py` + `shared.py` (portrait по плану — Tier C).
4. **Тесты:** в `python_core` своего `tests/` нет — прогон идёт из `emporium_python/tests`
   (31 файл, 489 тестов); на 2026-12-01 — **403 passed / 86 failed** из-за расхождения
   camelCase-моделей с тестами, плюс `test_decrees.py` требует отсутствующую `cryptography`.
5. **Верификация §8:** `test_tab_coverage.py` нет; `ruff`/`mypy` в план не настроены и не прогонялись.
6. **Tier C vs факт:** `i18n.py`, `support/portrait.py`, `gui.py`/`gui_simulator.py` в ядре есть,
   хотя по §2.4 они вне scope — уточнить, оставлять ли (GUI-слой уже используется десктопом).
7. **Дубль `week_random`:** LCG-эталон живёт только в `emporium_core/rng.py` (52 строки; совпадает
   с `weekRandom.ts` бит-в-бит: multiplier/increment/mask64/`>>11`/2^53), отдельного
   `week_random.py` нет. При порте `campaignWeek` решение о разделении `rng.py` / `week_random.py`
   (§3) нужно принять до начала Phase 3, иначе LCG расползётся в двух реализациях.

### 10.2 Риски (оставшиеся)

- **Объём вырос до ~22k строк** (v1 оценивал 12.3k): арена/безопасность/календарь/кампания
  добавляют ~10k. Это несколько фаз, не один заход.
- **Порядок работ нужно пересмотреть:** Phase 1 (движки) и Phase 2 (арена/безопасность/календарь)
  фактически закрыты; основной объём — Phase 3 (campaignWeek) и Phase 4 (миграции сейвов).
- **15 движков без TS-тестов** — паритет невозможен, нужны свежие тесты; риск скрытых расхождений
  выше, golden-фикстуры частично компенсируют.
- **Трактовка «всё переноси»:** переносим всю *логику*; платформа/IO/рендер (Tier C, §2.4) — нет,
  т.к. это не детерминированная логика. Если нужен и Tier C (например, Telegram/TON) — это отдельный
  интеграционный слой, не headless-ядро.
- **Конфликт с Godot-портом:** Python-ядро и Unity/Godot-порт дублируют логику; решить, Python —
  песочница для баланса/ИИ или замена. LCG уже общий (3 реализации) — это плюс к синхронизации.
- **saveState (998 строк)** — самая рискованная часть (миграции, обратная совместимость старых слотов).
- **Constraint'ы релиза:** стабилизация 0.3.8 и «не трогать `*Engine.ts`» — Python-порт идёт **рядом**,
  TS-движки не трогаются.