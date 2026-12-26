from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivy.properties import ListProperty
from kivymd.uix.boxlayout import MDBoxLayout


class ResultCard(MDBoxLayout):
    '''Показывает один результат расчёта с синей рамкой.'''
    surface_color = ListProperty([0.05, 0.29, 0.28, 1])
    border_color = ListProperty([0.39, 0.71, 0.96, 1])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(
            pos=self.draw_frame,
            size=self.draw_frame,
            surface_color=self.draw_frame,
            border_color=self.draw_frame,
        )
        self.draw_frame()

    def draw_frame(self, *_args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(rgba=self.surface_color)
            Rectangle(pos=self.pos, size=self.size)
            Color(rgba=self.border_color)
            Line(
                rectangle=(self.x, self.y, self.width, self.height),
                width=dp(1),
            )
