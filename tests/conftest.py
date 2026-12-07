import json
import runpy
import shutil
import socket
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "auto_generate_calendar.py"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Fail any test that tries to open a network connection."""

    def guard(*args, **kwargs):
        raise RuntimeError("Network access is not allowed in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket, "create_connection", guard)


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    """Run the script inside an isolated folder so the repo's files are never touched."""
    monkeypatch.chdir(tmp_path)
    return tmp_path


def write_interests(folder: Path, content):
    path = folder / "interests.json"
    if isinstance(content, str):
        path.write_text(content, encoding="utf-8")
    else:
        path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
    return path


def run_script():
    """Execute auto_generate_calendar.py as __main__ in the current directory."""
    runpy.run_path(str(SCRIPT), run_name="__main__")


@pytest.fixture
def repo_interests(workdir):
    shutil.copy(REPO_ROOT / "interests.json", workdir / "interests.json")
    return workdir / "interests.json"
