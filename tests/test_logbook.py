"""Tests for Logbook's rules. Run: python3 tests/test_logbook.py"""
import datetime, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import logbook as lb

D = datetime.date
TODAY = D(2026, 11, 26)          # a Thursday
LANGS = [{"code": "es", "name": "Spanish"}, {"code": "fr", "name": "French"}]


def settings(folder, **kw):
    return dict({"folder": folder, "languages": [dict(l) for l in LANGS], "current": "", "week_start": 0,
                 "lookups": True, "tmdb_key": "", "stats_folder": ""}, **kw)


def do(s, fn, today=TODAY, lang="es"):
    return lb.change(s, lang, today, fn)


def st(s, today=TODAY, lang="es"):
    return lb.state(s, lang, today)


def add(s, title="Pimsleur French 1", kind="course", count=30, lang="es", **kw):
    """Add a show, course or book and return its id."""
    return do(s, lambda l: lb.item_add(l, dict(title=title, type=kind, count=count, **kw)), lang=lang)["id"]


def item(s, iid, today=TODAY, lang="es"):
    return [i for i in st(s, today, lang)["items"] if i["id"] == iid][0]


def part(s, iid, name, today=TODAY):
    return [p for p in item(s, iid, today)["parts"] if p["name"] == name][0]


def log_time(s, iid, name, minutes=30, date=None, today=TODAY, tick=False):
    pid = part(s, iid, name, today)["id"]
    raw = {"minutes": minutes, "date": date or today.isoformat()}
    return do(s, lambda l: lb.part_log(l, iid, pid, raw, today, tick), today)


def tick(s, iid, name, minutes=30, date=None, today=TODAY):
    return log_time(s, iid, name, minutes, date, today, tick=True)


def untick(s, iid, name):
    pid = part(s, iid, name)["id"]
    return do(s, lambda l: lb.part_undo(l, iid, pid))


def quick(s, title="InnerFrench 12", kind="podcast", minutes=18, date=None, today=TODAY, again=False, lang="es", **kw):
    raw = dict(title=title, type=kind, minutes=minutes, date=date or today.isoformat(), **kw)
    return do(s, lambda l: lb.oneoff_add(l, raw, today, again), today, lang)


def raises(fn, text=""):
    try:
        fn()
    except (ValueError, lb.LogError) as e:
        assert text.lower() in str(e).lower(), str(e)
        return True
    raise AssertionError("expected an error")


def write_stats(folder, days):
    lb.write_json(os.path.join(folder, lb.STATS_FILE), {"app": "PathToFluent Waypoint", "format": 1, "days": days})


def day(date, known, lang="es", **kw):
    return dict({"date": date, "language": lang, "known_words": known, "learning_words": 5, "known_sentences": 3,
                 "cards_studied": 40, "cards_ready": 10, "cards_waiting": 200}, **kw)


OLD = {"app": "PathToFluent Logbook", "format": 1, "language": "es", "entries": [
    {"date": "2026-11-26", "type": "course", "title": "Pimsleur Level 1 Lesson 4", "minutes": 30, "note": "", "link": "",
     "id": "aaa111", "added": "2026-11-26T14:46:38"},
    {"date": "2026-11-27", "type": "course", "title": "Pimsleur Level 1 Lesson 5", "minutes": 31, "note": "hard", "link": "",
     "id": "aaa112", "added": "2026-11-27T09:00:00"},
    {"date": "2026-11-27", "type": "show", "title": "Otto von Bismarck, canciller y demonio", "minutes": 86, "note": "",
     "link": "https://www.youtube.com/watch?v=3_DJB6-vCT4", "id": "bbb111", "added": "2026-11-27T14:51:48"},
    {"date": "2026-11-27", "type": "show", "title": "Salvador S01E01", "minutes": 62, "note": "", "link": "",
     "id": "ccc111", "added": "2026-11-27T15:57:09"},
    {"date": "2026-11-28", "type": "show", "title": "Salvador 1x02", "minutes": 20, "note": "", "link": "",
     "id": "ccc112", "added": "2026-11-28T10:00:00"},
    {"date": "2026-11-28", "type": "show", "title": "Salvador S01E02", "minutes": 40, "note": "", "link": "",
     "id": "ccc113", "added": "2026-11-28T20:00:00"},
    {"date": "2026-11-28", "type": "show", "title": "Blade Runner 2049", "minutes": 160, "note": "", "link": "",
     "id": "ddd111", "added": "2026-11-28T22:00:00"},
    {"date": "2026-11-28", "type": "conversation", "title": "italki 3", "minutes": 45, "note": "", "link": "",
     "id": "eee111", "added": "2026-11-28T23:00:00"}],
    "milestones": [{"id": "hours-10", "kind": "hours", "value": 10, "date": "2026-11-20", "label": "10 hours of Spanish",
                    "recorded": "2026-11-20T10:00:00"},
                   {"id": "finished-salvador", "kind": "finished", "type": "show", "title": "Salvador",
                    "date": "2026-11-28", "label": "Finished Salvador", "recorded": "2026-11-28T21:00:00"},
                   {"id": "finished-gone", "kind": "finished", "type": "show", "title": "Something else",
                    "date": "2026-11-01", "label": "Finished Something else", "recorded": "2026-11-01T21:00:00"}]}


# ───────────── items and their parts ─────────────
def test_a_course_is_added_with_its_lessons():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        it = item(s, add(s))
        assert (it["title"], it["type"], it["done"], it["total"], it["minutes"], it["finished"], it["started"]) == (
            "Pimsleur French 1", "course", 0, 30, 0, "", False)
        assert [p["name"] for p in it["parts"]][:2] == ["Lesson 1", "Lesson 2"] and it["parts"][-1]["name"] == "Lesson 30"
        assert st(s)["totals"]["all"]["minutes"] == 0


def test_a_show_has_episodes_and_a_book_has_chapters_unless_named():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        assert item(s, add(s, "Lupin", "show", 5))["parts"][0]["name"] == "Episode 1"
        assert item(s, add(s, "Le Petit Prince", "book", 27))["parts"][26]["name"] == "Chapter 27"
        assert item(s, add(s, "Assimil", "course", 3, word="Day"))["parts"][2]["name"] == "Day 3"
        i = add(s, "Call My Agent", "show", None, parts="S01E01 Cécile (52 min)\nS01E02 Line (55 min)\n\n")
        assert [(p["name"], p["length"]) for p in item(s, i)["parts"]] == [("S01E01 Cécile (52 min)", 52), ("S01E02 Line (55 min)", 55)]


def test_item_checks():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        add(s, "Lupin", "show", 5)
        assert raises(lambda: add(s, "lupin", "show", 5), "already have")
        add(s, "Lupin", "book", 5)                       # same title, another type
        assert raises(lambda: add(s, "", "show", 5), "title")
        assert raises(lambda: add(s, "X", "opera", 5), "type")
        assert raises(lambda: add(s, "X", "show", 0), "how many")
        assert raises(lambda: add(s, "X", "show", 501), "how many")
        assert raises(lambda: add(s, "X", "show", None, parts="a\nA"), "both called")
        assert raises(lambda: add(s, "X", "show", 1, link="ftp://x"), "link")


