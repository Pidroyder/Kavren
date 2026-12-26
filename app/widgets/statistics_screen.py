from kivy.utils import get_color_from_hex
from kivymd.uix.screen import MDScreen

from models.fitness import METRIC_ORDER
from services.localization import format_datetime, format_number
from widgets.metric_chart import MetricChart


class StatisticsScreen(MDScreen):
    '''Показывает графики всех показателей по датам.'''
    def refresh(self):
        app = self.app
        container = self.ids.charts_box
        container.clear_widgets()
        available = set(app.repository.get_available_metrics())
        if app.selected_metric != 'all':
            metric_keys = [app.selected_metric]
        else:
            metric_keys = [
                key for key in METRIC_ORDER if key in available
            ]
        if not metric_keys:
            container.add_widget(app.create_label('stats_empty'))
            return
        for metric_key in metric_keys:
            history = app.repository.get_metric_history(metric_key)
            container.add_widget(self.create_chart(app, metric_key, history))
            container.add_widget(self.create_summary(app, history))

    def create_chart(self, app, metric_key, history):
        palette = app.palette
        return MetricChart(
            size_hint=(1, None),
            height='230dp',
            title=app.translate_text('metric_' + metric_key),
            empty_text=app.translate_text('stats_empty'),
            points=[(point.created_at, point.value) for point in history],
            line_color=get_color_from_hex(palette['border']),
            text_color=get_color_from_hex(palette['text']),
            background_color=get_color_from_hex(palette['surface']),
            border_color=get_color_from_hex(palette['border']),
            grid_color=app.grid_color(),
        )

    def create_summary(self, app, history):
        lines = []
        if history:
            values = [point.value for point in history]
            latest = history[-1]
            lines.append(
                app.translate_text(
                    'stats_last',
                    value=format_number(latest.value),
                )
            )
            lines.append(
                app.translate_text(
                    'stats_min', value=format_number(min(values))
                )
            )
            lines.append(
                app.translate_text(
                    'stats_max', value=format_number(max(values))
                )
            )
            average = sum(values) / len(values)
            lines.append(
                app.translate_text('stats_avg', value=format_number(average))
            )
            lines.append(app.translate_text('stats_count', count=len(values)))
            sources = ', '.join(
                app.translate_text('calc_' + name)
                for name in sorted(
                    {point.calculator for point in history}
                )
                if app.has_translation('calc_' + name)
            )
            lines.append(app.translate_text('stats_sources', sources=sources))
            lines.append(format_datetime(latest.created_at))
        label = app.create_label(text='\n'.join(lines), muted=True)
        return label
