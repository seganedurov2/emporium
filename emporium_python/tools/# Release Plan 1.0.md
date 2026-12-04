# Release Plan 1.0.3 — python_core (desktop consolidation)

## Обзор

**Базовая версия:** 1.0.2  
**Целевая версия:** 1.0.3  
**Runtime:** Python 3.15.2, Windows 11  
**Статус:** Чёрновик

1.0.3 — промежуточный релиз между 1.0.2 (версионная синхронизация всех проектов) и 1.0.4 (Python 3.15.2 стабилизация). Фокус: устранение дрифта между двумя копиями `emporium_core`, консолидация десктоп-сборки (`Emporium.exe`), закрытие критических пробелов в движках и подготовка к 3.15.2.

---

## Текущее состояние (измерено 2026-12-01)

| Компонент | Состояние |
|-----------|-----------|
| `emporium_core/__init__.py` | `__version__ = "1.0.2"` |
| `emporium.spec` | PyInstaller spec, `console=False`, но нет GUI-иконок/ресурсов в build |
| `main.py` | Точка входа Tk-десктопа, smoke-тест всех вкладок |
| `emporium_core/engines/` | ~35 движков, но много `*_fix*.py` / `*_patch*.py` дублей |
| `emporium_core/save/` | **пустая** директория — save_state.py лежит в корне пакета |
| `emporium_core/campaign/` | campaign_script, campaign_persistence, campaign_goal_advance, campaign_constants, arena_season |
| `emporium_core/arena/` | match_engine, weapons, career, scoreboard, replay, leaderboard, types |
| `emporium_core/security/` | threat_analysis |
| `emporium_core/calendar/` | day_calendar, day_calendar_tabs |
| `emporium_core/support/` | portrait, shared |
| `emporium_core/ui/` | app, dialogs, portrait_cache, preload, tabs, theme, widgets |
| `emporium_core/desktop/service.py` | CampaignService — неделя, найм, строительство, сейвы (слоты 1–10) |
| `tests/` | 493 passed (7 pydantic deprecation warnings) |
| `app/` | Легаси Flask + Jinja2 веб-UI (12 шаблонов, CDN-зависимость) |

**Критические проблемы:**
1. Два дрифтующих экземпляра `emporium_core`: `emporium_python/emporium_core/` (старше) и `app/python_core/src/emporium_core/` (новее, каноничный по CORE_PARITY_PLAN).
2. `save/` пуста — миграция сейвов не в пакете `save/` по плану PLAN_PYTHON_PORT.
3. `emporium.spec` не включает GUI-ресурсы, иконки, портреты.
4. 7 pydantic deprecation warnings в тестах.

---

## Цели 1.0.3

1. **Одна каноничная копия `emporium_core`** — синхронизация, удаление drifted дублей, `tools/sync_core.py` с `--check`.
2. **Стабильная десктоп-сборка** — `Emporium.exe` запускается на чистой Windows 11, порты и иконки из локальных ассетов.
3. **Закрытие критических пробелов движков** — 15 неохоченных движков получают тесты, `save/` наполняется по структуре PLAN_PYTHON_PORT.
4. **Подготовка к Python 3.15.2** — устранение pydantic deprecation warnings, совместимость кода.

---

## Вехи

### M1: Консолидация кодовой базы (один `emporium_core`)

| Задача | Описание |
|--------|----------|
| M1.1 | Определить каноничную копию (`app/python_core/src/emporium_core` по CORE_PARITY_PLAN) |
| M1.2 | Обновить `tools/sync_core.py` — `--check` падает на дрифт между копиями |
| M1.3 | Удалить drifted дубли `*_fix*.py` / `*_patch*.py` в `emporium_python/emporium_core/engines/` |
| M1.4 | Привести imports в `emporium_python/emporium_core/` к каноничной копии |
| M1.5 | CI-шаг: `sync_core.py --check` на PR |

**Приёмка:** одна копия, `--check` зелёный, нет `*_fix*.py` / `*_patch*.py` в движках.

### M2: Структура пакета по PLAN_PYTHON_PORT

