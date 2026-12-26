from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.screen import MDScreen

from widgets.option_button import OptionButton

LANGUAGE_ITEMS = (
    ('ru', 'lang_ru'),
    ('en', 'lang_en'),
)


class SettingsScreen(MDScreen):
    '''Переключает язык, тему и открывает страницу проекта.'''
    def build_language_buttons(self, app):
        container = self.ids.language_buttons
        if container.width < dp(300):
            Clock.schedule_once(
                lambda _dt: self.build_language_buttons(app), 0
            )
            return
        container.clear_widgets()
        button_width = (
            container.width - (len(LANGUAGE_ITEMS) - 1) * dp(8)
        ) / len(LANGUAGE_ITEMS)
        for code, label_key in LANGUAGE_ITEMS:
            selected = app.settings_language == code
            button = OptionButton(
                text=app.translate_text(label_key),
                app=app,
                filled=selected,
                size_hint_x=1,
                size_hint_y=None,
                width=button_width,
                height='44dp',
            )
            button.bind(
                on_release=lambda _instance, value=code: (
                    app.set_language(value)
                )
            )
            container.add_widget(button)
