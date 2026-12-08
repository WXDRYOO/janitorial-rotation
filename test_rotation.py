"""tests.py - TC-01 to TC-20 and the Section 12.1 trace. Run: python tests.py
(No Kivy needed.)"""
import os
import tempfile
from datetime import date, timedelta

from rotation import NOBODY, RotaSystem

W1, W2, W3, W4 = date(2026, 11, 2), date(2026, 11, 9), date(2026, 11, 16), date(2026, 11, 23)
SIX = ["Ador", "Nena", "Rudy", "Cora", "Lito", "Mila"]
LAYOUT = {"CEIT": ["CEIT Building", "CEIT Annex"], "CAS": ["CAS Building"], "CED": ["CED Building"]}


def make(janitors=SIX, layout=LAYOUT):
    s = RotaSystem(None, sample=False)
    for j in janitors:
        s.add_janitor(j)
    for d, bs in layout.items():
        s.add_node("CvSU Main Campus", d, "department")
        for b in bs:
            s.add_node(d, b, "building")
    return s


def who(s):
    return {a["building"]: a["who"] for a in s.assignments}


def src(s):
    return {a["building"]: a["source"] for a in s.assignments}


def test_all():
    # TC-01
    s = RotaSystem(None, sample=False)
    assert s.add_janitor("Ador")[0]
    assert s.add_janitor("ador") == (False, "Empty or duplicate name")
    assert s.add_janitor(" ") == (False, "Empty or duplicate name")
    assert s.ring.size() == 1

    # TC-02
    s = make(); s.sync(W1)
    s.set_leave("Nena", True)
    assert who(s)["CEIT Annex"] == "Lito"
    s.remove_janitor("Nena")
    assert s.ring.size() == 5 and s.queue.is_empty()
    s.remove_janitor("Rudy")
    assert s.ring.size() == 4 and who(s)["CAS Building"] == "Mila"

    # TC-03
    s = make(); s.sync(W1)
    assert who(s) == {"CEIT Building": "Ador", "CEIT Annex": "Nena",
                      "CAS Building": "Rudy", "CED Building": "Cora"}
    assert all(a["status"] == "pending" for a in s.assignments)
    assert s.ring.pointer_name() == "Nena"

    # TC-04
    for b in list(who(s)):
        assert s.mark_done(b)
    s.sync(W2)
    assert who(s) == {"CEIT Building": "Nena", "CEIT Annex": "Rudy",
                      "CAS Building": "Cora", "CED Building": "Lito"}
    assert s.ring.pointer_name() == "Rudy"

    # TC-05
    s = make(); s.sync(W1)
    assert s.set_leave("Nena", True) == "Nena is on leave."
    assert who(s)["CEIT Annex"] == "Lito"
    assert s.set_leave("Nena", True) == "No change."
    assert s.stack.size() == 1
    s.undo()
    assert who(s)["CEIT Annex"] == "Nena" and not s.ring.find("Nena").on_leave

    # TC-06
    s = make(); s.sync(W1)
    s.set_leave("Nena", True)
    for b in ("CEIT Building", "CAS Building", "CED Building"):
        s.mark_done(b)
    s.sync(W2)
    assert s.ring.find("Lito").missed == 1
    assert who(s) == {"CEIT Building": "Cora", "CEIT Annex": "Rudy",
                      "CAS Building": "Lito", "CED Building": "Mila"}
    assert src(s)["CEIT Annex"] == "carryover" and s.queue.is_empty()

    # TC-07
    s = make(); s.sync(W1)
    assert s.mark_done("CEIT Building") is True
    assert s.mark_done("CEIT Building") is False and s.mark_done("Nope") is False
    assert s.ring.find("Ador").done == 1

    # TC-08
    s = make(); s.sync(W1)
    s.mark_done("CEIT Building"); s.mark_done("CEIT Annex")
    s.undo()
    assert s._assignment("CEIT Annex")["status"] == "pending"
    s.undo()
    assert s._assignment("CEIT Building")["status"] == "pending" and s.ring.find("Ador").done == 0
    assert s.undo() == "Nothing to undo."

    # TC-09
    s = make(["Ador", "Nena"]); s.sync(W1)
    assert who(s) == {"CEIT Building": "Ador", "CEIT Annex": "Nena",
                      "CAS Building": "Ador", "CED Building": "Nena"}
    assert src(s)["CAS Building"] == "extra" and NOBODY not in who(s).values()

    # TC-10
    s = make(["Ador", "Nena", "Rudy"]); s.sync(W1)
    for b in list(who(s)):
        s.mark_done(b)
    s.sync(W2)
    assert who(s) == {"CEIT Building": "Nena", "CEIT Annex": "Rudy",
                      "CAS Building": "Ador", "CED Building": "Nena"}

    # TC-11
    s = make(); s.sync(W1)
    s.mark_done("CEIT Building")
    s.sync(W2)
    h = s.history[0]
    assert h["week"] == "2026-11-02"
    assert [a["status"] for a in h["assignments"]] == ["done", "missed", "missed", "missed"]
    assert all(s.ring.find(n).missed == 1 for n in ("Nena", "Rudy", "Cora"))
    assert who(s) == {"CEIT Building": "Lito", "CEIT Annex": "Nena",
                      "CAS Building": "Rudy", "CED Building": "Cora"}
    assert s.stack.is_empty() and s.queue.is_empty()

    # TC-12
    s = make()
    for k in range(14):
        s.sync(W1 + timedelta(weeks=k))
    assert len(s.history) == 12

    # TC-13
    s = make(); s.sync(W1); s.sync(date(2026, 12, 14))
    assert sorted(h["week"] for h in s.history) == \
        ["2026-11-02", "2026-11-16", "2026-11-23", "2026-11-30", "2026-12-07"]
    assert s.last_week == "2026-12-14" and len(s.assignments) == 4

    # TC-14
    s = make(); s.sync(W1)
    assert s.add_node("CvSU Main Campus", "CAFENR", "department")[0]
    assert s.add_node("CAFENR", "CAFENR Building", "building")[0]
    assert s.tree.preorder_buildings()[-1] == "CAFENR Building"
    assert s.add_node("CvSU Main Campus", "CAS", "department") == (False, "Empty or duplicate name")
    assert s.add_node("XYZ", "New Bldg", "building") == (False, "Parent not found")
    assert s.add_node("CED Building", "CCJ", "department") == (False, "Invalid parent")

    # TC-15
    s = make(); s.sync(W1)
    assert s.remove_node("CEIT") is True
    assert list(who(s)) == ["CAS Building", "CED Building"]
    assert who(s) == {"CAS Building": "Rudy", "CED Building": "Cora"}
    assert s.remove_node("CvSU Main Campus") is False

    # TC-16
    s = make(); s.sync(W1)
    rows, _ = s.department_report("CEIT")
    assert rows == [("CEIT Building", "Ador", "pending", "ring"), ("CEIT Annex", "Nena", "pending", "ring")]
    assert s.department_report("CAS")[0] == [("CAS Building", "Rudy", "pending", "ring")]
    assert s.department_report("XYZ") == (None, "Department not found")

    # TC-17
    path = os.path.join(tempfile.mkdtemp(), "cleanrota.json")
    s = make(); s.path = path; s.sync(W1)
    s.set_leave("Nena", True); s.mark_done("CEIT Building")
    s2 = RotaSystem(path)
    assert [j.name for j in s2.ring.to_list()] == SIX and s2.ring.pointer_name() == "Nena"
    assert s2.assignments == s.assignments and s2.stack.size() == 2
    assert s2.tree.to_dict() == s.tree.to_dict() and s2.ring.find("Nena").on_leave
    open(path, "w").write("{ not json")
    s3 = RotaSystem(path)
    assert [j.name for j in s3.ring.to_list()] == ["King", "Jann", "Andrew", "Paul"]
    s2.reset(W1)
    assert s2.tree.preorder_buildings() == ["CEIT Building", "CEIT Annex", "CAS Building", "CED Building"]

    # TC-18
    s = make([]); s.sync(W1)
    assert all(a["who"] == NOBODY and a["status"] == "none" for a in s.assignments) and len(s.assignments) == 4

    # TC-19
    s = make(SIX, {}); s.sync(W1)
    assert s.assignments == [] and s.ring.pointer_name() == "Nena"

    # TC-20
    s = make(); seen = []
    for k, d in enumerate((W1, W2, W3, W4)):
        s.sync(d)
        now = who(s)
        assert len(set(now.values())) == 4
        seen.append(now)
        for b in now:
            s.mark_done(b)
    for prev, cur in zip(seen, seen[1:]):
        for b, j in cur.items():
            assert prev.get(b) != j, (b, j)

    # Section 12.1 trace
    s = make(["Ador", "Nena", "Rudy", "Cora"], {"CEIT": ["CEIT Building", "CEIT Annex"], "CAS": ["CAS Building"]})
    s.sync(W1)
    assert who(s) == {"CEIT Building": "Ador", "CEIT Annex": "Nena", "CAS Building": "Rudy"}
    assert s.ring.pointer_name() == "Nena"
    s.set_leave("Nena", True)
    assert who(s)["CEIT Annex"] == "Cora"
    s.mark_done("CAS Building"); s.undo(); s.mark_done("CEIT Building")
    s.sync(W2)
    assert who(s) == {"CEIT Building": "Ador", "CEIT Annex": "Rudy", "CAS Building": "Cora"}
    assert src(s)["CEIT Annex"] == "carryover" and src(s)["CAS Building"] == "carryover"
    assert s.ring.pointer_name() == "Rudy" and s.queue.is_empty()


    # ---- usability additions
    # bulk janitors
    s = RotaSystem(None, sample=False)
    added, skipped = s.add_janitors_bulk("Ador\nNena\n\nador\nRudy")
    assert added == ["Ador", "Nena", "Rudy"] and skipped == ["ador"] and s.ring.size() == 3
    # bulk campus
    added, skipped = s.add_campus_bulk("CEIT, CEIT Building\nCEIT | CEIT Annex\nCAS\tCAS Building\nbad line\nCAS, CAS Building\nCvSU Main Campus, X")
    assert added == ["CEIT Building", "CEIT Annex", "CAS Building"] and len(skipped) == 3
    assert [d.name for d in s.tree.departments()] == ["CEIT", "CAS"]
    s.sync(W1)
    assert who(s) == {"CEIT Building": "Ador", "CEIT Annex": "Nena", "CAS Building": "Rudy"}
    # janitor_week + fairness
    on_leave, rows = s.janitor_week("Nena")
    assert not on_leave and rows == [("CEIT Annex", "CEIT", "pending", "ring")]
    for b in list(who(s)):
        s.mark_done(b)
    s.sync(W2)
    rep = s.fairness_report()
    assert rep["Ador"] == {"CEIT Building": 1, "CEIT Annex": 1} or rep["Ador"]["CEIT Building"] == 1
    assert sum(sum(v.values()) for v in rep.values()) == 6
    # blank start + first-run flag
    path2 = os.path.join(tempfile.mkdtemp(), "x.json")
    s = RotaSystem(path2)
    assert s.is_new and s.ring.size() == 4
    s.start_blank(W1)
    assert s.ring.size() == 0 and s.assignments == [] and RotaSystem(path2).is_new is False

    print("All tests passed: TC-01 to TC-20, the Section 12.1 trace, and the usability extras.")


if __name__ == "__main__":
    test_all()
