"""widgets.py - the building blocks of the CleanRota look."""
import math

from kivy.animation import Animation
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, RoundedRectangle
from kivy.lang import Builder
from kivy.metrics import dp, sp
from kivy.properties import BooleanProperty, ListProperty, NumericProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

from theme import T, alpha

Builder.load_string("""
<Pill>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    color: self.fg if not self.disabled else self.fg_off
    font_size: sp(15)
    bold: True
    size_hint_y: None
    height: dp(48)
    canvas.before:
        Color:
            rgba: self.bg if not self.disabled else self.bg_off
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [self.height / 2 if self.rounded else dp(14)]
        Color:
            rgba: (0, 0, 0, 0.10) if self.state == 'down' else (0, 0, 0, 0)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [self.height / 2 if self.rounded else dp(14)]

<Surface>:
    orientation: 'vertical'
    size_hint_y: None
    height: self.minimum_height
    padding: dp(16)
    spacing: dp(10)
    canvas.before:
        Color:
            rgba: self.shadow
        RoundedRectangle:
            pos: self.x, self.y - dp(2)
            size: self.width, self.height
            radius: [dp(20)]
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(20)]
        Color:
            rgba: self.border
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(20))
            width: 1

<Chip>:
    size_hint: None, None
    height: dp(26)
    width: self.texture_size[0] + dp(22)
    color: self.fg
    font_size: sp(12)
    bold: True
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(13)]

<Avatar>:
    size_hint: None, None
    size: dp(44), dp(44)
    bold: True
    font_size: sp(15)
    canvas.before:
        Color:
            rgba: self.bg
        Ellipse:
            pos: self.pos
            size: self.size

<Progress>:
    size_hint_y: None
    height: dp(8)
    canvas:
        Color:
            rgba: self.track
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [self.height / 2]
        Color:
            rgba: self.fill
        RoundedRectangle:
            pos: self.pos
            size: (max(self.width * self.value, self.height), self.height) if self.value > 0 else (0, 0)
            radius: [self.height / 2]

<Fab>:
    background_normal: ''
    background_down: ''
    background_color: 0, 0, 0, 0
    size_hint: None, None
    size: dp(58), dp(58)
    canvas.before:
        Color:
            rgba: self.shadow
        Ellipse:
            pos: self.x - dp(1), self.y - dp(3)
            size: self.width + dp(2), self.height + dp(2)
        Color:
            rgba: self.bg
        Ellipse:
            pos: self.pos
            size: self.size
        Color:
            rgba: self.fg
        Line:
            points: [self.center_x - dp(9), self.center_y, self.center_x + dp(9), self.center_y]
            width: dp(2)
            cap: 'round'
        Line:
            points: [self.center_x, self.center_y - dp(9), self.center_x, self.center_y + dp(9)]
            width: dp(2)
            cap: 'round'

<Bar>:
    canvas.before:
        Color:
            rgba: self.bg
        Rectangle:
            pos: self.pos
            size: self.size
        Color:
            rgba: self.border
        Rectangle:
            pos: self.x, self.top - dp(1)
            size: self.width, dp(1)

<Field>:
    size_hint_y: None
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]

<Sheet>:
    orientation: 'vertical'
    padding: dp(20), dp(28), dp(20), dp(20)
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(28), dp(28), 0, 0]
        Color:
            rgba: self.handle
        RoundedRectangle:
            pos: self.center_x - dp(20), self.top - dp(14)
            size: dp(40), dp(4)
            radius: [dp(2)]

<Toast>:
    orientation: 'vertical'
    size_hint: None, None
    padding: dp(18), dp(12)
    canvas.before:
        Color:
            rgba: self.bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(22)]


<NavItem>:
    orientation: 'vertical'
    padding: dp(4), dp(8), dp(4), dp(6)
    spacing: dp(2)
    canvas.before:
        Color:
            rgba: self.cap if self.active else (0, 0, 0, 0)
        RoundedRectangle:
            pos: self.center_x - dp(32), self.top - dp(38)
            size: dp(64), dp(30)
            radius: [dp(15)]
""")


# ------------------------------------------------------------------ widgets
class Pill(Button):
    bg = ListProperty([0.9, 0.9, 0.9, 1])
    fg = ListProperty([0, 0, 0, 1])
    bg_off = ListProperty([0.94, 0.94, 0.94, 1])
    fg_off = ListProperty([0.6, 0.6, 0.6, 1])
    rounded = BooleanProperty(False)


class Surface(BoxLayout):
    bg = ListProperty([1, 1, 1, 1])
    border = ListProperty([0.9, 0.9, 0.9, 1])
    shadow = ListProperty([0, 0, 0, 0.05])


class Chip(Label):
    bg = ListProperty([0.9, 0.9, 0.9, 1])
    fg = ListProperty([0, 0, 0, 1])


class Avatar(Label):
    bg = ListProperty([0.9, 0.9, 0.9, 1])