def test_ticking_a_lesson_records_its_time_and_offers_the_next():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s)
        r = tick(s, i, "Lesson 1", 32)
        it = item(s, i)
        assert r["finished"] is False and (it["done"], it["minutes"], it["started"], it["usual"]) == (1, 32, True, 32)
        assert it["next_name"] == "Lesson 2" and it["parts"][0]["done"] == TODAY.isoformat()
        t = st(s)["totals"]
        assert t["week"]["minutes"] == 32 and t["all"]["by_type"] == {"course": 32}


def test_time_can_be_logged_against_a_lesson_without_ticking_it():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s)
        log_time(s, i, "Lesson 1", 20, "2026-11-24")
        it = item(s, i)
        p = it["parts"][0]
        assert (it["done"], it["minutes"], it["started"], it["next_name"]) == (0, 20, True, "Lesson 1")
        assert p["done"] == "" and p["minutes"] == 20 and len(p["sessions"]) == 1
        tick(s, i, "Lesson 1", 15, "2026-11-26")         # Done adds the last of the time and ticks it
        p = item(s, i)["parts"][0]
        assert p["done"] == "2026-11-26" and p["minutes"] == 35 and [x["date"] for x in p["sessions"]] == ["2026-11-24", "2026-11-26"]
        h = st(s)["history"]
        assert [(x["date"], x["minutes"], x["part"], x["kind"]) for x in h] == [
            ("2026-11-26", 15, "Lesson 1", "session"), ("2026-11-24", 20, "Lesson 1", "session")]
        t = lb.totals(lb.rows(lb.load_log(d, "es")), D(2026, 11, 24))
        assert t["all"]["minutes"] == 35 and t["week"]["minutes"] == 20     # each stretch counts on its own day


def test_done_needs_minutes_unless_time_is_already_logged():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s)
        assert raises(lambda: tick(s, i, "Lesson 1", ""), "minutes")
        assert raises(lambda: tick(s, i, "Lesson 1", 0), "between 1 and")
        assert raises(lambda: log_time(s, i, "Lesson 1", ""), "minutes")
        assert raises(lambda: log_time(s, i, "Lesson 1", 1441), "between 1 and")
        assert raises(lambda: tick(s, i, "Lesson 1", 30, "2026-11-27"), "future")
        assert raises(lambda: tick(s, i, "Lesson 1", 30, "nonsense"), "valid")
        assert item(s, i)["started"] is False and not os.path.exists(lb.log_path(d, "es")) or item(s, i)["minutes"] == 0
        log_time(s, i, "Lesson 1", 20)
        tick(s, i, "Lesson 1", "")                       # nothing more to add: just tick it
        p = item(s, i)["parts"][0]
        assert p["done"] == TODAY.isoformat() and p["minutes"] == 20 and len(p["sessions"]) == 1


def test_unticking_keeps_the_time_and_time_is_removed_one_stretch_at_a_time():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s)
        log_time(s, i, "Lesson 1", 20, "2026-11-25")
        tick(s, i, "Lesson 1", 10)
        untick(s, i, "Lesson 1")
        p = part(s, i, "Lesson 1")
        assert p["done"] == "" and p["minutes"] == 30
        first = p["sessions"][0]
        do(s, lambda l: lb.session_edit(l, i, p["id"], first["id"], {"minutes": "25", "date": "2026-11-24"}, TODAY))
        p = part(s, i, "Lesson 1")
        assert (p["sessions"][0]["minutes"], p["sessions"][0]["date"], p["minutes"]) == (25, "2026-11-24", 35)
        assert raises(lambda: do(s, lambda l: lb.session_edit(l, i, p["id"], first["id"], {"minutes": 0}, TODAY)), "between")
        do(s, lambda l: lb.session_delete(l, i, p["id"], first["id"]))
        assert part(s, i, "Lesson 1")["minutes"] == 10 and st(s)["totals"]["all"]["minutes"] == 10
        assert raises(lambda: do(s, lambda l: lb.session_delete(l, i, p["id"], first["id"])), "no longer exists")


def test_time_can_be_added_to_a_ticked_part():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s)
        tick(s, i, "Lesson 1", 30, "2026-11-25")
        log_time(s, i, "Lesson 1", 12)                   # went over it again
        p = part(s, i, "Lesson 1")
        assert p["done"] == "2026-11-25" and p["minutes"] == 42


def test_parts_tick_in_any_order_and_the_last_one_finishes_the_item():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s, "Lupin", "show", 3)
        tick(s, i, "Episode 3", 50, "2026-11-20")
        assert item(s, i)["next_name"] == "Episode 1"
        tick(s, i, "Episode 1", 50, "2026-11-24")
        r = tick(s, i, "Episode 2", 50, "2026-11-22")
        it = item(s, i)
        assert r["finished"] and it["finished"] == "2026-11-24"          # dated the day of its latest part
        ms = [m for m in st(s)["milestones"] if m["kind"] == "finished"]
        assert len(ms) == 1 and ms[0]["label"] == "Finished Lupin" and ms[0]["date"] == "2026-11-24"
        untick(s, i, "Episode 2")                        # reopens it and removes the milestone
        assert item(s, i)["finished"] == "" and not [m for m in st(s)["milestones"] if m["kind"] == "finished"]
        assert item(s, i)["minutes"] == 150


def test_finish_by_hand_reopen_and_delete():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s, "Lupin", "show", 3)
        tick(s, i, "Episode 1", 50)
        do(s, lambda l: lb.item_finish(l, i, TODAY))
        assert item(s, i)["finished"] == TODAY.isoformat()
        log_time(s, i, "Episode 2", 10)                  # going back to it does not reopen it
        assert item(s, i)["finished"]
        mid = [m["id"] for m in st(s)["milestones"] if m["kind"] == "finished"][0]
        do(s, lambda l: lb.milestone_remove(l, mid))
        assert item(s, i)["finished"] == ""
        assert raises(lambda: do(s, lambda l: lb.item_delete(l, i)), "time logged")
        do(s, lambda l: lb.item_delete(l, i, True))
        assert st(s)["items"] == [] and st(s)["totals"]["all"]["minutes"] == 0
        add(s, "Lupin", "show", 3)                       # the title is free again


def test_editing_the_parts_still_to_do():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s, "Lupin", "show", 3)
        tick(s, i, "Episode 1", 50)
        log_time(s, i, "Episode 2", 10)
        edit = lambda todo, **kw: do(s, lambda l: lb.item_edit(l, i, dict({"title": "Lupin", "type": "show", "todo": todo}, **kw)))
        edit("Ep two\nEp three")                         # same number of lines: renamed in place
        assert [p["name"] for p in item(s, i)["parts"]] == ["Episode 1", "Ep two", "Ep three"]
        assert part(s, i, "Ep two")["minutes"] == 10
        assert raises(lambda: edit("Ep three"), "time logged against it")   # would drop a part that holds time
        assert raises(lambda: edit("episode 1\nEp two\nEp three\nEp 4"), "already ticked")
        edit("Ep two\nEp three\nEp four\nEp five")
        assert item(s, i)["total"] == 5
        edit("Ep two", title="Lupin (Netflix)")
        it = item(s, i)
        assert it["title"] == "Lupin (Netflix)" and [p["name"] for p in it["parts"]] == ["Episode 1", "Ep two"]
        tick(s, i, "Ep two", "")
        assert item(s, i)["finished"]
        edit("S02E01")                                   # more to do: open again
        assert item(s, i)["finished"] == "" and item(s, i)["total"] == 3