| Задача | Описание |
|--------|----------|
| M2.1 | Создать `emporium_core/save/` с `state.py` и `migrations.py` (перенести из `save_state.py`) |
| M2.2 | Обновить imports в `desktop/service.py` и `ui/` на новый пакет `save` |
| M2.3 | Добавить `__init__.py` в `save/` с реэкспортом `migrateCampaignState` |
| M2.4 | Проверить, что `save_state.py` в корне больше не импортируется напрямую |

**Приёмка:** `import emporium_core.save.state` работает, save_state.py не используется.

### M3: Стабильность десктоп-сборки

| Задача | Описание |
|--------|----------|
| M3.1 | `emporium.spec`: добавить `datas` для `assets/`, `version_info.txt`, иконку |
| M3.2 | `hiddenimports`: добавить `tkinter`, `PIL`, `customtkinter` (если не хватает) |
| M3.3 | Собрать `dist/Emporium/Emporium.exe` через PyInstaller |
| M3.4 | Smoke-тест: запуск exe → новая игра → портрет виден → неделя → сохранение → перезагрузка → загрузка |

**Приёмка:** exe запускается без Python на целевой машине, все шаги smoke проходят.

### M4: Тестирование движков и паритет

| Задача | Описание |
|--------|----------|
| M4.1 | Написать свежие тесты для 15 движков без TS-тестов (administrator, bankruptcy, contracts, correction, event, game, hierarchy, pleasure_house, pregnancy, prisoner_narrative, psychologist, self_development, strip_club, synergy, wound) |
| M4.2 | Добавить parity-файлы для ключевых движков (input/seed/expected) |
| M4.3 | Устранить 7 pydantic deprecation warnings |
| M4.4 | Цель: ≥ 520 тестов, `pytest` зелёный |

**Приёмка:** все 35 движков имеют тесты, 0 deprecation warnings, ≥ 520 passed.

### M5: Документация и релиз

| Задача | Описание |
|--------|----------|
| M5.1 | Обновить `README.md` — структура, команды, версия 1.0.3 |
| M5.2 | Добавить `docs/CHANGELOG.md` секцию v1.0.3 |
| M5.3 | Обновить `version_info.txt` на 1.0.3 |
| M5.4 | Обновить `docs/PLAN_PYTHON_PORT.md` при необходимости |

**Приёмка:** changelog содержит v1.0.3, версия везде 1.0.3.

---

## Определение готовности (DoD)

- [ ] Одна каноничная копия `emporium_core`, `sync_core.py --check` зелёный
- [ ] `emporium_core/save/` существует с `state.py` + `migrations.py`
- [ ] `dist/Emporium/Emporium.exe` собирается и запускается на чистой Windows 11
- [ ] Smoke: новая игра → неделя → портрет → сохранение → перезагрузка → загрузка
- [ ] Все 35 движков имеют тесты, `pytest` ≥ 520 passed
- [ ] 0 pydantic deprecation warnings
- [ ] `version_info.txt`, `__init__.py`, changelog — 1.0.3

---

## Связанные документы

- `docs/PLAN_PYTHON_PORT.md` — полный план порта (структура пакета, порядок движков)
- `docs/CORE_PARITY_PLAN.md` — паритет с TypeScript, одна каноничная копия
- `docs/PLAN_WINDOWS_DESKTOP.md` — план 2.0.0 (нативный десктоп, 37 вкладок)
- `docs/RELEASE_PLAN_1_0_4_PYTHON.md` — следующий релиз (Python 3.15.2, GUI fix)
- `docs/RELEASE_PLAN_1_0_5_PYTHON.md` — Windows 11 полная графика
- `docs/RELEASE_PLAN_1_0_6_PYTHON.md` — полная миграция веб-клиента

---

## Исключения из 1.0.3 (переходят в 1.0.4+)

- Python 3.15.2 как целевой runtime (базовая совместимость есть, полный переход — в 1.0.4)
- Замена `-zoomed` в `gui.py` (в 1.0.4 M2)
- 3D-рендеринг (в 1.0.5)
- 18 оставшихся вкладок из 37 (в 2.0.0)