class Progress(Widget):
    value = NumericProperty(0)
    track = ListProperty([0, 0, 0, 0.1])
    fill = ListProperty([0, 0, 0, 1])


class Fab(Button):
    bg = ListProperty([0, 0, 0, 1])
    fg = ListProperty([1, 1, 1, 1])
    shadow = ListProperty([0, 0, 0, 0.2])


class Bar(BoxLayout):
    bg = ListProperty([1, 1, 1, 1])
    border = ListProperty([0, 0, 0, 0])


class Sheet(BoxLayout):
    bg = ListProperty([1, 1, 1, 1])
    handle = ListProperty([0.8, 0.8, 0.8, 1])


class Icon(Widget):
    """Tiny vector icons drawn with canvas lines (no icon font needed)."""
    kind = StringProperty("people")
    tint = ListProperty([0, 0, 0, 1])

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(pos=self._draw, size=self._draw, kind=self._draw, tint=self._draw)
        self._draw()

    def _draw(self, *_):
        s = min(self.width, self.height)
        if s <= 0:
            return
        cx, cy, lw = self.center_x, self.center_y, dp(1.7)
        self.canvas.clear()
        with self.canvas:
            Color(*self.tint)
            if self.kind == "people":
                Ellipse(pos=(cx - .17 * s, cy + .02 * s), size=(.34 * s, .34 * s))
                RoundedRectangle(pos=(cx - .32 * s, cy - .38 * s), size=(.64 * s, .34 * s),
                                 radius=[.3 * s, .3 * s, dp(2), dp(2)])
            elif self.kind == "week":
                Line(rounded_rectangle=(cx - .4 * s, cy - .38 * s, .8 * s, .76 * s, .12 * s), width=lw)
                Line(points=[cx - .4 * s, cy + .1 * s, cx + .4 * s, cy + .1 * s], width=lw)
                Line(points=[cx - .17 * s, cy + .3 * s, cx - .17 * s, cy + .46 * s], width=lw, cap="round")
                Line(points=[cx + .17 * s, cy + .3 * s, cx + .17 * s, cy + .46 * s], width=lw, cap="round")
                Line(points=[cx - .18 * s, cy - .15 * s, cx - .06 * s, cy - .27 * s, cx + .18 * s, cy - .03 * s],
                     width=lw, cap="round", joint="round")
            elif self.kind == "campus":
                Line(rounded_rectangle=(cx - .3 * s, cy - .4 * s, .6 * s, .8 * s, .06 * s), width=lw)
                for wx, wy in ((-.18, .12), (.04, .12), (-.18, -.1), (.04, -.1)):
                    RoundedRectangle(pos=(cx + wx * s, cy + wy * s), size=(.14 * s, .14 * s), radius=[dp(1)])
                RoundedRectangle(pos=(cx - .07 * s, cy - .4 * s), size=(.14 * s, .2 * s), radius=[dp(1)])


class NavItem(ButtonBehavior, BoxLayout):
    active = BooleanProperty(False)
    cap = ListProperty([0, 0, 0, 0])

    def __init__(self, kind, text, **kw):
        super().__init__(**kw)
        self.cap = list(T.accent_soft)
        holder = AnchorLayout(size_hint_y=None, height=dp(30))
        self.icon = Icon(kind=kind, size_hint=(None, None), size=(dp(24), dp(24)))
        holder.add_widget(self.icon)
        self.caption = label(text, 12, T.mute, halign="center")
        self.add_widget(holder)
        self.add_widget(self.caption)
        self.set_active(False)

    def set_active(self, on):
        self.active = on
        self.icon.tint = list(T.accent_text if on else T.mute)
        self.caption.color = T.ink if on else T.mute
        self.caption.bold = on


class Field(BoxLayout):
    """Rounded text field. Use .text to read or write."""
    bg = ListProperty([0.94, 0.94, 0.94, 1])

    def __init__(self, hint="", multiline=False, height=52, **kw):
        super().__init__(**kw)
        self.bg = list(T.surface2)
        self.height = dp(height)
        self.input = TextInput(hint_text=hint, multiline=multiline, background_normal="",
                               background_active="", background_color=(0, 0, 0, 0),
                               foreground_color=T.ink, cursor_color=T.accent, hint_text_color=T.faint,
                               padding=[dp(14), dp(15), dp(14), dp(10)], font_size=sp(16))
        self.add_widget(self.input)

    @property
    def text(self):
        return self.input.text

    @text.setter
    def text(self, value):
        self.input.text = value


