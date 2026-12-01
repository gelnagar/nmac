"""Checks on the published pages in out/: complete documents, no leftover internal wording.
    python tests/test_site.py
"""
import re
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "out"
PAGES = [p for p in OUT.rglob("*.html") if p.name not in ("map-plan.html", "preview.html")]
# Words that belong to the workspace or the build, never to a reader-facing page.
INTERNAL = ["Opus", "your call", "on disk", "you approve", "geo/work", "PILOT.md", "rule P20", "TODO",
            "map-p22", "text-p22d", "out/pl5.json", "out/pl4-leak.json", "boh-ii-p", "boh-i-p"]


def visible(page: str) -> str:
    page = re.sub(r"data:[^\"')]+", "", page)
    return re.sub(r"<style.*?</style>", "", page, flags=re.S)


def test_complete_documents():
    for p in PAGES:
        head = p.read_text(encoding="utf-8").lstrip()[:200].lower()
        assert head.startswith("<!doctype html>"), p.name
        assert '<meta charset="utf-8">' in head, p.name


def test_no_internal_wording():
    for p in PAGES:
        text = visible(p.read_text(encoding="utf-8"))
        for w in INTERNAL:
            assert w not in text, f"{p.name}: {w!r}"


def test_board_ships_sketches_as_files():
    board = (OUT / "board.html").read_text(encoding="utf-8")
    assert "data:image" not in board
    for href in set(re.findall(r'"href":"(board/[0-9a-f]+\.(?:jpg|png))"', board)):
        assert (OUT / href).exists(), href


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} passed")
