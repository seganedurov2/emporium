Обзор
База: 1.0.7 (стабилизация перед 2.0.0) Цель: 1.0.8 Runtime: Python 3.15.2 (основной), 3.14.10 (второй); Windows 11 + Linux Статус: Чёрновик

1.0.8 — промежуточный релиз стабилизации между 1.0.7 и 2.0.0 (нативный десктоп). Нет крупных новых фичей: доделка save-системы, завершение офлайна, полное gate-окно, подготовка к миграции на 2.0.0.

Текущее состояние (измерено 2026-12-02)
Компонент	Состояние
emporium_core/__init__.py	__version__ = "1.0.7"
version_info.txt	filevers/prodvers = (1,0,7,0), FileVersion/ProductVersion = 1.0.7
emporium_core/save/	в progress — save/state.py, save/migrations.py в работе
tests/	493 passed, 7 pydantic deprecation warnings
Offline	CDN-зависимости (Tailwind/Alpine/Fonts) ещё частично
GUI	Tkinter/ttk; масштаб проверен только на 100 %
Версия	1.0.7 везде (обновлено)

Цели 1.0.8
- Довести save-систему до приёмки: save_slot/load_slot/list_saves/migrate, атомарно, устойчиво к битым файлам.
- Закрыть 7 pydantic deprecation warnings; ≥ 540 тестов, 0 warnings.
- Офлайн-готовность: 0 внешних запросов, все ассеты локально.
- Кросс-платформенность: Windows + Linux; GUI 100/125/150 %; set_dpi_awareness + remembered geometry.
- sync_core.py --check = 0; нет *_fix*/*_patch* дублей.
- Версия 1.0.8 везде (__init__.py, version_info.txt, changelog).
- Gate зелёный: ruff + mypy strict + pytest.

Вехи
M1: Save-система (дозавершение 1.0.7)
Задача	Описание
M1.1	save/state.py + save/migrations.py — финиш, реэкспорт из emporium_core.save
M1.2	save_slot/load_slot/list_saves: атомарно (.tmp→os.replace), .bak1, save_manager.json
M1.3	Битый файл → (None, "Повреждённое сохранение"), без падения UI
M1.4	Цепочка миграций 0.1.0→1.0.8, идемпотентность, фикстуры tests/fixtures/save_v<X>.json
M1.5	Убрать прямые импорты save_state.py
Приёмка: import emporium_core.save.state работает; 10 слотов; битый файл не роняет приложение.

M2: Детерминизм недельного тика
Задача	Описание
M2.1	Golden-фикстура: seed + состояние → один WeeklyAdvance (через advance_campaign_week)
M2.2	Тест порядка тика (calendar → upkeep/wages → venue → market → hospital/rest → contracts/caravans → script/events → report → autosave)
M2.3	Устранить 7 pydantic deprecation warnings
M2.4	Цель ≥ 540 тестов, 0 warnings
Приёмка: golden-тест зелёный, 0 deprecation, ≥ 540 passed.

M3: Офлайн-готовность
Задача	Описание
M3.1	Инвентаризация CDN-ссылок (остаток после 1.0.7)
M3.2	Замена на локальные ассеты/шрифты
M3.3	emporium.spec: datas для assets/, portraits/, шрифты, иконки
M3.4	Smoke при отключённой сети
Приёмка: 0 внешних запросов, всё локально.

M4: Кросс-платформенность и масштабирование
Задача	Описание
M4.1	Запуск на Linux (debian-setup.md) и Windows
M4.2	GUI на 125/150 %: перенос/размеры карточек без обрезки
M4.3	set_dpi_awareness(), remembered geometry
M4.4	Поддержка 3.14.10 и 3.15.2 (tkinter fallback)
Приёмка: Windows + Linux; 100/125/150 %; оба runtime зелёные.

M5: Производительность и RC-чистота
Задача	Описание
M5.1	Ленивая сборка вкладок
M5.2	Профилирование старта/тика
M5.3	sync_core.py --check = 0; нет *_fix*/*_patch*
M5.4	Полный gate (ruff + mypy strict + pytest) зелёный
Приёмка: холодный старт в бюджете, --check=0, gate зелёный.

M6: Документация и релиз
Задача	Описание
M6.1	Версия 1.0.8 в __init__.py, version_info.txt
M6.2	docs/CHANGELOG.md — секция v1.0.8
M6.3	README.md (офлайн, Linux, команды)
M6.4	Release notes + smoke-лог
Приёмка: версия согласована, changelog/release notes готовы.

DoD
- save/ реализует save_slot/load_slot/list_saves/migrate, атомарно, устойчиво
- Golden-фикстура тика зелёная
- 0 deprecation, pytest ≥ 540
- 0 внешних сетевых запросов
- Windows + Linux; GUI 100/125/150 %
- 3.14.10 и 3.15.2, gate зелёный
- sync_core.py --check=0, нет дублей
- Версия 1.0.8 везде

Исключения (дальше)
Нативный ре-фреймворк, 37 вкладок, Emporium.exe → 2.0.0
18 вкладок → 2.1.0; 3D → 1.0.5

Связанные документы
SAVE_SYSTEM_PLAN.md, RELEASE_PLAN_1_0_7.md, PLAN_WINDOWS_DESKTOP.md, debian-setup.md, CORE_PARITY_PLAN.md, TESTING_PLAN.md

Чтобы сохранить это в docs/RELEASE_PLAN_1_0_8_PYTHON.md, переключитесь на агента с правом записи — в Ask-режиме я запись на диск не выполняю.
