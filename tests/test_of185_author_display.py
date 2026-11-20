"""Regression tests for OF-185 stage 1: display-only cross-platform author hints.

Pins the three counsel riders (D-063 gate, verdict 9.6/10):
  1. Curated set only - exactly 8 high-confidence people; Harsh/Harshbir NOT
     merged; the two different "Christian" people stay separate rows.
  2. Honest wording - describe_candidates names each platform + live count and
     asserts nothing about identity merging.
  3. Strictly display-only - cross_platform_note returns '' outside the curated
     set and never alters retrieval (this module has no DB-write path).
"""
import pytest

from backend.tweet_intelligence import author_display as ad


class _FakeDB:
    """Minimal db.execute().fetchone() stub returning preset counts by handle."""

    def __init__(self, x_counts=None, y_counts=None):
        self.x = x_counts or {}
        self.y = y_counts or {}

    def execute(self, sql, params):
        h = ad._norm(params[0])
        n = self.x.get(h, 0) if "FROM tweets" in sql else self.y.get(h, 0)
        return _Row((n,))


class _Row:
    def __init__(self, t):
        self._t = t

    def fetchone(self):
        return self._t


# ---- rider 1: curated set only ------------------------------------------------

def test_curated_map_is_exactly_eight_people():
    assert len(ad._CURATED_X_TO_YT) == 8
    names = sorted(ad._CURATED_X_TO_YT.values())
    assert names == sorted([
        ("mitchellkeller_", "Mitchell Keller"),
        ("coldemailchris", "Christian Plascencia"),
        ("cbwritescopy", "Christian Bonnier"),
        ("nickabraham12", "Nick Abraham"),
        ("dean_fiacco", "Dean Fiacco"),
        ("ericnowoslawski", "Eric Nowoslawski"),
        ("tayloraharen", "Taylor Haren"),
        ("codyschneiderx", "Cody Schneider"),
    ])


def test_harsh_is_never_curated():
    for h in ("harsh_biz", "harshbiz", "harsh", "harshbir"):
        assert ad.cross_platform_note(h) == ""
        assert ad.cross_platform_note(h, on_youtube=True) == ""


def test_two_christians_stay_separate():
    a = ad.cross_platform_note("coldemailchris")
    b = ad.cross_platform_note("cbwritescopy")
    assert "Christian Plascencia" in a and "Bonnier" not in a
    assert "Christian Bonnier" in b and "Plascencia" not in b


# ---- rider 2: honest wording with live counts ---------------------------------

def test_describe_candidates_names_platforms_and_live_counts():
    db = _FakeDB(x_counts={"enowoslawski": 33}, y_counts={"ericnowoslawski": 45})
    s = ad.describe_candidates(db, ["@ENowoslawski", "@ericnowoslawski"])
    assert "X @ENowoslawski (33 posts)" in s
    assert "YouTube @ericnowoslawski (45 transcripts)" in s


def test_describe_candidates_never_claims_a_merge():
    db = _FakeDB(x_counts={"enowoslawski": 33}, y_counts={"ericnowoslawski": 45})
    s = ad.describe_candidates(db, ["@ENowoslawski", "@ericnowoslawski"])
    for banned in ("merged", "same person", "identical", "combined"):
        assert banned not in s.lower()


def test_describe_candidates_empty_when_no_rows():
    db = _FakeDB()
    assert ad.describe_candidates(db, ["@nobody"]) == "@nobody (no saved rows found)"


# ---- rider 3: strictly display-only -------------------------------------------

def test_note_empty_for_unknown_handles():
    for h in ("", None, "randomperson", "claudeai", "harsh_biz"):
        assert ad.cross_platform_note(h) == ""


def test_reverse_map_defined_for_all_eight():
    assert set(ad._CURATED_YT_TO_X) == {yt for yt, _ in ad._CURATED_X_TO_YT.values()}
