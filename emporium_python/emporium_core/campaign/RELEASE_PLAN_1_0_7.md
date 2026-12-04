Обзор
База: 1.0.6 (полная миграция веб-клиента) Цель: 1.0.7 Runtime: Python 3.15.2 (основной), 3.14.10 (второй); Windows 11 + Linux Статус: Чёрновик

1.0.7 — релиз стабилизации перед 2.0.0 (нативный десктоп). Не новые фичи, а закрытие долгов: save-система, детерминизм тика, офлайн, кросс-платформенность/масштабирование, RC-чистота.

Текущее состояние (измерено 2026-12-01)
Компонент	Состояние
emporium_core/save/	пусто — save_slot/load_slot/migrate нет
emporium_core/campaign/week.py	есть advance_campaign_week() (порядок тика как в TS)
emporium_core/{campaign,support,calendar,security,arena}/	заполнены
tests/	493 passed, 7 pydantic deprecation warnings
Offline	CDN-зависимости (Tailwind/Alpine/Fonts)
GUI	Tkinter/ttk; масштаб проверен только на 100 %
Версия	1.0.2 в __init__.py / version_info.txt
Цели 1.0.7
Надёжная save-система (save/ по SAVE_SYSTEM_PLAN.md).
Детерминизм тика закреплён golden-фикстурами; 0 deprecation.
Офлайн-готовность (0 внешних запросов).
Кросс-платформенность (Linux) + масштаб 125/150 %.
RC-чистота: ленивые вкладки, gate зелёный, версия 1.0.7.
Вехи
M1: Save-система (emporium_core/save/)
Задача	Описание
M1.1	save/state.py + save/migrations.py (перенос migrateCampaignState), реэкспорт
M1.2	save_slot/load_slot/list_saves: атомарно (.tmp→os.replace), .bak1, save_manager.json
M1.3	Битый файл → (None, "Повреждённое сохранение"), без падения UI
M1.4	Цепочка миграций 0.1.0→1.0.7, идемпотентность, фикстуры tests/fixtures/save_v<X>.json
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
M3.1	Инвентаризация CDN-ссылок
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
M6.1	Версия 1.0.7 в __init__.py, version_info.txt, package.json
M6.2	docs/CHANGELOG.md — секция v1.0.7
M6.3	README.md (офлайн, Linux, команды)
M6.4	Release notes + smoke-лог
Приёмка: версия согласована, changelog/release notes готовы.

DoD
 save/ реализует save_slot/load_slot/list_saves/migrate, атомарно, устойчиво
 Golden-фикстура тика зелёная
 0 deprecation, pytest ≥ 540
 0 внешних сетевых запросов
 Windows + Linux; GUI 100/125/150 %
 3.14.10 и 3.15.2, gate зелёный
 sync_core.py --check=0, нет дублей
 Версия 1.0.7 везде
Исключения (дальше)
Нативный ре-фреймворк, 37 вкладок, Emporium.exe → 2.0.0
18 вкладок → 2.1.0; 3D → 1.0.5
Связанные документы
SAVE_SYSTEM_PLAN.md, RELEASE_PLAN_1_0_6_PYTHON.md, PLAN_WINDOWS_DESKTOP.md, debian-setup.md, CORE_PARITY_PLAN.md, TESTING_PLAN.md

Чтобы сохранить это в docs/RELEASE_PLAN_1_0_7_PYTHON.md, переключитесь на агента с правом записи — в Ask-режиме я запись на диск не выполняю.