def test_changing_a_title_does_not_finish_an_item_whose_parts_are_all_ticked():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        lb.write_json(lb.log_path(d, "es"), OLD)
        i = [x for x in st(s)["items"] if x["title"] == "Pimsleur Level 1"][0]["id"]
        do(s, lambda l: lb.item_edit(l, i, {"title": "Pimsleur Spanish 1", "type": "course"}))
        it = item(s, i)
        assert it["title"] == "Pimsleur Spanish 1" and it["finished"] == "" and it["done"] == it["total"] == 2


# ───────────── single entries ─────────────
def test_quick_log_and_the_log_it_again_question():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s)
        assert quick(s) == {"duplicate": True}
        quick(s, again=True)
        quick(s, date="2026-11-25")
        x = st(s)
        assert x["totals"]["all"]["minutes"] == 54 and x["items"] == [] and x["milestones"] == []
        assert x["titles"] == [{"title": "InnerFrench 12", "type": "podcast", "minutes": 18}]
        oid = x["history"][0]["id"]
        do(s, lambda l: lb.oneoff_edit(l, oid, {"title": "InnerFrench 13", "type": "podcast", "minutes": 20}, TODAY))
        do(s, lambda l: lb.oneoff_delete(l, oid))
        assert st(s)["totals"]["all"]["minutes"] == 36
        assert raises(lambda: quick(s, minutes=""), "minutes") and raises(lambda: quick(s, title=" "), "title")
        assert raises(lambda: quick(s, date="2026-11-27"), "future")


# ───────────── totals ─────────────
def test_streak_and_weeks():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        fri = D(2026, 11, 27)
        for day_ in ("2026-11-23", "2026-11-24", "2026-11-25", "2026-11-27"):
            quick(s, minutes=10, date=day_, today=fri)
        quick(s, minutes=99, date="2026-11-22", today=fri)                # last week, a Sunday
        t = st(s, fri)["totals"]
        assert t["streak"] == 1 and t["week"]["minutes"] == 40 and t["all"]["minutes"] == 139 and t["week_from"] == "2026-11-23"
        assert st(s, D(2026, 11, 26))["totals"]["streak"] == 4          # Sunday to Wednesday, ending yesterday


def test_one_log_per_language():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s, minutes=40)
        i = add(s, "Assimil", "course", 100, lang="fr", word="Day")
        pid = item(s, i, lang="fr")["parts"][0]["id"]
        do(s, lambda l: lb.part_log(l, i, pid, {"minutes": 25}, TODAY, True), lang="fr")
        assert st(s, lang="es")["totals"]["all"]["minutes"] == 40 and st(s, lang="es")["items"] == []
        assert st(s, lang="fr")["totals"]["all"]["minutes"] == 25 and st(s, lang="fr")["lang_name"] == "French"
        assert sorted(n for n in os.listdir(d) if n.startswith("logbook-")) == ["logbook-es.json", "logbook-fr.json"]
        assert json.load(open(lb.log_path(d, "fr")))["language"] == "fr"


# ───────────── a log written before 0.5.0 ─────────────
def test_titles_are_split_into_what_it_is_and_which_part():
    f = lb.split_title
    assert f("Pimsleur Level 1 Lesson 4") == ("Pimsleur Level 1", "Lesson 4")
    assert f("Salvador S01E01", "show") == ("Salvador", "S01E01") and f("Salvador 1x02", "show") == ("Salvador", "S01E02")
    assert f("Salvador - s1 e3", "show") == ("Salvador", "S01E03")
    assert f("Blade Runner 2049", "show") == ("Blade Runner 2049", "")       # a show's bare number is its name
    assert f("Lupin Episode 3", "show") == ("Lupin", "Episode 3")
    assert f("Assimil 12") == ("Assimil", "12") and f("Assimil Leçon 12") == ("Assimil", "Leçon 12")
    assert f("Dreaming Spanish") == ("Dreaming Spanish", "") and f("2049") == ("2049", "")


def test_an_older_log_is_brought_forward_and_kept():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        lb.write_json(lb.log_path(d, "es"), OLD)
        before = open(lb.log_path(d, "es"), encoding="utf-8").read()
        x = st(s, D(2026, 11, 29))
        items = {i["title"]: i for i in x["items"]}
        assert sorted(items) == ["Pimsleur Level 1", "Salvador"]
        p = items["Pimsleur Level 1"]
        assert (p["type"], p["done"], p["total"], p["minutes"], p["finished"]) == ("course", 2, 2, 61, "")
        assert [(q["name"], q["done"], q["minutes"]) for q in p["parts"]] == [("Lesson 4", "2026-11-26", 30), ("Lesson 5", "2026-11-27", 31)]
        assert p["parts"][1]["sessions"][0]["note"] == "hard" and p["parts"][1]["sessions"][0]["id"] == "aaa112"
        sv = items["Salvador"]
        assert [(q["name"], q["minutes"], len(q["sessions"])) for q in sv["parts"]] == [("S01E01", 62, 1), ("S01E02", 60, 2)]
        assert sv["finished"] == "2026-11-28"
        singles = {h["title"]: h for h in x["history"] if h["kind"] == "oneoff"}
        assert sorted(singles) == ["Blade Runner 2049", "Otto von Bismarck, canciller y demonio", "italki 3"]
        assert singles["Otto von Bismarck, canciller y demonio"]["link"].endswith("3_DJB6-vCT4")
        assert x["totals"]["all"]["minutes"] == sum(e["minutes"] for e in OLD["entries"]) and x["totals"]["entries"] == 8
        ids = {m["id"]: m for m in x["milestones"]}
        assert "hours-10" in ids and "finished-gone" in ids and ids["finished-" + sv["id"]]["item"] == sv["id"]
        assert "finished-salvador" not in ids
        assert open(lb.kept_copy(d, "es"), encoding="utf-8").read() == before      # the file as it was
        now = json.load(open(lb.log_path(d, "es"), encoding="utf-8"))
        assert now["format"] == 2 and "entries" not in now and "_upgraded" not in now
        for n in range(15):                              # ordinary backups are tidied; that copy never is
            quick(s, title="t%d" % n, today=D(2026, 11, 29))
        assert os.path.exists(lb.kept_copy(d, "es")) and len(lb.backups(d, "es")) == lb.KEEP_BACKUPS
        st(s, D(2026, 11, 29))
        assert open(lb.kept_copy(d, "es"), encoding="utf-8").read() == before


def test_a_finished_mark_with_nothing_behind_it_can_be_removed():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        lb.write_json(lb.log_path(d, "es"), OLD)
        st(s)
        do(s, lambda l: lb.milestone_remove(l, "finished-gone"))
        assert "finished-gone" not in {m["id"] for m in st(s)["milestones"]}


# ───────────── safety of the data ─────────────
def test_a_damaged_log_is_never_overwritten():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s)
        quick(s, title="another")
        for bad in ("{ broken", json.dumps({"items": [{"id": "1", "title": "x", "parts": [{"id": "p", "name": "n"}]}], "oneoffs": []}),
                    json.dumps({"entries": [{"date": "2026-13-40", "minutes": 5}]}), "[]"):
            open(lb.log_path(d, "es"), "w").write(bad)
            x = st(s)
            assert "can't be read" in x["error"] and "newest backup" in x["error"] and x["items"] == []
            assert raises(lambda: quick(s, title="more"), "can't be read")
            assert open(lb.log_path(d, "es")).read() == bad


