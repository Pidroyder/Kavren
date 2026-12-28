import os
import sys
import traceback

from kivy.clock import Clock
from kivy.factory import Factory
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (
    DictProperty,
    NumericProperty,
    StringProperty,
)
from kivy.uix.widget import Widget
from kivy.utils import get_color_from_hex, platform
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.navigationbar import (
    MDNavigationBar,
    MDNavigationItem,
    MDNavigationItemIcon,
    MDNavigationItemLabel,
)
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.selectioncontrol import MDSwitch

from models.fitness import AppSettings, FIELD_SPECS, METRIC_ORDER
from repositories.fitness_repository import FitnessRepository
from services.browser import open_github
from services.fitness_calculator import FitnessCalculator
from services.localization import (
    TRANSLATIONS,
    resolve_language,
    translate,
)
from widgets.calculator_screen import CalculatorScreen
from widgets.settings_screen import SettingsScreen
from widgets.statistics_screen import StatisticsScreen

PALETTES = {
    'Dark': {
        'background': '#0B3D3B',
        'surface': '#0E4A47',
        'text': '#64B5F6',
        'border': '#64B5F6',
        'muted': '#90CAF9',
        'on_accent': '#0B3D3B',
    },
    'Light': {
        'background': '#D7F0EE',
        'surface': '#E8F7F5',
        'text': '#1565C0',
        'border': '#1565C0',
        'muted': '#0D47A1',
        'on_accent': '#FFFFFF',
    },
}
NAV_ITEMS = (
    ('calculator', 'calculator', 'nav_calculator'),
    ('statistics', 'chart-line', 'nav_statistics'),
    ('settings', 'cog', 'nav_settings'),
)


