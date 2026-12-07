"""ui_smoke.py - runs main.py's screens WITHOUT Kivy, using stand-in widget classes.
It cannot judge how things look; it catches wiring mistakes (wrong names, crashes).
Run: python ui_smoke.py"""
import sys
import tempfile
import types

OPEN_SHEETS, SCHEDULED = [], []


class Canvas:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def clear(self): pass


class W:
    text, values, disabled, index, opacity = "", [], False, 0, 1
    width = height = 24
    x = y = center_x = center_y = top = 0
    pos, size, center = (0, 0), (24, 24), (0, 0)
    texture_size = (50, 20)

    def __init__(self, **kw):
        self.children, self.slides, self._b = [], [], {}
        self.canvas = Canvas()
        for k, v in kw.items():
            setattr(self, k, v)

    def bind(self, **kw):
        for k, fn in kw.items():
            self._b.setdefault(k, []).append(fn)

    def fire(self, ev, *a):
        for fn in self._b.get(ev, []):
            fn(self, *a)

    def add_widget(self, w):
        self.children.append(w)
        self.slides.append(w)

    def clear_widgets(self):
        self.children = []

    def setter(self, name):
        return lambda *a: None

    def open(self):
        OPEN_SHEETS.append(self)

    def dismiss(self):
        if self in OPEN_SHEETS:
            OPEN_SHEETS.remove(self)

    def load_slide(self, s):
        self.index = self.slides.index(s)


def walk(w):
    yield w
    for c in getattr(w, "children", []):
        yield from walk(c)


def find(root, text):
    for w in walk(root):
        if getattr(w, "text", None) == text and "on_release" in w._b:
            return w
    raise AssertionError(f"button {text!r} not found")


def press(root, text):
    find(root, text).fire("on_release")


def find_field(root):
    for w in walk(root):
        if hasattr(w, "input"):
            return w
    raise AssertionError("no field")


def install_stubs():
    def mod(name, **attrs):
        m = types.ModuleType(name)
        m.__dict__.update(attrs)
        sys.modules[name] = m
        return m

    class Anim:
        def __init__(self, **kw): pass
        def __add__(self, o): return self
        def start(self, w): pass
        @staticmethod
        def cancel_all(w): pass

    anything = type("G", (), {"__init__": lambda self, *a, **k: None})
    mod("kivy")
    mod("kivy.animation", Animation=Anim)
    mod("kivy.app", App=type("App", (), {"__init__": lambda s: setattr(s, "user_data_dir", tempfile.mkdtemp()),
                                           "run": lambda s: None}))
    mod("kivy.clock", Clock=types.SimpleNamespace(
        schedule_once=lambda fn, t=0: SCHEDULED.append(fn), schedule_interval=lambda fn, t: None))
    mod("kivy.core"); mod("kivy.core.window", Window=types.SimpleNamespace(width=420, height=780))
    mod("kivy.graphics", Color=anything, Ellipse=anything, Line=anything, Rectangle=anything,
        RoundedRectangle=anything)
    mod("kivy.lang", Builder=types.SimpleNamespace(load_string=lambda s: None))
    mod("kivy.metrics", dp=lambda x: x, sp=lambda x: x)
    mod("kivy.properties", ListProperty=lambda d=None: list(d or []), StringProperty=lambda d="": d,
        NumericProperty=lambda d=0: d, BooleanProperty=lambda d=False: d)
    mod("kivy.utils", platform="linux")
    mod("kivy.uix")
    mod("kivy.uix.behaviors", ButtonBehavior=type("ButtonBehavior", (), {}))
    for name, cls in (("anchorlayout", "AnchorLayout"), ("boxlayout", "BoxLayout"), ("button", "Button"),
                      ("carousel", "Carousel"), ("floatlayout", "FloatLayout"), ("gridlayout", "GridLayout"),
                      ("label", "Label"), ("modalview", "ModalView"), ("scrollview", "ScrollView"),
                      ("textinput", "TextInput"), ("widget", "Widget")):
        mod("kivy.uix." + name, **{cls: type(cls, (W,), {})})


def main():
    install_stubs()
    import main as app_module
    app = app_module.CleanRotaApp()
    app.build()

    # first run: welcome sheet -> sample
    assert app.rota.is_new
    for fn in list(SCHEDULED):
        fn(0)
    press(OPEN_SHEETS[-1], "Try the sample")
    assert app.rota.ring.size() == 4 and len(app.rota.assignments) == 4

    # this week: find my building chip, mark done, undo
    press(app.week_grid, "Jann")
    assert app.me == "Jann"
    press(app.week_grid, "Mark done")
    assert sum(a["status"] == "done" for a in app.rota.assignments) == 1
    press(app.week_grid, "Undo")
    assert all(a["status"] == "pending" for a in app.rota.assignments)

    # history, fairness
    app.show_history(); app.show_fairness()

    # janitors: sheet add, paste, leave toggles
    app.open_add_janitor()
    f = find_field(OPEN_SHEETS[-1]); f.text = "Lito"
    press(OPEN_SHEETS[-1], "Add")
    assert app.rota.ring.find("Lito")
    app.add_janitors_from("Mila\nLito\nPedro")
    assert app.rota.ring.size() == 7
    press(app.janitor_grid, "Leave")
    assert any(j.on_leave for j in app.rota.ring.to_list())
    press(app.janitor_grid, "Leave")
    assert not any(j.on_leave for j in app.rota.ring.to_list())
    app.open_paste_janitors()
    app.ask_remove_janitor("Pedro")
    press(OPEN_SHEETS[-1], "Remove")
    assert not app.rota.ring.find("Pedro")

    # campus: menu -> department -> building (chips), paste, report, remove
    app.open_add_menu()
    press(OPEN_SHEETS[-1], "New department")
    find_field(OPEN_SHEETS[-1]).text = "CAFENR"
    press(OPEN_SHEETS[-1], "Add department")
    app.open_add_building()
    press(OPEN_SHEETS[-1], "CAFENR")
    find_field(OPEN_SHEETS[-1]).text = "CAFENR Building"
    press(OPEN_SHEETS[-1], "Add building")
    assert "CAFENR Building" in app.rota.tree.preorder_buildings()
    app.add_campus_from("CAS, CAS Annex\nnonsense")
    app.open_paste_campus(); app.show_report("CAFENR")
    app.ask_remove_node("CAS Annex")
    press(OPEN_SHEETS[-1], "Remove")
    assert "CAS Annex" not in app.rota.tree.preorder_buildings()

    # fab routes by page
    app.carousel.index = 0; app.fab_action()
    app.carousel.index = 2; app.fab_action()
    app.carousel.index = 1

    # reset needs two taps
    press(app.campus_grid, "Reset everything")
    assert app.reset_armed and app.rota.ring.size() == 6
    press(app.campus_grid, "Tap again to wipe everything")
    assert app.rota.ring.size() == 4

    app.tick(0)
    app.on_stop()

    # second launch: no welcome, data and theme loaded
    app2 = app_module.CleanRotaApp()
    app2.user_data_dir = app.user_data_dir
    app2.build()
    assert not app2.rota.is_new and app2.rota.ring.size() == 4
    print("UI smoke test passed (wiring only; run main.py to see the real thing).")


if __name__ == "__main__":
    main()