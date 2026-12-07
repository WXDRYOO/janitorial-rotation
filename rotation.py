"""rotation.py - the rules of CleanRota (no Kivy in here, so it can be tested alone).

Algorithms: A1 ring rotation, A2 carry-over queue, A3 leave replacement,
A4 extra-building balancing, A5 week closing + catch-up, A6 undo,
A7 campus tree traversal.
"""
import json
import os
from datetime import date, timedelta

from structures import CircularList, GeneralTree, Queue, Stack

CAMPUS = "CvSU Main Campus"
NOBODY = "No janitor available"
HISTORY_LIMIT = 12
MAX_SKIPPED_WEEKS = 4


def monday_of(d):
    return d - timedelta(days=d.weekday())


class Janitor:
    def __init__(self, name, on_leave=False, done=0, missed=0, extras=0):
        self.name = name
        self.on_leave = on_leave
        self.done = done
        self.missed = missed
        self.extras = extras

    def to_dict(self):
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d):
        return cls(**d)


class RotaSystem:
    def __init__(self, path=None, sample=True):
        self.path = path
        self.is_new = not (path and os.path.exists(path))   # True on the very first run
        self._new_state(sample)
        if path and os.path.exists(path):
            try:
                self._load()
            except Exception:           # missing or damaged file -> sample campus
                self._new_state(sample)

    # ------------------------------------------------------------ state
    def _new_state(self, sample):
        self.ring = CircularList()
        self.tree = GeneralTree(CAMPUS)
        self.queue = Queue()
        self.stack = Stack()
        self.assignments = []
        self.history = []
        self.last_week = None
        if sample:
            self._load_sample()

    def _load_sample(self):
        for n in ("King", "Jann", "Andrew", "Paul"):
            self.ring.add(Janitor(n))
        layout = {"CEIT": ["CEIT Building", "CEIT Annex"],
                  "CAS": ["CAS Building"],
                  "CED": ["CED Building"]}
        for dept, buildings in layout.items():
            d = self.tree.add_child(self.tree.root, dept, "department")
            for b in buildings:
                self.tree.add_child(d, b, "building")

    def reset(self, today=None):
        self._new_state(True)
        if today:
            self.sync(today)
        self.save()

    # ------------------------------------------------------ picking (A1, A4)
    def _pick_janitor(self, used):
        """A1: walk the ring once from the pointer; first free janitor wins."""
        for _ in range(self.ring.size()):
            j = self.ring.advance()
            if j.on_leave or j.name in used:
                continue
            return j.name, "ring"
        return None, "ring"

    def _pick_extra(self, load, skip):
        """A4: available janitor with the fewest buildings (then fewest extras)."""
        best, best_key = None, None
        for j in self.ring.to_list_from_pointer():
            if j.on_leave or j.name == skip:
                continue
            key = (load.get(j.name, 0), j.extras)
            if best is None or key < best_key:
                best, best_key = j, key
        if best is None:
            return None, "ring"
        if load.get(best.name, 0) > 0:
            return best.name, "extra"
        return best.name, "ring"

    @staticmethod
    def _record(week, building, who, status, source):
        return {"week": week, "building": building, "who": who,
                "status": status, "source": source}

    # ----------------------------------------------------- generate (A1, A2, A4, A7)
    def generate_week(self, is_new_week=False):
        if self.last_week is None:
            return
        buildings = self.tree.preorder_buildings()                    # A7
        kept = [a for a in self.assignments
                if a["status"] != "none" and a["building"] in buildings]
        kept_names = {a["building"] for a in kept}
        used = {a["who"] for a in kept}
        load = {}
        for a in kept:
            load[a["who"]] = load.get(a["who"], 0) + 1
        result = {}
        start = self.ring.pointer_name()

        # step 1 (A2): carry-over queue first, front to rear
        for entry in self.queue.to_list():
            b = entry["building"]
            if b not in buildings:
                self.queue.remove_first_where(lambda e, en=entry: e is en)
                continue
            if b in kept_names:
                continue
            who, _ = self._pick_janitor(used)
            if who is None:
                break
            self.queue.remove_first_where(lambda e, en=entry: e is en)
            result[b] = self._record(self.last_week, b, who, "pending", "carryover")
            used.add(who)
            load[who] = load.get(who, 0) + 1

        # step 2 (A1, A4): everything else in tree order
        for b in buildings:
            if b in kept_names or b in result:
                continue
            who, src = self._pick_janitor(used)
            if who is None:
                who, src = self._pick_extra(load, None)
            if who is not None:
                used.add(who)
                load[who] = load.get(who, 0) + 1
                if src == "extra":
                    self.ring.find(who).extras += 1
            result[b] = self._record(self.last_week, b, who or NOBODY,
                                     "pending" if who else "none", src)

        by_kept = {a["building"]: a for a in kept}
        self.assignments = [by_kept.get(b) or result[b] for b in buildings]

        if start is not None:
            self.ring.set_pointer(start)       # undo the walking done while picking
            if is_new_week:
                self.ring.advance()            # the weekly shift

    # ------------------------------------------------------------ janitors
    def add_janitor(self, name):
        name = (name or "").strip()
        if not name or self.ring.find(name):
            return False, "Empty or duplicate name"
        self.ring.add(Janitor(name))
        self.generate_week(False)
        self.save()
        return True, f"Added {name}."

    def remove_janitor(self, name):
        node = self.ring.find(name)
        if node is None:
            return "Janitor not found."
        for r in self.assignments:
            if r["who"] == node.name and r["status"] == "pending":
                r["who"], r["status"] = NOBODY, "none"
        self.ring.remove(node.name)
        self.stack = Stack()                  # old undo actions may point at this janitor
        self.generate_week(False)
        self.save()
        return f"Removed {node.name}."

    # --------------------------------------------------------------- campus
    def add_node(self, parent_name, name, kind):
        name = (name or "").strip()
        if not name or self.tree.find(name):
            return False, "Empty or duplicate name"
        parent = self.tree.find(parent_name)
        if parent is None:
            return False, "Parent not found"
        if (kind == "department" and parent.kind != "campus") or \
           (kind == "building" and parent.kind != "department") or \
           kind not in ("department", "building"):
            return False, "Invalid parent"
        self.tree.add_child(parent, name, kind)
        self.generate_week(False)
        self.save()
        return True, f"Added {name}."

    def remove_node(self, name):
        names = self.tree.remove_subtree(name)
        if names is None:
            return False
        for b in names:
            self.assignments = [a for a in self.assignments if a["building"] != b]
            self.queue.remove_where(lambda e, bb=b: e["building"] == bb)
        self.stack = Stack()
        self.generate_week(False)
        self.save()
        return True

    def department_of(self, building):
        p = self.tree.find_parent(building)
        return p.name if p else ""

    def department_report(self, dept_name):
        """A7: subtree traversal of one department."""
        node = self.tree.find(dept_name)
        if node is None or node.kind != "department":
            return None, "Department not found"
        rows = []
        for b in self.tree.preorder_buildings(node):
            r = self._assignment(b)
            if r:
                rows.append((b, r["who"], r["status"], r["source"]))
        return rows, "ok"

    def assignment_for(self, building):
        return self._assignment(building)

    def janitor_week(self, name):
        """(on_leave, [(building, department, status, source)]) for one janitor this week."""
        node = self.ring.find(name)
        if node is None:
            return False, []
        rows = [(a["building"], self.department_of(a["building"]), a["status"], a["source"])
                for a in self.assignments if a["who"] == node.name]
        return node.on_leave, rows

    def fairness_report(self):
        """{janitor: {building: times}} over the saved history and this week."""
        counts = {j.name: {} for j in self.ring.to_list()}
        weeks = [e["assignments"] for e in self.history] + [self.assignments]
        for week in weeks:
            for a in week:
                if a["who"] in counts and a["status"] != "none":
                    c = counts[a["who"]]
                    c[a["building"]] = c.get(a["building"], 0) + 1
        return counts

    def start_blank(self, today=None):
        """Empty campus and no janitors: the supervisor enters the real lists."""
        self._new_state(False)
        if today:
            self.sync(today)
        self.save()

    def add_janitors_bulk(self, text):
        """One name per line. Returns (added, skipped)."""
        added, skipped = [], []
        for line in text.replace(";", "\n").splitlines():
            name = line.strip()
            if not name:
                continue
            if self.ring.find(name):
                skipped.append(name)
                continue
            self.ring.add(Janitor(name))
            added.append(name)
        if added:
            self.generate_week(False)
            self.save()
        return added, skipped

    @staticmethod
    def _split_campus_line(line):
        for sep in ("\t", "|", ","):
            if sep in line:
                dept, bldg = line.split(sep, 1)
                return dept.strip(), bldg.strip()
        return None

    def add_campus_bulk(self, text):
        """One 'Department, Building' per line (comma, | or tab). Returns (added, skipped)."""
        added, skipped = [], []
        for line in text.splitlines():
            if not line.strip():
                continue
            parts = self._split_campus_line(line)
            if not parts or not parts[0] or not parts[1]:
                skipped.append(f"{line.strip()}  (use: Department, Building)")
                continue
            dept, bldg = parts
            node = self.tree.find(dept)
            if node is None:
                node = self.tree.add_child(self.tree.root, dept, "department")
            elif node.kind != "department":
                skipped.append(f"{line.strip()}  ({dept} is not a department)")
                continue
            if self.tree.find(bldg):
                skipped.append(f"{line.strip()}  ({bldg} already exists)")
                continue
            self.tree.add_child(node, bldg, "building")
            added.append(bldg)
        if added:
            self.generate_week(False)
            self.save()
        return added, skipped

    def _assignment(self, building):
        for a in self.assignments:
            if a["building"] == building:
                return a
        return None

    # ---------------------------------------------------------- leave (A3)
    def _replacement(self, name):
        used = {a["who"] for a in self.assignments if a["status"] != "none"}
        load = {}
        for a in self.assignments:
            if a["status"] != "none":
                load[a["who"]] = load.get(a["who"], 0) + 1
        for j in self.ring.to_list_from_pointer():
            if j.name != name and not j.on_leave and j.name not in used:
                return j.name, "ring"
        return self._pick_extra(load, name)

    def set_leave(self, name, value):
        node = self.ring.find(name)
        if node is None:
            return "Janitor not found."
        if node.on_leave == value:
            return "No change."
        action = {"type": "leave", "who": node.name, "building": "",
                  "previous": node.on_leave, "changes": [], "extra_added": []}
        node.on_leave = value
        if value:
            for r in self.assignments:
                if r["who"] == node.name and r["status"] == "pending":
                    action["changes"].append(dict(r))
                    sub, src = self._replacement(node.name)
                    r["who"] = sub or NOBODY
                    r["source"] = src
                    r["status"] = "pending" if sub else "none"
                    if src == "extra" and sub:
                        self.ring.find(sub).extras += 1
                        action["extra_added"].append(sub)
        self.stack.push(action)
        self.save()
        return f"{node.name} is on leave." if value else f"{node.name} is back."

    # ------------------------------------------------------- done / undo (A6)
    def mark_done(self, building):
        r = self._assignment(building)
        if r is None or r["status"] != "pending":
            return False
        r["status"] = "done"
        node = self.ring.find(r["who"])
        if node:
            node.done += 1
        self.stack.push({"type": "done", "who": r["who"], "building": building,
                         "previous": False, "changes": [], "extra_added": []})
        self.save()
        return True

    def undo(self):
        a = self.stack.pop()
        if a is None:
            return "Nothing to undo."
        node = self.ring.find(a["who"])
        if a["type"] == "done":
            r = self._assignment(a["building"])
            if r and r["status"] == "done" and r["who"] == a["who"]:
                r["status"] = "pending"
                if node:
                    node.done -= 1
            msg = f"Undid: {a['who']} marked {a['building']} done"
        else:
            if node:
                node.on_leave = a["previous"]
            for old in a["changes"]:
                r = self._assignment(old["building"])
                if r:
                    r.update(old)
            for j in a["extra_added"]:
                n = self.ring.find(j)
                if n:
                    n.extras -= 1
            msg = f"Undid: {a['who']} back" if a["previous"] else f"Undid: {a['who']} on leave"
        self.save()
        return msg

    # ----------------------------------------------- close + catch up (A5)
    def _enqueue_once(self, building, reason, week):
        if self.queue.find(lambda e: e["building"] == building) is None:
            self.queue.enqueue({"building": building, "reason": reason, "since": week})

    def close_week(self, week):
        if not self.assignments:
            return
        for a in self.assignments:
            if a["status"] == "pending":
                a["status"] = "missed"
                node = self.ring.find(a["who"])
                if node:
                    node.missed += 1
                self._enqueue_once(a["building"], "missed", week)
            elif a["status"] == "none":
                self._enqueue_once(a["building"], "uncovered", week)
        self.history.insert(0, {"week": week, "assignments": self.assignments})
        del self.history[HISTORY_LIMIT:]
        self.assignments = []
        self.stack = Stack()

    def sync(self, today):
        this_week = monday_of(today)
        if self.last_week is None:
            self.last_week = this_week.isoformat()
            self.generate_week(True)
            self.save()
            return
        last = date.fromisoformat(self.last_week)
        if last >= this_week:
            return
        gap = (this_week - last).days // 7
        self.close_week(self.last_week)
        if gap > MAX_SKIPPED_WEEKS + 1:
            last = this_week - timedelta(weeks=MAX_SKIPPED_WEEKS)
        else:
            last = last + timedelta(weeks=1)
        while last < this_week:
            self.last_week = last.isoformat()
            self.generate_week(True)
            self.close_week(self.last_week)
            last += timedelta(weeks=1)
        self.last_week = this_week.isoformat()
        self.generate_week(True)
        self.save()

    # ----------------------------------------------------------- save / load
    def to_dict(self):
        return {"tree": self.tree.to_dict(),
                "ring": [j.to_dict() for j in self.ring.to_list()],
                "pointer": self.ring.pointer_name(),
                "queue": self.queue.to_list(),
                "stack": self.stack.to_list(),
                "assignments": self.assignments,
                "history": self.history,
                "last_week": self.last_week}

    def save(self):
        if not self.path:
            return
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=1)
        os.replace(tmp, self.path)

    def _load(self):
        with open(self.path, encoding="utf-8") as f:
            data = json.load(f)
        self._new_state(False)
        self.tree = GeneralTree.from_dict(data["tree"])
        for d in data["ring"]:
            self.ring.add(Janitor.from_dict(d))
        if data.get("pointer"):
            self.ring.set_pointer(data["pointer"])
        for e in data["queue"]:
            self.queue.enqueue(e)
        for a in reversed(data["stack"]):          # oldest first, so the top is restored
            self.stack.push(a)
        self.assignments = data["assignments"]
        self.history = data["history"]
        self.last_week = data["last_week"]