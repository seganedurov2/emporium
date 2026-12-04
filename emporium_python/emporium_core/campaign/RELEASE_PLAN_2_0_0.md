Обзор
База: 1.0.7 (стабилизация) → 2.0.0 (нативный десктоп, ре-фреймворк) Runtime: Python 3.15.2 (основной), 3.14.10 (второй); Windows 11 + Linux Статус: Чёрновик

Дорожная карта 1.0.7 → 2.0.0 через промежуточные стабилизации:
- 1.0.8 — дозавершение 1.0.7 (save, детерминизм, офлайн, кроссплатформа, RC-чистота, см. RELEASE_PLAN_1_0_8.md)
- 1.0.9 — пред-2.0.0 зачистка и репетиция сборки Emporium.exe
- 2.0.0 — нативный ре-фреймворк: 37 вкладок, Emporium.exe, Tkinter→нативный десктоп

Далее: 2.1.0 — 18 вкладок; 3D — 1.0.5.

Текущее состояние (измерено 2026-12-02)
Компонент	Состояние
emporium_core/__init__.py	__version__ = "1.0.7"
version_info.txt	filevers/prodvers = (1,0,7,0)
tests/	493 passed, 7 pydantic deprecation warnings
GUI	Tkinter/ttk; масштаб только 100 %
Save	emporium_core/save/ в progress (см. RELEASE_PLAN_1_0_8.md)
Offline	частично CDN-зависимости
Вкладки	17 реализовано + 24 placeholder (веб); десктоп — не開始но

---

## 1.0.8 — завершение стабилизации 1.0.7
(см. RELEASE_PLAN_1_0_8.md)
Цель: довести до DoD 1.0.7, версия 1.0.8 везде, gate зелёный.
Вход в 1.0.9 только после: 0 deprecation, ≥ 540 тестов, 0 внешних запросов, sync_core.py --check=0.

## 1.0.9 — пред-2.0.0 зачистка и репетиция сборки
Цель: подготовить кодовую базу к ре-фреймворку 2.0.0, отработать пайплайн сборки Emporium.exe без изменений UI.

Задачи
M9.1	Удалить все *_fix*/*_patch* дубли и синхронизировать sync_core.py --check=0
M9.2	Привести все __init__.py версии к 1.0.9; version_info.txt → (1,0,9,0)
M9.3	docs/CHANGELOG.md — секция v1.0.9; release notes
M9.4	Полная отладка build_offline.ps1 + emporium.spec (datas: assets/, portraits/, шрифты, иконки)
M9.5	Сборка Emporium.exe (PyInstaller, console=False) — smoke на Windows + Linux
M9.6	Запуск полного gate: ruff + mypy strict + pytest ≥ 540, 0 warnings
Приёмка: Emporium.exe собирается и запускается; версия 1.0.9 везде; gate зелёный.

## 2.0.0 — нативный ре-фреймворк (Emporium.exe, 37 вкладок)
Цель: перенести десктоп с Tkinter/веб-заглушек на нативный десктоп с 37 вкладками, единый ejecutable Emporium.exe.

Задачи
M20.1	Архитектура нативного десктопа: выбор фреймворка (PyQt/PySide/Tkinter-натив), структура окон, меню, стили
M20.2	Перенос save-системы (emporium_core.save) в нативный десктоп, миграция сохранений 1.0.x → 2.0.0
M20.3	Реализация 37 вкладок десктопа (вместо 17 веб + 24 placeholder)
M20.4	Офлайн-первое приложение: все ассеты/шрифты/иконки внутри Emporium.exe, 0 внешних запросов
M20.5	Кроссплатформа: Windows 11 + Linux, DPI-aware (100/125/150 %), remembered geometry
M20.6	Поддержка Python 3.14.10 и 3.15.2, tkinter fallback при отсутствии нативного фреймворка
M20.7	Сборка Emporium.exe (PyInstaller, console=False, один файл), код signing (если применимо)
M20.8	Полный gate 2.0.0: ruff + mypy strict + pytest ≥ 600, 0 warnings, 0 deprecation
M20.9	docs/CHANGELOG.md — секция v2.0.0; release notes; smoke-лог
M20.10	Версия 2.0.0 везде (__init__.py, version_info.txt)
Приёмка: Emporium.exe запускается на Windows + Linux, 37 вкладок работают, офлайн, gate зелёный, версия 2.0.0 везде.

DoD (2.0.0)
- Emporium.exe собирается и запускается (Windows 11 + Linux)
- 37 нативных вкладок, без placeholder-заглушек
- Save/load/migrate работают, совместимы с 1.0.x
- 0 внешних сетевых запросов
- DPI 100/125/150 %, remembered geometry
- Python 3.14.10 и 3.15.2
- pytest ≥ 600, 0 warnings, 0 deprecation
- sync_core.py --check=0, нет дублей
- Версия 2.0.0 везде

Исключения (после 2.0.0)
- 2.1.0 — 18 дополнительных вкладок
- 3D — версия 1.0.5

Связанные документы
RELEASE_PLAN_1_0_7.md, RELEASE_PLAN_1_0_8.md, SAVE_SYSTEM_PLAN.md, PLAN_WINDOWS_DESKTOP.md, debian-setup.md, CORE_PARITY_PLAN.md, TESTING_PLAN.md

Чтобы сохранить этот план в репозиторий, переключитесь на агента с правом записи — в Ask-режиме я запись на диск не выполняю.
