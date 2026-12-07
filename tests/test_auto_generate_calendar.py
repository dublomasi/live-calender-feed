import json
import re
from pathlib import Path

import pytest
from ics import Calendar

from conftest import REPO_ROOT, run_script, write_interests


def read_ics(folder: Path) -> str:
    return (folder / "live_calendar.ics").read_text(encoding="utf-8")


# --- interests.json --------------------------------------------------------


def test_repo_interests_json_is_valid():
    data = json.loads((REPO_ROOT / "interests.json").read_text(encoding="utf-8"))
    assert isinstance(data["categories"], list)
    assert data["categories"], "categories should not be empty"
    assert all(isinstance(c, str) and c.strip() for c in data["categories"])
    assert len(set(data["categories"])) == len(data["categories"]), "duplicate categories"


def test_one_event_per_repo_category(repo_interests, workdir):
    categories = json.loads(repo_interests.read_text(encoding="utf-8"))["categories"]
    run_script()
    cal = Calendar(read_ics(workdir))
    assert len(cal.events) == len(categories)
    summaries = {e.name for e in cal.events}
    for category in categories:
        assert any(category in s for s in summaries), category


# --- valid ICS output ------------------------------------------------------


def test_output_has_calendar_envelope(workdir):
    write_interests(workdir, {"categories": ["art", "aviation"]})
    run_script()
    text = read_ics(workdir)
    lines = text.splitlines()
    assert lines[0] == "BEGIN:VCALENDAR"
    assert lines[-1] == "END:VCALENDAR"
    assert "VERSION:2.0" in lines
    assert any(l.startswith("PRODID:") for l in lines)
    assert text.count("BEGIN:VEVENT") == text.count("END:VEVENT") == 2


def test_output_parses_with_ics_library(workdir):
    write_interests(workdir, {"categories": ["art", "aviation", "comedy_uae"]})
    run_script()
    cal = Calendar(read_ics(workdir))
    events = sorted(cal.events, key=lambda e: e.begin)
    assert len(events) == 3
    for i, event in enumerate(events):
        assert event.end > event.begin
        assert (event.end - event.begin).total_seconds() == 3600
        assert event.location == "Dubai, UAE"
        if i:
            assert (event.begin - events[i - 1].begin).days == 1


def test_uids_are_unique(workdir):
    write_interests(workdir, {"categories": ["a", "b", "c", "d"]})
    run_script()
    uids = re.findall(r"^UID:(.+)$", read_ics(workdir), flags=re.M)
    assert len(uids) == 4
    assert len(set(uids)) == 4


def test_required_event_fields_present(workdir):
    write_interests(workdir, {"categories": ["meditation"]})
    run_script()
    text = read_ics(workdir)
    for field in ("UID:", "DTSTAMP:", "DTSTART:", "DTEND:", "SUMMARY:"):
        assert re.search(rf"^{field}", text, flags=re.M), field
    for stamp in re.findall(r"^(?:DTSTAMP|DTSTART|DTEND):(.+)$", text, flags=re.M):
        assert re.fullmatch(r"\d{8}T\d{6}Z", stamp), stamp


def test_non_ascii_category_round_trips(workdir):
    write_interests(workdir, {"categories": ["معارض"]})
    run_script()
    cal = Calendar(read_ics(workdir))
    (event,) = cal.events
    assert "معارض" in event.name


# --- empty and malformed input --------------------------------------------


def test_empty_categories_gives_empty_but_valid_calendar(workdir):
    write_interests(workdir, {"categories": []})
    run_script()
    text = read_ics(workdir)
    assert "BEGIN:VEVENT" not in text
    assert len(Calendar(text).events) == 0


def test_missing_interests_file_raises(workdir):
    with pytest.raises(FileNotFoundError):
        run_script()
    assert not (workdir / "live_calendar.ics").exists()


@pytest.mark.parametrize("content", ["", "{not json", "[1, 2"])
def test_malformed_json_raises_and_keeps_old_calendar(workdir, content):
    write_interests(workdir, content)
    old = "BEGIN:VCALENDAR\nEND:VCALENDAR\n"
    (workdir / "live_calendar.ics").write_text(old, encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        run_script()
    assert read_ics(workdir) == old, "existing calendar must not be overwritten"


def test_missing_categories_key_raises(workdir):
    write_interests(workdir, {"topics": ["art"]})
    with pytest.raises(KeyError):
        run_script()
    assert not (workdir / "live_calendar.ics").exists()


# --- generate_calendar.py --------------------------------------------------


def test_generate_calendar_file_is_not_python():
    """generate_calendar.py currently holds a GitHub Actions workflow, not Python.

    This test documents that so it isn't mistaken for a second generator.
    Delete it once the file is renamed or replaced.
    """
    text = (REPO_ROOT / "generate_calendar.py").read_text(encoding="utf-8")
    assert text.lstrip().startswith("name:")
    with pytest.raises(SyntaxError):
        compile(text, "generate_calendar.py", "exec")