def test_backups_keep_the_last_ten_and_hold_the_previous_version():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        for n in range(14):
            quick(s, title="t%d" % n)
        b = lb.backups(d, "es")
        assert len(b) == 10 and len(json.load(open(b[-1]))["oneoffs"]) == 13
        assert lb.backups(d, "fr") == []
        text = open(lb.log_path(d, "es"), encoding="utf-8").read()
        assert "\n" in text and '"title": "t13"' in text         # plain and readable


def test_folder_must_be_chosen_and_exist():
    assert st(settings(""))["configured"] is False
    x = st(settings("/no/such/folder"))
    assert x["configured"] is False and "can't be found" in x["error"]
    assert raises(lambda: quick(settings("")), "choose a data folder")


# ───────────── languages and settings ─────────────
def test_adding_a_language_and_remembering_the_current_one():
    with tempfile.TemporaryDirectory() as d:
        os.environ["LOGBOOK_SETTINGS"] = os.path.join(d, "settings.json")
        try:
            lb.write_json(lb.settings_path(), {"folder": d, "languages": [{"code": "es", "name": "Spanish"}], "week_start": 0,
                                               "lookups": True, "tmdb_key": "k" * 32, "junk": 1})
            s = lb.load_settings()
            assert lb.pick_lang(s) == "es" and "junk" not in s
            assert lb.language_add(s, {"code": " FR ", "name": "French"}) == {"ok": True, "lang": "fr"}
            s = lb.load_settings()
            assert [l["code"] for l in lb.languages(s)] == ["es", "fr"] and lb.pick_lang(s) == "fr" and s["tmdb_key"] == "k" * 32
            assert lb.pick_lang(s, "es") == "es" and lb.pick_lang(s, "xx") == "fr"
            assert raises(lambda: lb.language_add(s, {"code": "fr", "name": "Français"}), "already")
            assert raises(lambda: lb.language_add(s, {"code": "de", "name": "french"}), "already")
            assert raises(lambda: lb.language_add(s, {"code": "d", "name": "German"}), "short code")
            assert raises(lambda: lb.language_add(s, {"code": "de", "name": ""}), "name")
            lb.set_current(s, "es")
            assert lb.pick_lang(lb.load_settings()) == "es"
            assert raises(lambda: lb.set_current(s, "xx"), "unknown")
            x = lb.state(lb.load_settings(), "fr", TODAY)
            assert x["tmdb"] is True and "k" * 32 not in json.dumps(x)       # the key never reaches the page
            assert lb.languages({"languages": "nonsense"}) == [{"code": "es", "name": "Spanish"}]
        finally:
            del os.environ["LOGBOOK_SETTINGS"]


# ───────────── card numbers ─────────────
def test_no_stats_file_shows_time_only():
    with tempfile.TemporaryDirectory() as d:
        x = st(settings(d))
        assert x["cards"] == {"numbers": None, "note": ""} and x["progress"]["words_next"] is None


def test_card_numbers_their_change_and_each_language_its_own():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_stats(d, [day("2026-10-20", 20), day("2026-11-19", 60), day("2026-11-26", 90), day("2026-11-27", 999),
                        day("2026-11-26", 7, "fr")])
        n = st(s)["cards"]["numbers"]
        assert (n["date"], n["known_words"], n["change7"], n["change30"], n["cards_waiting"]) == ("2026-11-26", 90, 30, 70, 200)
        assert st(s, lang="fr")["cards"]["numbers"]["known_words"] == 7
        assert st(s)["progress"]["words_next"] == 100 and st(s)["progress"]["words_to_go"] == 10
        before = open(os.path.join(d, lb.STATS_FILE)).read()
        quick(s)
        assert open(os.path.join(d, lb.STATS_FILE)).read() == before      # Logbook never writes it


def test_damaged_stats_file_never_breaks_the_log():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        open(os.path.join(d, lb.STATS_FILE), "w").write("{ nope")
        quick(s)
        x = st(s)
        assert "can't be read" in x["cards"]["note"] and x["totals"]["all"]["minutes"] == 18


def test_stats_can_live_in_another_folder():
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
        write_stats(other, [day("2026-11-26", 42)])
        assert st(settings(d, stats_folder=other))["cards"]["numbers"]["known_words"] == 42


# ───────────── milestones ─────────────
def write_passive(folder, videos, lang="es", **kw):
    lb.write_json(lb.passive_path(folder, lang), dict({"format": 1, "language": lang, "videos": videos}, **kw))


def vid(date, minutes, vid="", title=""):
    return {"date": date, "id": vid, "title": title, "minutes": minutes}


def test_no_passive_file_changes_nothing():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s)
        x = st(s)
        assert x["passive"] == {"totals": None, "days": [], "note": ""}
        assert json.load(open(lb.summary_path(d, "es")))["passive"] is None


def test_passive_time_is_totalled_apart_from_my_hours():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s, minutes=18)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa"), vid("2026-11-26", 25, "bbbbbbbbbbb"),
                          vid("2026-11-24", 30, "ccccccccccc"), vid("2026-11-18", 60, "ddddddddddd"),
                          vid("2026-10-30", 90, "eeeeeeeeeee"), vid("2026-11-27", 99, "fffffffffff")])
        x = st(s)
        t = x["passive"]["totals"]
        assert (t["week"], t["last_week"], t["month"], t["all"]) == (95, 60, 155, 245)      # tomorrow's line is ignored
        assert t["latest"] == "2026-11-26" and t["left_out"] == 0
        assert x["passive"]["days"][0] == {"date": "2026-11-26", "minutes": 65, "videos": 2, "tracks": 0, "logged": 0, "left_out": 0}
        assert x["totals"]["all"]["minutes"] == 18 and x["totals"]["streak"] == 1 and x["totals"]["entries"] == 1
        assert x["progress"]["minutes_to_go"] == 600 - 18 and x["milestones"] == []
        assert all(e["kind"] != "passive" for e in x["history"])


def test_passive_hours_never_earn_a_milestone_or_a_streak():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-%02d" % n, 600, "aaaaaaaaa%02d" % n) for n in range(20, 27)])
        x = st(s)
        assert x["passive"]["totals"]["all"] == 4200 and x["milestones"] == [] and x["totals"]["streak"] == 0
        assert not os.path.exists(lb.log_path(d, "es"))                 # reading the file never writes a log


def test_a_video_i_logged_myself_is_left_out_of_passive_time():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa"), vid("2026-11-26", 25, "bbbbbbbbbbb"),
                          vid("2026-11-25", 30, "ccccccccccc"), vid("2026-11-25", 10, "ddddddddddd"),
                          vid("2026-11-25", 12, "eeeeeeeeeee")])
        assert st(s)["passive"]["totals"]["all"] == 117
        quick(s, link="https://www.youtube.com/watch?v=aaaaaaaaaaa&t=30s")              # a single entry with its link
        i = add(s, "Canal", "show", 2, link="https://youtu.be/ccccccccccc")              # an item with its link
        pid = part(s, i, "Episode 1")["id"]                                              # a link written in a note
        do(s, lambda l: lb.part_log(l, i, pid, {"minutes": 9, "note": "saw https://www.youtube.com/watch?v=ddddddddddd."}, TODAY))
        x = st(s)["passive"]
        assert x["totals"]["all"] == 37 and x["totals"]["left_out"] == 3
        assert x["days"] == [{"date": "2026-11-26", "minutes": 25, "videos": 1, "tracks": 0, "logged": 0, "left_out": 1},
                             {"date": "2026-11-25", "minutes": 12, "videos": 1, "tracks": 0, "logged": 0, "left_out": 2}]
        o = [e for e in st(s)["history"] if e["kind"] == "oneoff"][0]
        do(s, lambda l: lb.oneoff_delete(l, o["id"]))                                    # un-log it and it is passive again
        assert st(s)["passive"]["totals"]["all"] == 77