class KavrenApp(MDApp):
    '''Мобильное приложение для расчётов и статистики.'''
    language = StringProperty('en')
    settings_language = StringProperty('system')
    theme_name = StringProperty('Dark')
    palette = DictProperty(PALETTES['Dark'])
    top_inset = NumericProperty(0)
    bottom_inset = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.repository = FitnessRepository()
        self.calculator = FitnessCalculator()
        stored_settings = self.repository.get_settings()
        self.settings_language = stored_settings.language
        self.theme_name = stored_settings.theme
        self.language = resolve_language(self.settings_language)
        self.palette = PALETTES.get(self.theme_name, PALETTES['Dark'])
        self.selected_metric = 'all'
        self.last_report = None
        self.open_menu = None
        self.syncing_theme = False

    def build(self):
        if 'MessageBanner' not in Factory.classes:
            Builder.load_file(
                os.path.join(os.path.dirname(__file__), 'kavren.kv')
            )
        self.title = self.translate_text('app_title')
        self.theme_cls.theme_style = self.theme_name
        self.theme_cls.primary_palette = 'Blue'
        self.theme_cls.theme_style_switch_animation = False
        self.screen_manager = MDScreenManager()
        self.calculator_screen = CalculatorScreen(name='calculator')
        self.calculator_screen.app = self
        self.statistics_screen = StatisticsScreen(name='statistics')
        self.statistics_screen.app = self
        self.settings_screen = SettingsScreen(name='settings')
        self.settings_screen.app = self
        for screen in (
            self.calculator_screen,
            self.statistics_screen,
            self.settings_screen,
        ):
            self.screen_manager.add_widget(screen)
        root = MDBoxLayout(
            orientation='vertical', md_bg_color=self.palette['background']
        )
        self.root_layout = root
        top_spacer = Widget(size_hint_y=None, height=self.top_inset)
        self.bind(
            top_inset=lambda _instance, value: setattr(
                top_spacer, 'height', value
            )
        )
        self.bottom_spacer = MDBoxLayout(
            size_hint_y=None,
            height=self.bottom_inset,
            md_bg_color=self.palette['surface'],
        )
        self.bind(
            bottom_inset=lambda _instance, value: setattr(
                self.bottom_spacer, 'height', value
            )
        )
        root.add_widget(top_spacer)
        root.add_widget(self.screen_manager)
        self.message_banner = Builder.load_string('MessageBanner:\n')
        root.add_widget(self.message_banner)
        self.navigation_bar = self.build_navigation_bar()
        root.add_widget(self.navigation_bar)
        root.add_widget(self.bottom_spacer)
        self.calculator_screen.build_fields(self)
        self.calculator_screen.show_report(self, self.last_report)
        self.settings_screen.build_language_buttons(self)
        self.ids_refresh(root)
        self.statistics_screen.refresh()
        return root

    def ids_refresh(self, root=None):
        self.localize_widgets(root)
        self.theme_cls.theme_style = self.theme_name
        self.navigation_bar.md_bg_color = self.palette['surface']
        self.bottom_spacer.md_bg_color = self.palette['surface']
        self.root_layout.md_bg_color = self.palette['background']
        self.syncing_theme = True
        self.settings_screen.ids.theme_switch.active = (
            self.theme_name == 'Light'
        )
        self.syncing_theme = False

    def translate_text(self, key, **values):
        return translate(key, self.language, **values)

    def has_translation(self, key):
        return key in TRANSLATIONS

    def create_label(
        self, localization_key=None, text='', bold=False, muted=False,
        height=None
    ):
        label_color = (
            self.palette['muted'] if muted else self.palette['text']
        )
        label = MDLabel(
            text=(
                self.translate_text(localization_key)
                if localization_key else text
            ),
            font_style='Headline' if bold else 'Body',
            bold=bold,
            theme_text_color='Custom',
            text_color=label_color,
            halign='left',
            size_hint_y=None,
        )
        if localization_key:
            label.localization_key = localization_key
        label.bind(
            width=lambda instance, width: setattr(
                instance, 'text_size', (width, None)
            )
        )
        if height:
            label.height = height
        else:
            label.bind(texture_size=self.update_label_height)
            label.height = label.texture_size[1] + dp(4)
        return label

    def update_label_height(self, instance, texture_size):
        instance.height = texture_size[1] + dp(4)

    def localize_widgets(self, root=None):
        container = root or self.root or self.screen_manager.parent
        for widget in container.walk():
            key = getattr(widget, 'localization_key', None)
            if key:
                widget.text = self.translate_text(key)
        self.calculator_screen.ids.title_label.text = self.translate_text(
            'calc_screen_title'
        )
        self.calculator_screen.ids.hint_label.text = (
            self.translate_text('form_hint')
        )
        self.calculator_screen.ids.results_title_label.text = (
            self.translate_text('results_title')
        )
        self.calculator_screen.ids.calculate_button_text.text = (
            self.translate_text('calc_button')
        )
        self.statistics_screen.ids.title_label.text = (
            self.translate_text('stats_screen_title')
        )
        self.statistics_screen.ids.clear_button_text.text = (
            self.translate_text('stats_clear_history')
        )
        self.settings_screen.ids.title_label.text = (
            self.translate_text('settings_screen_title')
        )
        self.settings_screen.ids.language_title.text = (
            self.translate_text('settings_language')
        )
        self.settings_screen.ids.theme_title.text = (
            self.translate_text('settings_theme')
        )
        self.settings_screen.ids.github_button_text.text = (
            self.translate_text('settings_github')
        )
        for screen_name, _icon, label_key in NAV_ITEMS:
            item = self.navigation_buttons[screen_name]
            item.ids.label_container.children[0].text = (
                self.translate_text(label_key)
            )
        self.update_metric_button_text()

    def build_navigation_bar(self):
        navigation_bar = MDNavigationBar(
            md_bg_color=self.palette['surface']
        )
        navigation_bar.bind(on_switch_tabs=self.on_tab_switch)
        self.navigation_buttons = {}
        for screen_name, icon_name, label_key in NAV_ITEMS:
            item = MDNavigationItem()
            item.add_widget(MDNavigationItemIcon(icon=icon_name))
            item.add_widget(
                MDNavigationItemLabel(text=self.translate_text(label_key))
            )
            self.navigation_buttons[screen_name] = item
            navigation_bar.add_widget(item)
        navigation_bar.set_active_item(self.navigation_buttons['calculator'])
        return navigation_bar

    def on_tab_switch(self, _bar, item, _icon, _text):
        screen_name = next(
            (
                name
                for name, tab in self.navigation_buttons.items()
                if tab is item
            ),
            None,
        )
        if screen_name:
            self.screen_manager.current = screen_name
            if screen_name == 'statistics':
                self.statistics_screen.refresh()

    def chart_color(self, key):
        return get_color_from_hex(self.palette[key])

    def grid_color(self):
        rgba = get_color_from_hex(self.palette['border'])
        return [rgba[0], rgba[1], rgba[2], 0.35]

    def update_metric_button_text(self):
        button_text = self.statistics_screen.ids.metric_button_text
        if self.selected_metric == 'all':
            button_text.text = self.translate_text('stats_all_metrics')
        else:
            button_text.text = self.translate_text(
                'metric_' + self.selected_metric
            )

    def open_field_menu(self, field_name, caller):
        spec = FIELD_SPECS[field_name]
        items = [
            {
                'text': self.translate_text('option_' + option),
                'on_release': lambda value=option, field=field_name: (
                    self.select_field_option(field, value)
                ),
            }
            for option in spec.options
        ]
        self.dismiss_menu()
        self.open_menu = MDDropdownMenu(
            caller=caller, items=items, width=dp(220)
        )
        self.open_menu.open()

    def select_field_option(self, field_name, value):
        self.dismiss_menu()
        button = self.calculator_screen.field_widgets.get(field_name)
        if button is None:
            return
        button.selected_value = value
        button.localize(self.translate_text('option_' + value))

    def open_metric_menu(self, caller):
        items = [
            {
                'text': self.translate_text('stats_all_metrics'),
                'on_release': lambda: self.select_metric('all'),
            }
        ]
        available = set(self.repository.get_available_metrics())
        for metric_key in METRIC_ORDER:
            if metric_key not in available:
                continue
            items.append(
                {
                    'text': self.translate_text('metric_' + metric_key),
                    'on_release': lambda key=metric_key: (
                        self.select_metric(key)
                    ),
                }
            )
        self.dismiss_menu()
        self.open_menu = MDDropdownMenu(
            caller=caller, items=items, width=dp(260)
        )
        self.open_menu.open()

    def select_metric(self, metric_key):
        self.dismiss_menu()
        self.selected_metric = metric_key
        self.update_metric_button_text()
        self.statistics_screen.refresh()

    def dismiss_menu(self):
        if self.open_menu is not None:
            self.open_menu.dismiss()
            self.open_menu = None

    def run_calculations(self):
        values = self.calculator_screen.get_form_values()
        report = self.calculator.calculate_all(values, self.language)
        self.last_report = report
        if report.results:
            self.repository.save_results(report.results)
            self.statistics_screen.refresh()
        self.calculator_screen.show_report(self, report)
        if report.field_errors:
            self.show_message(text=report.field_errors[0])
        elif report.errors:
            self.show_message(text=next(iter(report.errors.values())))
        elif report.results:
            self.show_message('results_saved')
        else:
            self.show_message('no_calculations')

    def clear_statistics(self):
        self.repository.clear_history()
        self.selected_metric = 'all'
        self.update_metric_button_text()
        self.statistics_screen.refresh()
        self.show_message('stats_history_cleared')

    def set_language(self, language):
        self.dismiss_menu()
        previous_values = self.calculator_screen.get_form_values()
        self.settings_language = language
        self.language = resolve_language(language)
        self.repository.save_settings(
            AppSettings(language=language, theme=self.theme_name)
        )
        self.localize_widgets()
        self.calculator_screen.build_fields(self, previous_values)
        self.calculator_screen.show_report(self, self.last_report)
        self.settings_screen.build_language_buttons(self)
        self.statistics_screen.refresh()

    def set_theme(self, theme_name):
        if self.syncing_theme:
            return
        previous_values = self.calculator_screen.get_form_values()
        self.theme_name = theme_name
        self.palette = PALETTES.get(theme_name, PALETTES['Dark'])
        self.theme_cls.theme_style = theme_name
        self.navigation_bar.md_bg_color = self.palette['surface']
        self.bottom_spacer.md_bg_color = self.palette['surface']
        self.root_layout.md_bg_color = self.palette['background']
        self.syncing_theme = True
        self.settings_screen.ids.theme_switch.active = (
            theme_name == 'Light'
        )
        self.syncing_theme = False
        self.repository.save_settings(
            AppSettings(language=self.settings_language, theme=theme_name)
        )
        self.calculator_screen.build_fields(self, previous_values)
        self.calculator_screen.show_report(self, self.last_report)
        self.settings_screen.build_language_buttons(self)
        self.statistics_screen.refresh()

    def setup_window_insets(self):
        if platform != 'android':
            return
        from android.runnable import run_on_ui_thread
        from jnius import PythonJavaClass, autoclass, java_method

        app = self

        class InsetsListener(PythonJavaClass):
            '''Слушатель отступов системных панелей Android.'''
            __javainterfaces__ = [
                'android/view/View$OnApplyWindowInsetsListener'
            ]
            __javacontext__ = 'app'

            @java_method(
                '(Landroid/view/View;Landroid/view/WindowInsets;)'
                'Landroid/view/WindowInsets;'
            )
            def onApplyWindowInsets(self, view, insets):
                try:
                    inset_type = autoclass(
                        'android.view.WindowInsets$Type'
                    ).systemBars()
                    bars = insets.getInsets(inset_type)
                    top_px, bottom_px = bars.top, bars.bottom
                except Exception:
                    try:
                        top_px = insets.getSystemWindowInsetTop()
                        bottom_px = insets.getSystemWindowInsetBottom()
                    except Exception:
                        top_px = bottom_px = 0
                Clock.schedule_once(
                    lambda _interval: app.set_window_insets(
                        top_px, bottom_px
                    ),
                    0,
                )
                return insets

        def attach_insets_listener():
            try:
                activity = autoclass(
                    'org.kivy.android.PythonActivity'
                ).mActivity
                decor_view = activity.getWindow().getDecorView()
                decor_view.setOnApplyWindowInsetsListener(
                    self._insets_listener
                )
                decor_view.requestApplyInsets()
            except Exception:
                pass

        self._insets_listener = InsetsListener()
        self._attach_insets_runnable = run_on_ui_thread(
            attach_insets_listener
        )
        self._attach_insets_runnable()

    def set_window_insets(self, top_px, bottom_px):
        self.top_inset = top_px
        self.bottom_inset = bottom_px

    def on_start(self):
        Clock.schedule_once(
            lambda _interval: self.setup_window_insets(), 0.5
        )

    def on_resume(self):
        Clock.schedule_once(
            lambda _interval: self.setup_window_insets(), 0.5
        )
        return True

    def show_message(self, localization_key=None, text=''):
        message = (
            self.translate_text(localization_key)
            if localization_key else text
        )
        label = self.message_banner.ids.message_label
        label.text = message
        Clock.schedule_once(lambda _interval: self.clear_message(), 3)

    def clear_message(self):
        self.message_banner.ids.message_label.text = ''

    def open_github(self):
        open_github()


def log_startup_error(exception_type, exception_value, traceback_object):
    directory = os.path.expanduser('~')
    try:
        from jnius import autoclass
        activity = autoclass('org.kivy.android.PythonActivity').mActivity
        external_dir = activity.getExternalFilesDir(None)
        if external_dir is not None:
            directory = external_dir.getAbsolutePath()
    except Exception:
        pass
    try:
        with open(
            os.path.join(directory, 'kavren_error.log'),
            'w',
            encoding='utf-8',
        ) as log_file:
            log_file.write(''.join(traceback.format_exception(
                exception_type, exception_value, traceback_object
            )))
    except OSError:
        pass


if __name__ == '__main__':
    try:
        KavrenApp().run()
    except Exception:
        log_startup_error(*sys.exc_info())
        raise
