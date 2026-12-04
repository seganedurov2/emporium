"""Kivy application shell: screen manager, bottom navigation, week action."""
from __future__ import annotations

import os

from mobile.storage import is_android, prepare_storage

prepare_storage()  # must run before the campaign service resolves its paths

from kivy.app import App  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.metrics import dp  # noqa: E402
from kivy.uix.boxlayout import BoxLayout  # noqa: E402
from kivy.uix.floatlayout import FloatLayout  # noqa: E402
from kivy.uix.popup import Popup  # noqa: E402
from kivy.uix.screenmanager import NoTransition, ScreenManager  # noqa: E402

from mobile import service as svc  # noqa: E402
from mobile import theme  # noqa: E402
from mobile.screens import ALL_SCREENS  # noqa: E402
from mobile.widgets import ActionButton, NavBar, Toast, body  # noqa: E402

NAV_PARENT = {"report": "dashboard", "saves": "more", "new_game": None}


class EmporiumApp(App):
    """Mobile client for Android 15; also runs on desktop for development."""

    title = "Emporium"

    # -- lifecycle ------------------------------------------------------------
    def build(self):
        Window.clearcolor = theme.BG
        try:
            Window.softinput_mode = "below_target"
        except Exception:
            pass
        if not is_android() and os.environ.get("EMPORIUM_MOBILE_PREVIEW"):
            Window.size = (400, 840)

        self.service = svc.create_service()
        self.toast_widget = Toast()
        self.toast_widget.bind(size=lambda *_: self._place_toast())

        self.sm = ScreenManager(transition=NoTransition())
        self.nav = NavBar(self.go)
        for screen_class in ALL_SCREENS:
            self.sm.add_widget(screen_class(self))

        shell = BoxLayout(orientation="vertical")
        shell.add_widget(self.sm)
        shell.add_widget(self.nav)

        root = FloatLayout()
        root.add_widget(shell)
        root.add_widget(self.toast_widget)
        root.bind(size=lambda *_: self._place_toast())
        self.root_widget = root

        Window.bind(on_keyboard=self._on_keyboard)

        initial = "dashboard" if self.service.campaign is not None else "new_game"
        self.sm.current = initial
        self.nav.set_visible(initial != "new_game")
        self.nav.set_active(initial)
        Clock.schedule_once(lambda *_: self._place_toast(), 0)
        return root

    def on_start(self):
        self._place_toast()

    def on_pause(self):
        self.autosave()
        return True

    def on_stop(self):
        self.autosave()

    # -- navigation -----------------------------------------------------------
    def go(self, route: str):
        if route not in self.sm.screen_names:
            return
        already = self.sm.current == route
        self.sm.current = route
        screen = self.sm.get_screen(route)
        if already:
            screen.refresh()
        self.nav.set_visible(route != "new_game")
        self.nav.set_active(NAV_PARENT.get(route, route))

    def on_campaign_started(self):
        self.nav.set_visible(True)
        self.go("dashboard")
        self.toast("Кампания начата")

    # -- actions --------------------------------------------------------------
    def advance_week(self):
        if self.service.campaign is None:
            self.toast("Сначала создайте кампанию")
            return
        try:
            report = self.service.next_week()
        except Exception as exc:  # a broken save must not kill the UI
            self.toast(f"Неделя не завершена: {exc}")
            return
        self.autosave()
        self.toast(f"Неделя {report.week}: {theme.signed_money(report.net)}")
        self.go("report")

    def autosave(self):
        """Keep progress on the phone: reuse the current slot, else take a free one."""
        if self.service.campaign is None:
            return
        slot = self.service.slot
        if slot is None:
            try:
                slot = next(
                    (item["slot"] for item in self.service.slots() if item["empty"]),
                    None,
                )
            except Exception:
                return
        if slot is None:
            return
        try:
            self.service.save(slot)
        except Exception:
            pass

    def toast(self, text: str):
        self.toast_widget.show(text)
        self._place_toast()

    def _place_toast(self):
        toast = self.toast_widget
        toast.x = (self.root_widget.width - toast.width) / 2
        toast.y = self.nav.height + dp(14)

    # -- Android back button --------------------------------------------------
    def _on_keyboard(self, _window, key, *_args):
        if key != 27:  # Esc on desktop, Back on Android
            return False
        route = self.sm.current
        if route == "new_game":
            return False  # let Android close the app
        if route != "dashboard":
            self.go("dashboard")
            return True
        self._confirm_exit()
        return True

    def _confirm_exit(self):
        content = BoxLayout(orientation="vertical", spacing=dp(10), padding=[dp(6), dp(6), dp(6), dp(6)])
        content.add_widget(body("Закрыть игру? Прогресс сохранится, если у кампании есть слот.", theme.MUTED))
        buttons = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
        buttons.add_widget(
            ActionButton("Выйти", self._exit, kind="danger", height=dp(44), font_size=theme.SIZE_SMALL)
        )
        buttons.add_widget(
            ActionButton("Остаться", lambda: popup.dismiss(), height=dp(44), font_size=theme.SIZE_SMALL)
        )
        content.add_widget(buttons)
        popup = Popup(
            title="Выход",
            title_size=theme.SIZE_H2,
            title_color=theme.TEXT,
            content=content,
            size_hint=(0.9, None),
            height=dp(190),
            background_color=theme.PANEL,
            separator_color=theme.ACCENT,
        )
        popup.open()

    def _exit(self):
        self.autosave()
        self.stop()


def run():
    EmporiumApp().run()