def test_passive_lines_twice_capped_and_without_an_id():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa"), vid("2026-11-26", 55, "aaaaaaaaaaa"),      # later line wins
                          vid("2026-11-26", 10), vid("2026-11-26", 10),                                  # no id: both count
                          vid("2026-11-25", 1000, "bbbbbbbbbbb"), vid("2026-11-25", 1000, "ccccccccccc")])
        days = st(s)["passive"]["days"]
        assert days[0]["minutes"] == 75 and days[0]["videos"] == 3
        assert days[1]["minutes"] == 1440                               # a day never holds more than 24 hours


def trk(date, minutes, tid="", title="", plays=1):
    return {"date": date, "id": tid, "title": title, "album": "An album", "artist": "Someone", "plays": plays, "minutes": minutes}


def test_music_tracks_count_beside_videos():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s, minutes=18)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa")],
                      tracks=[trk("2026-11-26", 3, "A1B2C3D4E5F60718"), trk("2026-11-26", 6, "0011223344556677", plays=2),
                              trk("2026-11-25", 4, "A1B2C3D4E5F60718"), trk("2026-11-27", 9, "FFFFFFFFFFFFFFFF")])
        x = st(s)
        assert x["passive"]["days"] == [
            {"date": "2026-11-26", "minutes": 49, "videos": 1, "tracks": 2, "logged": 0, "left_out": 0},
            {"date": "2026-11-25", "minutes": 4, "videos": 0, "tracks": 1, "logged": 0, "left_out": 0}]   # tomorrow's is ignored
        assert x["passive"]["totals"]["all"] == 53 and x["totals"]["all"]["minutes"] == 18 and x["milestones"] == []
        text = open(lb.summary_path(d, "es"), encoding="utf-8").read()
        assert json.loads(text)["passive"]["all_time"]["minutes"] == 53
        assert "A1B2C3D4E5F60718" not in text and "An album" not in text


def test_a_file_with_tracks_only_and_a_track_listed_twice():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        lb.write_json(lb.passive_path(d, "es"), {"format": 1, "language": "es", "tracks": [
            trk("2026-11-26", 3, "A1B2C3D4E5F60718"), trk("2026-11-26", 9, "A1B2C3D4E5F60718", plays=3),   # later line wins
            trk("2026-11-26", 2), trk("2026-11-26", 2)]})                                                  # no id: both count
        quick(s, link="https://www.youtube.com/watch?v=A1B2C3D4E5F")                 # a link never takes a track out
        days = st(s)["passive"]["days"]
        assert days == [{"date": "2026-11-26", "minutes": 13, "videos": 0, "tracks": 3, "logged": 0, "left_out": 0}]


def test_a_track_id_that_looks_like_a_video_id_is_still_a_track():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa")], tracks=[trk("2026-11-26", 5, "aaaaaaaaaaa")])
        assert st(s)["passive"]["days"][0]["minutes"] == 45                          # same id, different kinds: both count
        quick(s, link="https://youtu.be/aaaaaaaaaaa")
        d0 = st(s)["passive"]["days"][0]
        assert (d0["minutes"], d0["videos"], d0["tracks"], d0["left_out"]) == (5, 0, 1, 1)


def test_a_damaged_passive_file_never_breaks_the_log():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s, minutes=18)
        for bad in ("{ broken", json.dumps({"videos": [vid("2026-11-26", 0, "aaaaaaaaaaa")]}),
                    json.dumps({"videos": [vid("26 Nov", 5)]}), json.dumps({"language": "fr", "videos": []}), json.dumps({"format": 1, "language": "es"}),
                    json.dumps({"videos": [], "tracks": [trk("2026-11-26", 0, "A1")]}), json.dumps({"videos": [], "tracks": "x"}), "[]"):
            open(lb.passive_path(d, "es"), "w").write(bad)
            x = st(s)
            assert "can't be read" in x["passive"]["note"] and x["passive"]["totals"] is None, bad
            assert x["totals"]["all"]["minutes"] == 18 and not x["error"]
        quick(s, title="Another", minutes=5)
        assert st(s)["totals"]["all"]["minutes"] == 23 and open(lb.passive_path(d, "es")).read() == "[]"


def test_each_language_has_its_own_passive_file_and_logbook_never_writes_it():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa")])
        write_passive(d, [vid("2026-11-26", 7, "bbbbbbbbbbb")], lang="fr")
        before = open(lb.passive_path(d, "es")).read()
        quick(s, link="https://www.youtube.com/watch?v=bbbbbbbbbbb")                     # logged in Spanish, watched in French
        assert st(s)["passive"]["totals"]["all"] == 40 and st(s, lang="fr")["passive"]["totals"]["all"] == 7
        assert open(lb.passive_path(d, "es")).read() == before


def test_summary_carries_passive_numbers_and_nothing_else_about_them():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa", "Un título privado"), vid("2026-11-24", 30, "ccccccccccc"),
                          vid("2026-11-18", 60, "ddddddddddd")])
        quick(s)
        text = open(lb.summary_path(d, "es"), encoding="utf-8").read()
        x = json.loads(text)
        assert x["passive"] == {"this_week": {"minutes": 70, "hours": 1.2, "days": [{"date": "2026-11-24", "minutes": 30},
                                                                                     {"date": "2026-11-26", "minutes": 40}]},
                                "last_week": {"minutes": 60, "hours": 1.0}, "this_month": {"minutes": 130, "hours": 2.2},
                                "all_time": {"minutes": 130, "hours": 2.2}}
        assert x["format"] == 1 and x["all_time"]["minutes"] == 18
        assert "aaaaaaaaaaa" not in text and "privado" not in text


def test_a_one_off_logged_as_passive_stays_out_of_my_hours():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        quick(s, minutes=18)
        quick(s, "Radio Ambulante", "podcast", 45, passive=True)                         # no passive file at all
        quick(s, "Radio Ambulante", "podcast", 30, date="2026-11-17", passive=True)
        x = st(s)
        assert x["totals"]["all"] == {"minutes": 18, "by_type": {"podcast": 18}} and x["totals"]["entries"] == 1
        assert x["progress"]["minutes_to_go"] == 600 - 18
        t = x["passive"]["totals"]
        assert (t["week"], t["last_week"], t["month"], t["all"], t["left_out"]) == (45, 30, 75, 75, 0)
        assert x["passive"]["days"][0] == {"date": "2026-11-26", "minutes": 45, "videos": 0, "tracks": 0, "logged": 1, "left_out": 0}
        h = x["history"]                                                                 # still listed, with its real type
        assert len(h) == 3 and [e["passive"] for e in h] == [True, False, True] and h[0]["type"] == "podcast"
        sm = json.load(open(lb.summary_path(d, "es")))
        assert sm["all_time"]["minutes"] == 18 and sm["passive"]["all_time"]["minutes"] == 75
        assert [e["minutes"] for e in sm["this_week"]["entries"]] == [18]                # the summary lists no passive entry
        raw = dict(title="Radio Ambulante", type="podcast", minutes=45, date=TODAY.isoformat())
        do(s, lambda l: lb.oneoff_edit(l, h[0]["id"], raw, TODAY))                       # unticking Passive moves it into my hours
        x = st(s)
        assert x["totals"]["all"]["minutes"] == 63 and x["passive"]["totals"]["all"] == 30
        do(s, lambda l: lb.oneoff_edit(l, h[0]["id"], dict(raw, passive=True), TODAY))   # and ticking it moves it back
        assert st(s)["totals"]["all"]["minutes"] == 18 and st(s)["passive"]["totals"]["all"] == 75
        assert quick(s, "Radio Ambulante", "podcast", 45, passive=True) == {"duplicate": True}


