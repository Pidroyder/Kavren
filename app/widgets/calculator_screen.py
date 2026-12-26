from kivy.clock import Clock
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.screen import MDScreen
from kivymd.uix.textfield import (
    MDTextField,
    MDTextFieldHelperText,
    MDTextFieldHintText,
)

from models.fitness import (
    CALCULATORS,
    CATEGORICAL_FIELDS,
    FIELD_ORDER,
    FIELD_SPECS,
)
from services.localization import format_number
from widgets.option_button import OptionButton
from widgets.result_card import ResultCard


class CalculatorScreen(MDScreen):
    '''Собирает параметры пользователя и показывает результаты.'''
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.field_widgets = {}

    def build_fields(self, app, previous_values=None):
        if self.ids.form_fields.width < dp(300):
            Clock.schedule_once(
                lambda _dt: self.build_fields(app, previous_values), 0
            )
            return
        container = self.ids.form_fields
        container.clear_widgets()
        self.field_widgets = {}
        previous_values = previous_values or {}
        for field_name in FIELD_ORDER:
            spec = FIELD_SPECS[field_name]
            label = app.translate_text(spec.label_key)
            if spec.kind == 'number':
                wrapper = self.create_number_field(app, label, spec)
                field = wrapper.text_field
                field.text = str(previous_values.get(field_name, ''))
                container.add_widget(wrapper)
                self.field_widgets[field_name] = field
            else:
                row, button = self.create_option_field(
                    app, label, field_name, previous_values.get(field_name)
                )
                container.add_widget(row)
                self.field_widgets[field_name] = button

    def create_number_field(self, app, label, spec):
        hint_key = spec.hint_key
        wrapper = MDBoxLayout(
            orientation='vertical',
            adaptive_height=True,
            spacing=dp(22) if hint_key else dp(4),
            padding=(0, 0, 0, dp(4) if hint_key else dp(20)),
        )
        field = MDTextField(
            mode='outlined',
            size_hint_y=None,
            height='60dp',
        )
        field.add_widget(MDTextFieldHintText(text=label))
        field.add_widget(
            MDTextFieldHelperText(
                text=f'{spec.minimum} - {spec.maximum}',
                mode='persistent',
                text_color_normal=app.palette['muted'],
                text_color_focus=app.palette['muted'],
            )
        )
        self.style_text_field(field, app)
        wrapper.add_widget(field)
        if hint_key:
            wrapper.add_widget(
                app.create_label(text=app.translate_text(hint_key), muted=True)
            )
        wrapper.text_field = field
        return wrapper

    def style_text_field(self, field, app):
        palette = app.palette
        field.theme_text_color = 'Custom'
        field.theme_line_color = 'Custom'
        field.text_color_normal = palette['text']
        field.text_color_focus = palette['text']
        field.line_color_normal = palette['border']
        field.line_color_focus = palette['border']
        field.hint_text_color = palette['muted']
        field.cursor_color = palette['text']
        field.fill_color_normal = palette['surface']
        field.fill_color_focus = palette['surface']

    def create_option_field(self, app, label, field_name, selected_value):
        wrapper = MDBoxLayout(
            orientation='vertical',
            adaptive_height=True,
            spacing=dp(4),
        )
        row = MDBoxLayout(
            orientation='horizontal',
            adaptive_height=True,
            spacing='8dp',
        )
        caption = app.create_label(text=label, height=dp(44))
        caption.size_hint_x = 0.42
        row.add_widget(caption)
        button = OptionButton(
            text=(
                app.translate_text('option_' + selected_value)
                if selected_value else app.translate_text('option_none')
            ),
            app=app,
            size_hint_x=0.58,
            size_hint_y=None,
            height='44dp',
        )
        button.selected_value = selected_value
        button.bind(
            on_release=lambda instance, name=field_name: (
                app.open_field_menu(name, instance)
            )
        )
        row.add_widget(button)
        wrapper.add_widget(row)
        hint_key = FIELD_SPECS[field_name].hint_key
        if hint_key:
            wrapper.add_widget(
                app.create_label(text=app.translate_text(hint_key), muted=True)
            )
        return wrapper, button

    def get_form_values(self):
        values = {}
        for field_name, widget in self.field_widgets.items():
            if isinstance(widget, MDTextField):
                values[field_name] = widget.text
            else:
                values[field_name] = getattr(widget, 'selected_value', None)
        return values

    def show_report(self, app, report):
        container = self.ids.results_box
        container.clear_widgets()
        if report is None:
            container.add_widget(app.create_label('results_empty'))
            return
        if not (report.results or report.errors or report.skipped
                or report.field_errors):
            container.add_widget(app.create_label('results_empty'))
            return
        for result in report.results:
            container.add_widget(self.create_result_card(app, result))
        if report.skipped:
            container.add_widget(app.create_label('skipped_title', bold=True))
            for name, missing in report.skipped.items():
                params = ', '.join(
                    app.translate_text('field_' + param)
                    if app.has_translation('field_' + param)
                    else param
                    for param in missing
                )
                title = app.translate_text('calc_' + name)
                container.add_widget(
                    app.create_label(
                        text=app.translate_text(
                            'missing_params',
                            params=f'{title}: {params}',
                        ),
                        muted=True,
                    )
                )
        if report.field_errors or report.errors:
            container.add_widget(app.create_label('errors_title', bold=True))
            for error in report.field_errors:
                container.add_widget(app.create_label(text=error, muted=True))
            for name, error in report.errors.items():
                title = app.translate_text('calc_' + name)
                container.add_widget(
                    app.create_label(
                        text=f'{title}: {error}',
                        muted=True,
                    )
                )

    def create_result_card(self, app, result):
        spec = CALCULATORS[result.calculator]
        card = ResultCard(
            orientation='vertical',
            adaptive_height=True,
            padding='12dp',
            spacing='6dp',
            surface_color=get_color_from_hex(app.palette['surface']),
            border_color=get_color_from_hex(app.palette['border']),
        )
        card.add_widget(
            app.create_label('calc_' + result.calculator, bold=True)
        )
        for field_name in spec.result_fields:
            value = result.values.get(field_name)
            if value is None:
                continue
            label = app.translate_text(
                'label_' + field_name
                if field_name in CATEGORICAL_FIELDS
                else 'metric_' + field_name
            )
            if field_name in CATEGORICAL_FIELDS:
                value_key = 'option_' + str(value)
                shown_value = (
                    app.translate_text(value_key)
                    if app.has_translation(value_key)
                    else str(value)
                )
            else:
                shown_value = format_number(value)
            card.add_widget(
                app.create_label(text=f'{label}: {shown_value}')
            )
        return card
