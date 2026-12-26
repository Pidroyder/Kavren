from datetime import datetime

from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.properties import ListProperty, StringProperty
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from services.localization import format_datetime, format_number


class MetricChart(Widget):
    '''Рисует историю одного показателя по датам.'''
    points = ListProperty([])
    title = StringProperty('')
    empty_text = StringProperty('')
    line_color = ListProperty([0.39, 0.71, 0.96, 1])
    text_color = ListProperty([0.39, 0.71, 0.96, 1])
    background_color = ListProperty([0.04, 0.24, 0.23, 1])
    border_color = ListProperty([0.39, 0.71, 0.96, 1])
    grid_color = ListProperty([0.18, 0.48, 0.50, 0.5])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.title_label = self.create_label(sp(13), 'left')
        self.empty_label = self.create_label(sp(12), 'center')
        self.value_labels = [
            self.create_label(sp(10), 'left') for _ in range(3)
        ]
        self.date_labels = [
            self.create_label(sp(10), 'center') for _ in range(3)
        ]
        for label in [self.title_label, self.empty_label]:
            self.add_widget(label)
        for label in self.value_labels + self.date_labels:
            self.add_widget(label)
        self.bind(
            points=self.redraw,
            size=self.redraw,
            pos=self.redraw,
            title=self.redraw,
            empty_text=self.redraw,
            line_color=self.redraw,
            text_color=self.redraw,
            background_color=self.redraw,
            border_color=self.redraw,
            grid_color=self.redraw,
        )
        self.redraw()

    def create_label(self, font_size, horizontal_alignment):
        label = Label(
            font_size=font_size,
            halign=horizontal_alignment,
            valign='middle',
            color=self.text_color,
            size_hint=(None, None),
        )
        label.bind(width=lambda instance, width: setattr(
            instance, 'text_size', (width, instance.height)
        ))
        return label

    def parse_dates(self, points):
        dates = []
        for timestamp, _value in points:
            try:
                dates.append(datetime.fromisoformat(timestamp).timestamp())
            except ValueError:
                dates.append(None)
        if all(date is None for date in dates):
            return [float(index) for index in range(len(points))]
        fallback = [float(index) for index in range(len(points))]
        return [
            date if date is not None else fallback[index]
            for index, date in enumerate(dates)
        ]

    def axis_date(self, timestamp, same_day):
        formatted = format_datetime(timestamp)
        parts = formatted.split(' ')
        return parts[1] if same_day and len(parts) > 1 else parts[0]

    def redraw(self, *_args):
        self.canvas.clear()
        with self.canvas:
            Color(rgba=self.background_color)
            Rectangle(pos=self.pos, size=self.size)
            Color(rgba=self.border_color)
            Line(rectangle=(self.x, self.y, self.width, self.height),
                 width=dp(1.2))
        self.title_label.text = self.title
        self.title_label.color = self.text_color
        self.title_label.pos = (self.x + dp(10), self.y + self.height - dp(30))
        self.title_label.size = (max(self.width - dp(20), dp(1)), dp(26))
        for label in self.value_labels + self.date_labels:
            label.color = self.text_color
            label.text = ''
        if not self.points:
            self.empty_label.text = self.empty_text
            self.empty_label.color = self.text_color
            self.empty_label.pos = (self.x, self.y + self.height / 2 - dp(14))
            self.empty_label.size = (self.width, dp(28))
            return
        self.empty_label.text = ''
        values = [float(value) for _timestamp, value in self.points]
        minimum = min(values)
        maximum = max(values)
        if abs(maximum - minimum) < 1e-9:
            padding = abs(maximum) * 0.1 if maximum else 1
            minimum -= padding
            maximum += padding
        dates = self.parse_dates(self.points)
        date_min = min(dates)
        date_max = max(dates)
        left = self.x + dp(52)
        right = self.x + self.width - dp(14)
        bottom = self.y + dp(30)
        top = self.y + self.height - dp(36)
        plot_width = max(right - left, dp(1))
        plot_height = max(top - bottom, dp(1))
        with self.canvas:
            Color(rgba=self.grid_color)
            for part in (0, 0.5, 1):
                line_y = bottom + plot_height * part
                Line(points=[left, line_y, right, line_y], width=dp(1))
            coordinates = []
            for date, value in zip(dates, values):
                x_ratio = (
                    (date - date_min) / (date_max - date_min)
                    if date_max > date_min else 0.5
                )
                y_ratio = (value - minimum) / (maximum - minimum)
                coordinates.append((
                    left + plot_width * x_ratio,
                    bottom + plot_height * y_ratio,
                ))
            Color(rgba=self.line_color)
            if len(coordinates) > 1:
                flat_points = []
                for coord_x, coord_y in coordinates:
                    flat_points.extend((coord_x, coord_y))
                Line(points=flat_points, width=dp(2))
            dot_size = dp(7)
            for coord_x, coord_y in coordinates:
                Ellipse(
                    pos=(coord_x - dot_size / 2, coord_y - dot_size / 2),
                    size=(dot_size, dot_size),
                )
        for part, label in zip((1, 0.5, 0), self.value_labels):
            level = minimum + (maximum - minimum) * part
            label.text = format_number(level)
            label.pos = (self.x + dp(4), bottom + plot_height * part - dp(8))
            label.size = (dp(44), dp(16))
        same_day = all(
            format_datetime(timestamp).split(' ')[0]
            == format_datetime(self.points[0][0]).split(' ')[0]
            for timestamp, _value in self.points
        )
        positions = [0, len(self.points) // 2, len(self.points) - 1]
        for index, label in enumerate(self.date_labels):
            point_index = positions[index]
            label.text = self.axis_date(
                self.points[point_index][0], same_day
            )
            label_x = left + plot_width * [
                0, 0.5, 1
            ][index] - dp(34)
            label_x = max(self.x + dp(2), min(label_x, right - dp(66)))
            label.pos = (label_x, self.y + dp(8))
            label.size = (dp(68), dp(18))