def test_passive_time_never_earns_a_streak_or_a_milestone_when_typed():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        for n in range(20, 27):
            quick(s, "Radio %d" % n, "podcast", 600, date="2026-11-%02d" % n, passive=True)
        x = st(s)
        assert x["passive"]["totals"]["all"] == 4200 and x["milestones"] == [] and x["totals"]["streak"] == 0
        assert x["totals"]["all"]["minutes"] == 0 and x["progress"]["minutes_to_go"] == 600


def test_passive_time_against_an_episode_leaves_it_unticked():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s, "La casa de papel", "show", 2)
        pid = part(s, i, "Episode 1")["id"]
        r = do(s, lambda l: lb.part_log(l, i, pid, {"minutes": 50, "passive": True}, TODAY, tick=True))   # Done with Passive ticked
        v = item(s, i)
        assert r["finished"] is False and v["done"] == 0 and v["minutes"] == 0 and v["passive"] == 50
        assert not v["started"] and v["next_name"] == "Episode 1"                        # background listening starts nothing
        assert v["parts"][0]["minutes"] == 0 and v["parts"][0]["passive"] == 50 and v["parts"][0]["sessions"][0]["passive"] is True
        x = st(s)
        assert x["totals"]["all"]["minutes"] == 0 and x["passive"]["totals"]["all"] == 50
        assert x["history"][0]["passive"] and x["history"][0]["type"] == "show" and x["history"][0]["part"] == "Episode 1"
        assert json.load(open(lb.summary_path(d, "es")))["not_started"][0]["title"] == "La casa de papel"
        assert raises(lambda: do(s, lambda l: lb.part_log(l, i, pid, {"minutes": ""}, TODAY, tick=True)), "minutes")  # passive time is not time logged
        tick(s, i, "Episode 1", 48)                                                      # watched properly later
        v = item(s, i)
        assert v["done"] == 1 and v["minutes"] == 48 and v["passive"] == 50 and v["usual"] == 48
        sid = [x for x in v["parts"][0]["sessions"] if x.get("passive")][0]["id"]
        do(s, lambda l: lb.session_edit(l, i, pid, sid, {"minutes": 40, "date": TODAY.isoformat()}, TODAY))   # changing it keeps it passive
        assert item(s, i)["passive"] == 40 and item(s, i)["minutes"] == 48
        do(s, lambda l: lb.session_delete(l, i, pid, sid))
        assert st(s)["passive"] == {"totals": None, "days": [], "note": ""}


def test_typed_passive_time_and_the_file_are_totalled_together():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_passive(d, [vid("2026-11-26", 40, "aaaaaaaaaaa"), vid("2026-11-26", 25, "bbbbbbbbbbb")])
        quick(s, "Netflix in the background", "show", 30, passive=True)
        x = st(s)["passive"]
        assert x["days"] == [{"date": "2026-11-26", "minutes": 95, "videos": 2, "tracks": 0, "logged": 1, "left_out": 0}]
        quick(s, "A video", "other", 35, passive=True, link="https://youtu.be/aaaaaaaaaaa")   # the same video, typed: counted once, as typed
        x = st(s)["passive"]
        assert x["days"] == [{"date": "2026-11-26", "minutes": 90, "videos": 1, "tracks": 0, "logged": 2, "left_out": 1}]
        open(lb.passive_path(d, "es"), "w").write("{nope")                               # a damaged file hides the file's time only
        x = st(s)["passive"]
        assert "can't be read" in x["note"] and x["totals"]["all"] == 65 and x["days"][0]["videos"] == 0


def test_milestone_steps():
    assert lb.steps_upto(260, lb.HOUR_STEPS) == [10, 25, 50, 100, 200] and lb.next_step(100, lb.HOUR_STEPS) == 200
    assert lb.next_step(0, lb.HOUR_STEPS) == 10 and lb.next_step(1200, lb.WORD_STEPS) == 1500


def test_hours_are_recorded_once_and_dated_the_day_they_were_passed():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s, "Lupin", "show", 20)
        for n in range(1, 10):
            tick(s, i, "Episode %d" % n, 60, "2026-11-%02d" % n)
        log_time(s, i, "Episode 10", 30, "2026-11-10")
        assert [m for m in st(s)["milestones"]] == []
        log_time(s, i, "Episode 10", 45, "2026-11-12")
        m = st(s)["milestones"]
        assert [(x["id"], x["date"], x["label"]) for x in m] == [("hours-10", "2026-11-12", "10 hours of Spanish")]
        assert raises(lambda: do(s, lambda l: lb.milestone_remove(l, "hours-10")), "stands")
        p = part(s, i, "Episode 10")
        do(s, lambda l: lb.session_delete(l, i, p["id"], p["sessions"][1]["id"]))
        assert [x["id"] for x in st(s)["milestones"]] == ["hours-10"]     # stays, and is not recorded twice
        log_time(s, i, "Episode 10", 45, "2026-11-20")
        assert [(x["id"], x["date"]) for x in st(s)["milestones"]] == [("hours-10", "2026-11-12")]
        newest = part(s, i, "Episode 10")["sessions"][1]["id"]
        do(s, lambda l: lb.session_delete(l, i, p["id"], newest))
        do(s, lambda l: lb.milestone_remove(l, "hours-10"))               # allowed once under 10 hours
        assert st(s)["milestones"] == []


def test_known_word_milestones_come_from_the_stats_file():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        write_stats(d, [day("2026-11-20", 99), day("2026-11-22", 260), day("2026-11-25", 240)])
        m = {x["id"]: x for x in st(s)["milestones"]}
        assert sorted(m) == ["words-100", "words-250"] and m["words-250"]["date"] == "2026-11-22"
        assert raises(lambda: do(s, lambda l: lb.milestone_remove(l, "words-100")), "can't be removed")


