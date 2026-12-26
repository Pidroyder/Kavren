from kivy.graphics import Color, Line, RoundedRectangle
from kivy.metrics import dp
from kivy.uix.behaviors import ButtonBehavior
from kivy.utils import get_color_from_hex
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel


class OptionButton(ButtonBehavior, MDBoxLayout):
    '''Кнопка выбора значения с фиксированным размером.'''
    def __init__(self, text, app, filled=False, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.filled = filled
        self.label = MDLabel(
            text=text,
            theme_text_color='Custom',
            font_style='Body',
            halign='center',
            valign='middle',
        )
        self.add_widget(self.label)
        self.label.bind(size=self.update_text_size)
        self.bind(pos=self.draw_frame, size=self.draw_frame)
        self.update_text_size()
        self.apply_theme()

    def update_text_size(self, *_args):
        self.label.text_size = (
            max(dp(1), self.width - dp(16)),
            self.height,
        )

    def draw_frame(self, *_args):
        background = (
            self.app.palette['border']
            if self.filled else self.app.palette['surface']
        )
        self.canvas.before.clear()
        with self.canvas.before:
            Color(rgba=get_color_from_hex(background))
            RoundedRectangle(
                radius=[dp(8)], pos=self.pos, size=self.size
            )
            Color(
                rgba=get_color_from_hex(self.app.palette['border'])
            )
            Line(
                rounded_rectangle=(
                    self.x, self.y, self.width, self.height, dp(8)
                ),
                width=dp(1),
            )

    def localize(self, text):
        self.label.text = text

    def apply_theme(self):
        self.label.text_color = (
            self.app.palette['on_accent']
            if self.filled else self.app.palette['text']
        )
        self.draw_frame()
