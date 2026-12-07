"""main.py - CleanRota (Kivy). Three swipeable pages: Janitors | This week | Campus.

Run:  python main.py        (needs: pip install kivy)
"""
import os
from datetime import date, timedelta

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.carousel import Carousel
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.utils import platform

from rotation import CAMPUS, NOBODY, RotaSystem
from theme import T, alpha
from widgets import (Bar, Fab, Field, NavItem, Progress, Surface, Toast,
                     at_right, avatar, chip, chip_row, h_scroll, label, open_sheet, pill, row,
                     scroll_list, title_block)


def nice_day(d):
    return f"{d.strftime('%b')} {d.day}"


class CleanRotaApp(App):
    title = "CvSU Janitorial Rotation"

    # ------------------------------------------------------------------ build
    def build(self):
        Window.clearcolor = T.bg
        if platform not in ("android", "ios"):
            Window.size = (420, 780)
        else:
            Window.softinput_mode = "below_target"

        self.rota = RotaSystem(os.path.join(self.user_data_dir, "cleanrota.json"))
        self.me = None
        self.reset_armed = False
        self.pick_dept = None
        if not self.rota.is_new:
            self.rota.sync(date.today())

        self.root_box = FloatLayout()
        self._mount(1)
        if self.rota.is_new:
            Clock.schedule_once(lambda dt: self.show_welcome(), 0.4)
        Clock.schedule_interval(self.tick, 60)
        return self.root_box

    def _mount(self, index=1):
        """(Re)build the whole interface with the current theme."""
        rb = self.root_box
        rb.clear_widgets()
        main = BoxLayout(orientation="vertical")

        self.carousel = Carousel(direction="right", loop=False)
        self.janitor_scroll, self.janitor_grid = scroll_list()
        self.week_scroll, self.week_grid = scroll_list()
        self.campus_scroll, self.campus_grid = scroll_list()
        for s in (self.janitor_scroll, self.week_scroll, self.campus_scroll):
            self.carousel.add_widget(s)
        main.add_widget(self.carousel)

        nav = Bar(orientation="horizontal", size_hint_y=None, height=dp(68), bg=list(T.surface),
                  border=list(T.line), padding=[dp(8), 0])
        self.nav_items = []
        for i, (kind, name) in enumerate((("people", "Janitors"), ("week", "This week"), ("campus", "Campus"))):
            item = NavItem(kind, name)
            item.bind(on_release=lambda *_, i=i: self._go(i))
            self.nav_items.append(item)
            nav.add_widget(item)
        main.add_widget(nav)
        rb.add_widget(main)

        self.toast = Toast(pos_hint={"center_x": 0.5, "y": 0.13})
        rb.add_widget(self.toast)
        self.fab = Fab(bg=list(T.accent), fg=list(T.on_accent), shadow=[0, 0, 0, 0.18],
                       pos_hint={"right": 0.94, "y": 0.13})
        self.fab.bind(on_release=lambda *_: self.fab_action())
        rb.add_widget(self.fab)

        self.carousel.bind(index=lambda *_: self._on_page())
        self.refresh()
        self._style_nav(index)
        Clock.schedule_once(lambda dt: self._go(index), 0)

    def on_stop(self):
        self.rota.save()

    # ---------------------------------------------------------------- chrome
    def _go(self, i):
        self.carousel.load_slide(self.carousel.slides[i])
        self._style_nav(i)

    def _on_page(self):
        self._style_nav(self.carousel.index)

    def _style_nav(self, i):
        for k, item in enumerate(self.nav_items):
            item.set_active(k == i)
        show = i != 1
        self.fab.disabled = not show
        Animation.cancel_all(self.fab)
        Animation(opacity=1 if show else 0, duration=0.18).start(self.fab)

    def fab_action(self):
        if self.carousel.index == 0:
            self.open_add_janitor()
        elif self.carousel.index == 2:
            self.open_add_menu()

    def say(self, text):
        self.toast.show(text)

    def tick(self, dt):
        """Every 60 s: has a new week started?"""
        if self.rota.is_new:
            return
        before = self.rota.last_week
        self.rota.sync(date.today())
        if self.rota.last_week != before:
            self.refresh()
            self.say("New week! Your fresh list is ready.")

    def refresh(self):
        self.refresh_week()
        self.refresh_janitors()
        self.refresh_campus()

    # --------------------------------------------------------------- welcome
    def show_welcome(self):
        def blank():
            sheet.dismiss()
            self.rota.start_blank(date.today())
            self.rota.is_new = False
            self.refresh()

        def sample():
            sheet.dismiss()
            self.rota.sync(date.today())
            self.rota.is_new = False
            self.refresh()
        sheet = open_sheet("Welcome", [
            label("A different building for every janitor, every week. It remembers who cleaned what "
                  "and carries missed buildings over.", 15, T.mute),
            label("Start blank to enter your real lists, or look around with sample data first.", 15, T.mute),
            pill("Start blank", blank, "primary"),
            pill("Try the sample", sample, "ghost")], dismissable=False)

    # ------------------------------------------------------------- This week
    def refresh_week(self):
        r = self.rota
        g = self.week_grid
        g.clear_widgets()
        total = len(r.assignments)
        done = sum(1 for a in r.assignments if a["status"] == "done")
        if r.last_week:
            start = date.fromisoformat(r.last_week)
            rng = f"{nice_day(start)} - {nice_day(start + timedelta(days=6))}"
        else:
            rng = "No week yet"
        g.add_widget(title_block(rng, "This week"))
        g.add_widget(self._hero(done, total))

        people = [j.name for j in r.ring.to_list()]
        if self.me and self.me not in people:
            self.me = None
        if people:
            g.add_widget(label("Find my building", 13, T.mute, bold=True))
            chips = []
            for n in people:
                on = (n == self.me)
                chips.append(self._me_chip(n, on))
            g.add_widget(h_scroll(chips))
        undo = pill("Undo", self.do_undo, "ghost", 44)
        undo.disabled = r.stack.is_empty()
        g.add_widget(row(undo, pill("History", self.show_history, "ghost", 44), height=44))
        if self.me:
            g.add_widget(self._mine_card(self.me))

        if not r.assignments:
            c = Surface(bg=list(T.surface), border=list(T.line), shadow=list(T.shadow))
            c.add_widget(label("Nothing to clean yet", 18, T.ink, bold=True))
            c.add_widget(label("Add janitors and buildings with the + button on their pages. "
                               "Paste a list to add many at once.", 14, T.mute))
            g.add_widget(c)
        last_dept = None
        for a in r.assignments:
            dept = r.department_of(a["building"])
            if dept != last_dept:
                g.add_widget(label(dept.upper(), 12, T.mute, bold=True))
                last_dept = dept
            g.add_widget(self._building_card(a, dept))

    def _me_chip(self, name, on):
        p = pill(name, lambda n=name: self.pick_me(n), "chip_on" if on else "chip", 38, rounded=True)
        p.size_hint_x = None
        p.bind(texture_size=lambda w, s: setattr(w, "width", s[0] + dp(32)))
        return p

    def pick_me(self, name):
        self.me = None if self.me == name else name
        self.refresh_week()

    def _hero(self, done, total):
        c = Surface(bg=list(T.accent), border=list(T.accent), shadow=list(T.shadow))
        c.add_widget(label("Progress", 13, alpha(T.on_accent, 0.75), bold=True))
        c.add_widget(label(f"{done} of {total} done" if total else "Nothing scheduled", 28, T.on_accent, bold=True))
        c.add_widget(Progress(value=(done / total if total else 0), track=list(alpha(T.on_accent, 0.22)),
                              fill=list(T.on_accent)))
        if not total:
            sub = "Add janitors and buildings to get started."
        elif done == total:
            sub = "All clean. Great work!"
        else:
            sub = f"{total - done} to go"
        c.add_widget(label(sub, 14, alpha(T.on_accent, 0.85)))
        return c

    def _mine_card(self, name):
        _, rows = self.rota.janitor_week(name)
        c = Surface(bg=list(T.accent_soft), border=list(T.accent_soft), shadow=[0, 0, 0, 0])
        c.add_widget(label(f"Hi {name}!", 18, T.accent_text, bold=True))
        if not rows:
            c.add_widget(label("No building for you this week.", 15, T.ink))
        else:
            for b, dept, status, source in rows:
                state = {"done": "done", "pending": "to do"}.get(status, status)
                c.add_widget(label(f"{b} ({dept}) - {state}", 16, T.ink, bold=True))
        return c

    def _building_card(self, a, dept):
        c = Surface(bg=list(T.surface), border=list(T.line), shadow=list(T.shadow))
        nobody = a["status"] == "none"
        who = None if nobody else a["who"]
        top = row(height=48, spacing=12)
        top.add_widget(avatar(who or "?", nobody))
        col = BoxLayout(orientation="vertical")
        col.add_widget(label(a["building"], 17, T.ink, bold=True))
        col.add_widget(label(f"{who or NOBODY}  ·  {dept}", 13, T.mute))
        top.add_widget(col)
        status_chip = {"pending": chip("To do", "amber"), "done": chip("Done", "green"),
                       "missed": chip("Missed", "danger"), "none": chip("Open", "slate")}[a["status"]]
        top.add_widget(at_right(status_chip, 78))
        c.add_widget(top)
        tags = []
        if a["source"] == "carryover" and not nobody:
            tags.append(chip("Carried over", "slate"))
        if a["source"] == "extra" and not nobody:
            tags.append(chip("Extra building", "amber"))
        if self.me and who == self.me:
            tags.append(chip("That's you", "green"))
        if tags:
            c.add_widget(chip_row(tags))
        if a["status"] == "pending":
            c.add_widget(pill("Mark done", lambda b=a["building"]: self.do_done(b), "primary", 46))
        return c

    def do_done(self, building):
        if not self.rota.mark_done(building):
            self.say("That one can't be marked.")
        self.refresh()

    def do_undo(self):
        self.rota.undo()
        self.refresh()

    def show_history(self):
        h = self.rota.history
        if not h:
            self.info_sheet("History", ["No finished weeks yet. A week is saved here when it closes."])
            return
        buttons = []
        for e in h:
            done = sum(1 for a in e["assignments"] if a["status"] == "done")
            missed = sum(1 for a in e["assignments"] if a["status"] == "missed")
            text = f"Week of {nice_day(date.fromisoformat(e['week']))}   ·   {done} done, {missed} missed"
            buttons.append(pill(text, lambda en=e: self.show_week_detail(en), "ghost", 46))
        self.info_sheet("Last 12 weeks", [], buttons, hint="Tap a week to see the details.")

    def show_week_detail(self, entry):
        lines = [f"{a['building']}: {a['who'] if a['status'] != 'none' else NOBODY} ({a['status']})"
                 for a in entry["assignments"]]
        self.info_sheet(f"Week of {nice_day(date.fromisoformat(entry['week']))}", lines or ["Empty week."])

    def info_sheet(self, title, lines, extra=(), hint=""):
        """A tall sheet with a scrolling list."""
        sv = ScrollView(do_scroll_x=False, bar_width=dp(2))
        grid = GridLayout(cols=1, spacing=dp(10), size_hint_y=None, padding=[0, 0, 0, dp(8)])
        grid.bind(minimum_height=grid.setter("height"))
        if hint:
            grid.add_widget(label(hint, 14, T.mute))
        for ln in lines:
            grid.add_widget(label(ln, 15, T.ink))
        for w in extra:
            grid.add_widget(w)
        sv.add_widget(grid)
        sheet = open_sheet(title, [sv, pill("Close", lambda: sheet.dismiss(), "ghost")], height_frac=0.72)
        return sheet

    # -------------------------------------------------------------- Janitors
    def refresh_janitors(self):
        g = self.janitor_grid
        g.clear_widgets()
        people = self.rota.ring.to_list()
        g.add_widget(title_block("", "Janitors", f"{len(people)} people in the rotation"))
        g.add_widget(row(pill("Fairness record", self.show_fairness, "ghost", 44),
                         pill("Paste a list", self.open_paste_janitors, "ghost", 44), height=44))
        if not people:
            c = Surface(bg=list(T.surface), border=list(T.line), shadow=list(T.shadow))
            c.add_widget(label("No janitors yet", 18, T.ink, bold=True))
            c.add_widget(label("Tap + to add the first one.", 14, T.mute))
            g.add_widget(c)
        start = self.rota.ring.pointer_name()
        for j in people:
            c = Surface(bg=list(T.surface), border=list(T.line), shadow=list(T.shadow))
            on_leave, rows = self.rota.janitor_week(j.name)
            mine = ", ".join(r[0] for r in rows) if rows else "no building"
            top = row(height=48, spacing=12)
            top.add_widget(avatar(j.name))
            col = BoxLayout(orientation="vertical")
            col.add_widget(label(j.name, 17, T.ink, bold=True))
            col.add_widget(label(f"This week: {mine}", 13, T.mute))
            top.add_widget(col)
            if j.name == start:
                top.add_widget(at_right(chip("Up next", "green"), 80))
            c.add_widget(top)
            c.add_widget(chip_row([chip(f"{j.done} done"), chip(f"{j.missed} missed"), chip(f"{j.extras} extra")]))
            # one neutral "Leave" toggle; filled green means it is switched on
            btn = pill("Leave", lambda n=j.name, v=j.on_leave: self.do_leave(n, not v),
                       "primary" if j.on_leave else "ghost", 44)
            c.add_widget(row(btn, pill("Remove", lambda n=j.name: self.ask_remove_janitor(n), "danger", 44, 100),
                             height=44))
            g.add_widget(c)

    def do_leave(self, name, value):
        self.rota.set_leave(name, value)
        self.refresh()

    def open_add_janitor(self):
        f = Field("Name of a janitor")

        def go():
            ok, msg = self.rota.add_janitor(f.text)
            if not ok:
                self.say(msg)
            else:
                sheet.dismiss()
                self.refresh()

        def paste():
            sheet.dismiss()
            self.open_paste_janitors()
        f.input.bind(on_text_validate=lambda *_: go())
        sheet = open_sheet("Add a janitor", [f, row(pill("Paste a list", paste, "ghost"),
                                                    pill("Add", go, "primary"))])
        Clock.schedule_once(lambda dt: setattr(f.input, "focus", True), 0.25)

    def open_paste_janitors(self):
        f = Field("King\nJann\nAndrew", multiline=True, height=170)

        def go():
            sheet.dismiss()
            self.add_janitors_from(f.text)
        sheet = open_sheet("Paste janitors", [label("One name per line. Duplicates are skipped.", 14, T.mute), f,
                                              row(pill("Cancel", lambda: sheet.dismiss(), "ghost"),
                                                  pill("Add them", go, "primary"))])

    def add_janitors_from(self, text):
        added, skipped = self.rota.add_janitors_bulk(text)
        if skipped:
            self.say(f"Skipped {len(skipped)} duplicate(s).")
        self.refresh()

    def show_fairness(self):
        report = self.rota.fairness_report()
        lines = []
        for name, counts in report.items():
            lines.append(f"{name}: " + (", ".join(f"{b} x{n}" for b, n in counts.items()) if counts else "none yet"))
        self.info_sheet("Fairness record", lines or ["No janitors yet."],
                        hint="Buildings each janitor has had, past weeks plus this week.")

    def ask_remove_janitor(self, name):
        self.confirm_sheet("Remove janitor?", f"Remove {name}? Their buildings go to someone else.",
                           lambda: (self.rota.remove_janitor(name), self.refresh()))

    def confirm_sheet(self, title, text, on_yes):
        def yes():
            sheet.dismiss()
            on_yes()
        sheet = open_sheet(title, [label(text, 15, T.mute),
                                   row(pill("Never mind", lambda: sheet.dismiss(), "ghost"),
                                       pill("Remove", yes, "danger"))])

    # ---------------------------------------------------------------- Campus
    def refresh_campus(self):
        g = self.campus_grid
        g.clear_widgets()
        depts = self.rota.tree.departments()
        n_b = len(self.rota.tree.preorder_buildings())
        g.add_widget(title_block(CAMPUS, "Campus", f"{len(depts)} departments  ·  {n_b} buildings"))
        g.add_widget(pill("Paste a list of buildings", self.open_paste_campus, "ghost", 44))
        if not depts:
            c = Surface(bg=list(T.surface), border=list(T.line), shadow=list(T.shadow))
            c.add_widget(label("No departments yet", 18, T.ink, bold=True))
            c.add_widget(label("Tap + to add a department or paste a list.", 14, T.mute))
            g.add_widget(c)
        for d in depts:
            c = Surface(bg=list(T.surface), border=list(T.line), shadow=list(T.shadow))
            top = row(height=48, spacing=12)
            top.add_widget(avatar(d.name))
            col = BoxLayout(orientation="vertical")
            col.add_widget(label(d.name, 17, T.ink, bold=True))
            col.add_widget(label(f"{len(d.children)} building(s)", 13, T.mute))
            top.add_widget(col)
            c.add_widget(top)
            for b in d.children:
                lb = label(b.name, 15, T.ink)
                lb.pos_hint = {"center_y": 0.5}
                c.add_widget(row(lb, pill("Remove", lambda n=b.name: self.ask_remove_node(n), "text", 38, 84),
                                 height=38))
            c.add_widget(row(pill("Report", lambda n=d.name: self.show_report(n), "tonal", 44),
                             pill("Remove department", lambda n=d.name: self.ask_remove_node(n), "danger", 44),
                             height=44))
            g.add_widget(c)
        self.reset_btn = pill("Reset everything", self.do_reset, "text", 44)
        g.add_widget(self.reset_btn)

    def open_add_menu(self):
        def to(fn):
            def go():
                sheet.dismiss()
                fn()
            return go
        sheet = open_sheet("Add to campus", [
            pill("New department", to(self.open_add_dept), "primary"),
            pill("New building", to(self.open_add_building), "ghost"),
            pill("Paste a list of buildings", to(self.open_paste_campus), "ghost")])

    def open_add_dept(self):
        f = Field("Department name, e.g. CEIT")

        def go():
            ok, msg = self.rota.add_node(CAMPUS, f.text, "department")
            if not ok:
                self.say(msg)
            else:
                sheet.dismiss()
                self.refresh()
        f.input.bind(on_text_validate=lambda *_: go())
        sheet = open_sheet("New department", [f, pill("Add department", go, "primary")])
        Clock.schedule_once(lambda dt: setattr(f.input, "focus", True), 0.25)

    def open_add_building(self):
        names = [d.name for d in self.rota.tree.departments()]
        if not names:
            self.say("Add a department first.")
            return
        sel = {"dept": self.pick_dept if self.pick_dept in names else names[0]}
        chips = []

        def paint():
            for n, p in chips:
                on = (n == sel["dept"])
                p.bg = list(T.accent if on else T.surface2)
                p.fg = list(T.on_accent if on else T.ink)

        def choose(n):
            sel["dept"] = n
            paint()
        for n in names:
            p = pill(n, lambda n=n: choose(n), "chip", 38, rounded=True)
            p.size_hint_x = None
            p.bind(texture_size=lambda w, s: setattr(w, "width", s[0] + dp(32)))
            chips.append((n, p))
        paint()
        f = Field("Building name")

        def go():
            ok, msg = self.rota.add_node(sel["dept"], f.text, "building")
            if not ok:
                self.say(msg)
            else:
                self.pick_dept = sel["dept"]
                sheet.dismiss()
                self.refresh()
        f.input.bind(on_text_validate=lambda *_: go())
        sheet = open_sheet("New building", [label("In which department?", 14, T.mute),
                                            h_scroll([p for _, p in chips]), f,
                                            pill("Add building", go, "primary")])
        Clock.schedule_once(lambda dt: setattr(f.input, "focus", True), 0.25)

    def open_paste_campus(self):
        f = Field("CEIT, CEIT Building\nCEIT, CEIT Annex\nCAS, CAS Building", multiline=True, height=170)

        def go():
            sheet.dismiss()
            self.add_campus_from(f.text)
        sheet = open_sheet("Paste buildings", [
            label("One per line: Department, Building. New departments are created for you.", 14, T.mute), f,
            row(pill("Cancel", lambda: sheet.dismiss(), "ghost"), pill("Add them", go, "primary"))])

    def add_campus_from(self, text):
        added, skipped = self.rota.add_campus_bulk(text)
        self.refresh()
        if skipped:
            self.info_sheet("Skipped lines", skipped)

    def show_report(self, dept):
        rows, msg = self.rota.department_report(dept)
        if rows is None:
            self.say(msg)
            return
        lines = ([f"{b}: {who if status != 'none' else NOBODY} ({status})" for b, who, status, source in rows]
                 or ["No buildings in this department yet."])
        self.info_sheet(f"{dept} this week", lines)

    def ask_remove_node(self, name):
        self.confirm_sheet("Remove from campus?", f"Remove {name}? Anything inside it goes too.",
                           lambda: (self.rota.remove_node(name), self.refresh()))

    def do_reset(self):
        if not self.reset_armed:
            self.reset_armed = True
            self.reset_btn.text = "Tap again to wipe everything"
            self.reset_btn.fg = list(T.danger_ink)
            Clock.schedule_once(self._disarm_reset, 4)
            return
        self.reset_armed = False
        self.rota.reset(date.today())
        self.refresh()

    def _disarm_reset(self, *_):
        self.reset_armed = False
        if hasattr(self, "reset_btn"):
            self.reset_btn.text = "Reset everything"
            self.reset_btn.fg = list(T.mute)


if __name__ == "__main__":
    CleanRotaApp().run()