class Toast(BoxLayout):
    bg = ListProperty([0, 0, 0, 1])

    def __init__(self, **kw):
        super().__init__(**kw)
        self.bg = list(T.toast_bg)
        self.width = min(dp(340), Window.width - dp(32))
        self.opacity = 0
        self.lbl = Label(font_size=sp(14), color=T.toast_fg, halign="center", valign="middle", size_hint_y=None)
        self.lbl.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
        self.lbl.bind(texture_size=self._fit)
        self.add_widget(self.lbl)

    def _fit(self, lbl, size):
        lbl.height = size[1]
        self.height = size[1] + dp(24)

    def show(self, text):
        Animation.cancel_all(self)
        self.lbl.text = text
        self.opacity = 0
        anim = (Animation(opacity=1, duration=0.15) + Animation(opacity=1, duration=2.2)
                + Animation(opacity=0, duration=0.4))
        anim.start(self)


# ------------------------------------------------------------------ helpers
def label(text, size=15, color=None, bold=False, halign="left"):
    lb = Label(text=text, font_size=sp(size), color=color or T.ink, bold=bold,
               halign=halign, valign="middle", size_hint_y=None)
    lb.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
    lb.bind(texture_size=lambda w, v: setattr(w, "height", v[1] + dp(4)))
    return lb


def title_block(overline, title, sub=""):
    box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
    box.bind(minimum_height=box.setter("height"))
    if overline:
        box.add_widget(label(overline.upper(), 12, T.mute, bold=True))
    box.add_widget(label(title, 32, T.ink, bold=True))
    if sub:
        box.add_widget(label(sub, 14, T.mute))
    return box


def pill(text, on_press, kind="ghost", height=48, width=None, rounded=False):
    kinds = {"primary": (T.accent, T.on_accent), "tonal": (T.accent_soft, T.accent_text),
             "ghost": (T.surface2, T.ink), "text": ((0, 0, 0, 0), T.mute),
             "danger": (T.danger_soft, T.danger_ink), "chip": (T.surface2, T.ink),
             "chip_on": (T.accent, T.on_accent)}
    bg, fg = kinds[kind]
    p = Pill(text=text, bg=list(bg), fg=list(fg), bg_off=list(T.surface2), fg_off=list(T.faint),
             height=dp(height), rounded=rounded)
    if width:
        p.size_hint_x = None
        p.width = dp(width)
    p.bind(on_release=lambda *_: on_press())
    return p


def chip(text, tone="neutral"):
    tones = {"green": (T.accent_soft, T.accent_text), "amber": (T.amber_soft, T.amber_ink),
             "slate": (T.slate_soft, T.slate_ink), "danger": (T.danger_soft, T.danger_ink),
             "neutral": (T.surface2, T.mute)}
    bg, fg = tones[tone]
    return Chip(text=text, bg=list(bg), fg=list(fg))


def initials(name):
    parts = name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return name[:2].upper() or "?"


def avatar(name, nobody=False):
    if nobody:
        bg, fg = T.slate_soft, T.slate_ink
        text = "?"
    else:
        bg, fg = T.avatars[sum(ord(c) for c in name) % len(T.avatars)]
        text = initials(name)
    return Avatar(text=text, bg=list(bg), color=fg, pos_hint={"center_y": 0.5})


def row(*widgets, height=48, spacing=8):
    r = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(height), spacing=dp(spacing))
    for w in widgets:
        r.add_widget(w)
    return r


def at_right(widget, width=100):
    box = AnchorLayout(anchor_x="right", anchor_y="center", size_hint_x=None, width=dp(width))
    box.add_widget(widget)
    return box


def chip_row(chips):
    r = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(26), spacing=dp(6))
    for c in chips:
        r.add_widget(c)
    r.add_widget(Widget())
    return r


def scroll_list():
    sv = ScrollView(do_scroll_x=False, bar_width=dp(2), bar_color=T.line)
    grid = GridLayout(cols=1, spacing=dp(12), size_hint_y=None, padding=[dp(20), dp(26), dp(20), dp(110)])
    grid.bind(minimum_height=grid.setter("height"))
    sv.add_widget(grid)
    return sv, grid


def h_scroll(widgets, height=42):
    sv = ScrollView(do_scroll_y=False, size_hint_y=None, height=dp(height), bar_width=0)
    inner = BoxLayout(orientation="horizontal", size_hint_x=None, spacing=dp(8))
    inner.bind(minimum_width=inner.setter("width"))
    for w in widgets:
        inner.add_widget(w)
    sv.add_widget(inner)
    return sv


def open_sheet(title, widgets, height_frac=None, dismissable=True):
    """A bottom sheet. Auto height unless height_frac (0..1) is given."""
    modal = ModalView(size_hint=(1, None), height=dp(260), anchor_y="bottom", background="",
                      background_color=(0, 0, 0, 0), overlay_color=T.overlay, auto_dismiss=dismissable)
    sheet = Sheet(bg=list(T.surface), handle=list(T.line))
    if title:
        sheet.add_widget(label(title, 22, T.ink, bold=True))
    for w in widgets:
        sheet.add_widget(w)
    if height_frac:
        modal.size_hint = (1, height_frac)
    else:
        sheet.bind(minimum_height=lambda w, h: setattr(modal, "height", h))
    modal.add_widget(sheet)
    modal.open()
    return modal