# ───────────── the summary file ─────────────
def test_summary_has_the_numbers_and_only_what_i_typed():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d, tmdb_key="k" * 32)
        write_stats(d, [day("2026-11-26", 120)])
        i = add(s, "Lupin", "show", 3, link="https://example.com/lupin")
        add(s, "Assimil", "course", 100)
        tick(s, i, "Episode 1", 50, "2026-11-17")
        log_time(s, i, "Episode 2", 20)
        quick(s, link="https://www.youtube.com/watch?v=abcdefghijk")
        text = open(lb.summary_path(d, "es"), encoding="utf-8").read()
        x = json.loads(text)
        assert (x["language"], x["language_name"], x["format"]) == ("es", "Spanish", 1)
        assert x["this_week"]["minutes"] == 38 and x["last_week"]["minutes"] == 50 and x["all_time"]["minutes"] == 88
        assert x["this_week"]["entries"][0] == {"date": "2026-11-26", "type": "show", "title": "Lupin", "part": "Episode 2",
                                                "minutes": 20, "note": ""}
        assert x["in_progress"] == [{"title": "Lupin", "type": "show", "parts_done": 1, "parts": 3, "minutes": 70,
                                     "next": "Episode 2", "last_day": "2026-11-26"}]
        assert x["not_started"] == [{"title": "Assimil", "type": "course", "parts": 100}]
        assert x["cards"]["known_words"] == 120 and x["next"]["words_next"] == 250 and x["streak_days"] == 1
        assert [m["label"] for m in x["milestones_all"]] == ["100 known words"] == [m["label"] for m in x["milestones_new"]]
        assert d not in text and "http" not in text and "k" * 32 not in text
        stamp = os.path.getmtime(lb.summary_path(d, "es"))
        st(s)
        assert os.path.getmtime(lb.summary_path(d, "es")) == stamp       # not rewritten when nothing changed


def test_new_milestones_are_the_ones_since_the_summary_was_last_used():
    with tempfile.TemporaryDirectory() as d:
        s = settings(d)
        i = add(s, "Lupin", "show", 1)
        tick(s, i, "Episode 1", 50)
        assert len(json.load(open(lb.summary_path(d, "es")))["milestones_new"]) == 1
        lb.mark_used(d, "es", datetime.datetime(2100, 1, 1))
        st(s)
        x = json.load(open(lb.summary_path(d, "es")))
        assert x["milestones_new"] == [] and len(x["milestones_all"]) == 1 and x["summary_last_used"].startswith("2100")
        assert x["finished_last_30_days"] == [{"title": "Lupin", "type": "show", "date": TODAY.isoformat(), "minutes": 50}]


# ───────────── lookups ─────────────
def test_youtube_links_are_recognised_and_nothing_else():
    ok = lb.youtube_id
    assert ok("https://www.youtube.com/watch?v=3_DJB6-vCT4&t=10") == "3_DJB6-vCT4" and ok("https://youtu.be/3_DJB6-vCT4") == "3_DJB6-vCT4"
    for bad in ("https://evil.example/watch?v=3_DJB6-vCT4", "file:///etc/passwd", "https://youtube.com.evil.example/watch?v=3_DJB6-vCT4",
                "https://www.youtube.com/watch?v=short", "Salvador S01E01"):
        assert ok(bad) is None


def test_youtube_link_fills_title_and_duration_and_a_failure_is_plain():
    page = '<meta property="og:title" content="Easy French 301 &amp; more"> "lengthSeconds":"1105"'
    s = settings("x")
    r = lb.lookup("https://youtu.be/3_DJB6-vCT4", s, lambda url, headers=None: page)
    assert r == {"source": "YouTube", "title": "Easy French 301 & more", "minutes": 18, "link": "https://www.youtube.com/watch?v=3_DJB6-vCT4"}

    def down(url, headers=None):
        raise ValueError(lb.LOOKUP_FAILED % "no connection: offline")
    assert raises(lambda: lb.lookup("https://youtu.be/3_DJB6-vCT4", s, down), "type the duration yourself")
    assert raises(lambda: lb.lookup("https://youtu.be/3_DJB6-vCT4", settings("x", lookups=False)), "turned off")
    assert raises(lambda: lb.lookup("just words", s), "can look up")


def fake_tmdb(calls):
    def get(url, headers=None):
        calls.append((url, headers))
        if "/search/movie" in url:
            if "nothing" in url:
                return json.dumps({"results": []})
            if "norun" in url:
                return json.dumps({"results": [{"id": 7, "title": "Lupin"}]})
            return json.dumps({"results": [{"id": 542917, "title": "Twin Murders: The Silence of the White City",
                                            "original_title": "El silencio de la ciudad blanca", "release_date": "2019-10-25"},
                                           {"id": 7, "title": "Lupin", "original_title": "Lupin", "release_date": ""}, {"title": "no id"}]})
        if url.split("?")[0].endswith("/movie/542917"):
            return json.dumps({"title": "Twin Murders: The Silence of the White City", "original_title": "El silencio de la ciudad blanca",
                               "runtime": 110, "release_date": "2019-10-25"})
        if url.split("?")[0].endswith("/movie/7"):
            return json.dumps({"title": "Lupin", "runtime": 0})
        if "/search/tv" in url:
            if "silencio" in url or "nothing" in url:
                return json.dumps({"results": []})
            return json.dumps({"results": [{"id": 96677, "name": "Lupin", "original_name": "Lupin", "first_air_date": "2021-01-08"},
                                           {"id": 31, "name": "Lupin the Third", "original_name": "ルパン三世", "first_air_date": "1971-10-24"},
                                           {"name": "no id"}]})
        if url.split("?")[0].endswith("/tv/96677"):
            return json.dumps({"name": "Lupin", "seasons": [{"season_number": 0, "episode_count": 2}, {"season_number": 2, "episode_count": 1},
                                                            {"season_number": 1, "episode_count": 2}]})
        if "/tv/96677/season/1/episode/2" in url:
            return json.dumps({"runtime": 52})
        if "/tv/96677/season/1" in url:
            return json.dumps({"season_number": 1, "episodes": [{"episode_number": 1, "name": "Chapter 1", "runtime": 47},
                                                                {"episode_number": 2, "name": "Episode 2", "runtime": None}]})
        if "/tv/96677/season/2" in url:
            return json.dumps({"season_number": 2, "episodes": [{"episode_number": 1, "name": "Chapter 6", "runtime": 43}]})
        raise ValueError(lb.LOOKUP_FAILED % "the site answered 404")
    return get


def test_episode_length_from_tmdb_and_the_key_stays_out_of_the_address_when_it_is_a_token():
    calls = []
    s = settings("x", tmdb_key="k" * 32)
    r = lb.lookup("Lupin S01E02", s, fake_tmdb(calls))
    assert r == {"source": "TMDB", "minutes": 52, "show": "Lupin"} and "api_key=" + "k" * 32 in calls[0][0]
    assert all(u.startswith("https://api.themoviedb.org/3/") for u, _ in calls)
    assert raises(lambda: lb.lookup("Lupin S01E02", settings("x")), "add a tmdb key")
    assert raises(lambda: lb.lookup("Lupin S09E09", s, fake_tmdb([])), "no S09E09")
    calls = []
    lb.lookup("Lupin 1x02", settings("x", tmdb_key="t" * 60), fake_tmdb(calls))
    assert "t" * 60 not in calls[0][0] and calls[0][1] == {"Authorization": "Bearer " + "t" * 60}


def test_a_show_is_found_with_its_episodes_season_by_season():
    s = settings("x", tmdb_key="k" * 32)
    r = lb.lookup_show("lupin", s, fake_tmdb([]))
    assert [(c["code"], c["title"], c["by"], c["also"]) for c in r["choices"][:2]] == [("96677", "Lupin", "2021", ""), ("31", "Lupin the Third", "1971", "ルパン三世")]
    r = lb.lookup_show("", s, fake_tmdb([]), code="96677")
    assert r["parts"] == ["S01E01 Chapter 1 (47 min)", "S01E02", "S02E01 Chapter 6 (43 min)"]      # specials left out, seasons in order
    assert (r["title"], r["type"], r["minutes"], r["seasons"], r["source"]) == ("Lupin", "show", 90, 2, "TMDB")
    assert lb.clean_names(r["parts"]) == r["parts"] and lb.name_minutes(r["parts"][0]) == 47
    assert raises(lambda: lb.lookup_show("lupin", settings("x")), "add a tmdb key")
    assert raises(lambda: lb.lookup_show("l", s), "name") and raises(lambda: lb.lookup_show("", s, code="../x"), "not a show")
    assert raises(lambda: lb.lookup_show("", s, fake_tmdb([]), code="5"), "404")
    assert raises(lambda: lb.lookup_show("lupin", settings("x", tmdb_key="k" * 32, lookups=False)), "turned off")


