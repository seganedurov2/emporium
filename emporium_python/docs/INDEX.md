# Emporium Python Port — Documentation Index

Актуальная документация для Windows 11 desktop (v2.0.0).
Архивные release-планы (0.x) перенесены в `archive/`.

## Актуальные документы (9 планов + CHANGELOG + INDEX + USER_GUIDE)

| Document | What it answers |
|---|---|
| `PLAN_WINDOWS_DESKTOP.md` | Release plan 2.0.0: milestones M1–M6, definition of done |
| `PLAN_WINDOWS_DESKTOP_RU.md` | Тот же план по-русски: решения, архитектура, оценки |
| `UX_NAVIGATION_PLAN.md` | Shell layout, 8 tab groups, 41-tab map, behaviour rules |
| `FORMS_PLAN.md` | Widgets from `widgets.py`, input formats, validation, hotkeys |
| `ASSETS_PLAN.md` | Fonts (Segoe UI Variable/Cascadia), 36 icons, 2432 portraits, theme tokens |
| `SAVE_SYSTEM_PLAN.md` | `Campaign` state, JSON saves in `%APPDATA%\Emporium\saves`, weekly tick |
| `CORE_PARITY_PLAN.md` | Engine parity with TS (40 engines), determinism, canonical copy |
| `PACKAGING_PLAN.md` | PyInstaller 6.22.3, `Emporium.exe`, folder build, `build_offline.ps1` |
| `TESTING_PLAN.md` | Quality gate, 60 test files, CI `windows-latest`, known issues |
| `WINDOWS11_USER_GUIDE.md` | Установка, запуск, сейвы, DPI, горячие клавиши, сборка |
| `CHANGELOG.md` | Main project changelog |

Measured baseline (2026-11-30, Python 3.15.2): `pytest` — 493 passed; 40 engines;
17 tabs implemented + 24 placeholders; `emporium.spec` `console=False` folder build;
`emporium_core/save/` empty (logic in `save_state.py`).

## Скрипты запуска и сборки (в корне проекта)

| Script | Назначение |
|---|---|
| `launch_emporium.bat` | Интерактивное меню: Desktop / Web / Build / Exit |
| `launch_emporium.ps1` | То же меню для PowerShell |
| `build_offline.ps1` | Сборка офлайн-пакета: PyInstaller → smoke → zip → SHA-256 |
| `build_offline.cmd` | Обёртка `build_offline.ps1` для cmd |
| `main.py` | Точка входа desktop-приложения (Tkinter, `pythonw main.py`, `--smoke`) |
| `emporium.spec` | Конфигурация PyInstaller (folder build, `console=False`, icon, version) |

Подробности — в `WINDOWS11_USER_GUIDE.md`.

## Архив (docs/archive/)

Release-планы `RELEASE_PLAN_0.1.0` … `RELEASE_PLAN_1_0_6_PYTHON.md`, `PLAN_1_0_1.md`,
`PLAN_PYTHON_PORT.md`; специализированные планы (`UNITY_PORT_PLAN`,
`WEB_MIGRATION_INVENTORY`, `RACE_PLAN_2026-11-08`, `RC_0.9.0_RUN_REPORT`); changelogs
`CHANGELOG_APOCALYPTIC_WORLD_*`; safety/ops-документы (`safety-mezzanine`,
`safety-boiler`, `network-admin`, `debian-setup`).

## Quick Access via Python

```python
from docs import list_docs, read_doc, search_docs, get_changelog, get_python_port_plan

print(list_docs())                              # актуальные .md
print(list_docs(include_archive=True))          # + archive/
print(read_doc("PLAN_WINDOWS_DESKTOP.md"))
results = search_docs("LCG")                    # ищет и в archive/ по умолчанию
for r in results:
    print(r['file'], r['matches'])
```

## CLI Usage

```bash
python -m docs list
python -m docs read PLAN_WINDOWS_DESKTOP.md
python -m docs search "deterministic"
python -m docs changelog
python -m docs plan
python -m docs latest
```