def test_lengths_written_in_a_part_name():
    f = lb.name_minutes
    assert f("3. Natanz (37 min)") == 37 and f("Intro (1 h 10 min)") == 70 and f("Chapter 2") == 0 and f("S01E01 (0 min)") == 0


def test_podcast_and_audiobook_links_are_recognised():
    assert lb.podcast_ids("https://podcasts.apple.com/fr/podcast/innerfrench/id1234567890?i=1000123456789") == ("fr", "1234567890", "1000123456789")
    assert lb.podcast_ids("https://podcasts.example.com/fr/podcast/x/id1?i=2") is None
    assert lb.audible_code("https://www.audible.fr/pd/Le-Petit-Prince/B00ABCDEFG") == ("fr", "B00ABCDEFG")
    assert lb.audible_code("https://audible.evil.example/pd/x/B00ABCDEFG") is None


# ───────────── the command line ─────────────
def run(*args, env=None):
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "logbook.py")
    return subprocess.run([sys.executable, script] + list(args), capture_output=True, text=True, env=env)


def test_command_line_summary_and_mark_used():
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, LOGBOOK_SETTINGS=os.path.join(home, "none.json"))
        r = run("--summary", "--folder", d, env=env)
        assert r.returncode == 1 and "No log found" in r.stdout
        quick(settings(d), minutes=30, today=datetime.date.today())
        quick(settings(d), minutes=20, today=datetime.date.today(), lang="fr")
        os.remove(lb.summary_path(d, "fr"))
        r = run("--summary", "--folder", d, env=env)
        assert r.returncode == 0 and "es: 30 min this week, 30 min in all" in r.stdout and "fr: 20 min this week" in r.stdout, r.stdout + r.stderr
        assert os.path.exists(lb.summary_path(d, "fr"))
        r = run("--mark-used", "--folder", d, "--lang", "es", env=env)
        assert r.returncode == 0 and "marked as used" in r.stdout and os.path.exists(lb.used_path(d, "es")) and not os.path.exists(lb.used_path(d, "fr"))
        r = run("--summary", "--folder", os.path.join(d, "missing"), env=env)
        assert r.returncode != 0 and "can't be found" in r.stderr
        open(lb.log_path(d, "es"), "w").write("{ broken")
        r = run("--summary", "--folder", d, env=env)
        assert r.returncode != 0 and "can't be read" in r.stderr and open(lb.log_path(d, "es")).read() == "{ broken"


def test_command_line_brings_an_older_log_forward():
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as home:
        lb.write_json(lb.log_path(d, "es"), OLD)
        r = run("--summary", "--folder", d, env=dict(os.environ, LOGBOOK_SETTINGS=os.path.join(home, "none.json")))
        assert r.returncode == 0, r.stdout + r.stderr
        assert json.load(open(lb.log_path(d, "es")))["format"] == 2 and os.path.exists(lb.kept_copy(d, "es"))
        assert json.load(open(lb.summary_path(d, "es")))["all_time"]["minutes"] == 474


def test_a_film_is_found_by_its_title_in_quick_log_and_in_find_show():
    calls = []
    s = settings("x", tmdb_key="k" * 32)
    r = lb.lookup("  el silencio de la   ciudad blanca ", s, fake_tmdb(calls))               # a plain title is taken for a film
    assert r == {"source": "TMDB", "minutes": 110, "type": "film", "show": "El silencio de la ciudad blanca (2019)"}
    assert all(u.startswith("https://api.themoviedb.org/3/") for u, _ in calls) and "/search/movie?" in calls[0][0]
    assert raises(lambda: lb.lookup("nothing here", s, fake_tmdb([])), "know a film")
    assert raises(lambda: lb.lookup("el silencio de la ciudad blanca", settings("x")), "add a tmdb key")
    assert raises(lambda: lb.lookup("https://example.com/film", s, fake_tmdb([])), "can look up")   # a stray link is never sent on
    assert raises(lambda: lb.lookup("x", s, fake_tmdb([])), "can look up")
    assert lb.lookup("Lupin S01E02", s, fake_tmdb([]))["minutes"] == 52                      # an episode is still an episode

    r = lb.lookup_show("el silencio de la ciudad blanca", s, fake_tmdb([]))                   # no series by that name: films only
    assert [(c["code"], c["kind"], c["title"], c["also"], c["by"]) for c in r["choices"]] == [
        ("m542917", "film", "Twin Murders: The Silence of the White City", "El silencio de la ciudad blanca", "2019"), ("m7", "film", "Lupin", "", "")]
    r = lb.lookup_show("lupin", s, fake_tmdb([]))                                             # series first, then films
    assert [c["kind"] for c in r["choices"]] == ["series", "series", "film", "film"]
    r = lb.lookup_show("", s, fake_tmdb([]), code="m542917")
    assert r == {"source": "TMDB", "type": "film", "title": "El silencio de la ciudad blanca", "parts": ["Film (110 min)"], "minutes": 110,
                 "seasons": 0, "film": True, "link": "https://www.themoviedb.org/movie/542917"}
    assert lb.clean_names(r["parts"]) == r["parts"] and lb.name_minutes(r["parts"][0]) == 110
    r = lb.lookup_show("", s, fake_tmdb([]), code="m7")                                       # no running time: still one part
    assert r["parts"] == ["Film"] and r["minutes"] == 0 and r["title"] == "Lupin"
    assert raises(lambda: lb.lookup("norun", s, fake_tmdb([])), "no running time")            # the film found has none
    assert raises(lambda: lb.lookup_show("nothing here", s, fake_tmdb([])), "show or film")
    assert raises(lambda: lb.lookup_show("", s, fake_tmdb([]), code="mm7"), "not a show")
    assert raises(lambda: lb.lookup_show("", s, fake_tmdb([]), code="m999"), "404")

    with tempfile.TemporaryDirectory() as d:                                                  # Film is a type of its own, in both places
        s = settings(d)
        assert "film" in lb.TYPES and lb.WORDS["film"] and "film" not in lb.SERIES_TYPES
        do(s, lambda l: lb.oneoff_add(l, {"title": "El silencio de la ciudad blanca", "type": "film", "minutes": 110, "date": TODAY.isoformat()}, TODAY))
        do(s, lambda l: lb.item_add(l, {"title": "Blade Runner 2049", "type": "film", "parts": ["Film (160 min)"]}))
        x = lb.state(s, "es", TODAY)
        assert x["totals"]["all"]["by_type"] == {"film": 110} and [i["type"] for i in x["items"]] == ["film"]


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
        except Exception as e:
            failed += 1
            print("FAIL %s: %r" % (name, e))
    print("%d passed, %d failed" % (len(tests) - failed, failed))
    sys.exit(1 if failed else 0)
