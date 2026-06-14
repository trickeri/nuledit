"""Tests for the deterministic voice-intent mapping and command grammar."""
from __future__ import annotations

import pytest

from nuledit.voice import build_jsgf_grammar, match_intent
from nuledit.voice.intent import IntentKind


@pytest.mark.parametrize(
    "phrase,kind",
    [
        ("cut", IntentKind.SPLIT),
        ("split", IntentKind.SPLIT),
        ("next segment", IntentKind.NEXT_SEGMENT),
        ("previous segment", IntentKind.PREV_SEGMENT),
        ("ripple delete", IntentKind.RIPPLE_DELETE),
        ("delete", IntentKind.LIFT_DELETE),
        ("close gap", IntentKind.CLOSE_GAP),
        ("undo", IntentKind.UNDO),
        ("redo", IntentKind.REDO),
    ],
)
def test_simple_phrases(phrase: str, kind: IntentKind) -> None:
    intent = match_intent(phrase)
    assert intent is not None
    assert intent.kind is kind


def test_case_and_whitespace_insensitive() -> None:
    assert match_intent("  Ripple   Delete ").kind is IntentKind.RIPPLE_DELETE


def test_set_track() -> None:
    intent = match_intent("video track two")
    assert intent.kind is IntentKind.SET_TRACK
    assert intent.arg == ("video", 2)


def test_relative_seek_back_and_forward() -> None:
    assert match_intent("back two seconds").arg == -2
    assert match_intent("forward five seconds").arg == 5
    assert match_intent("forward one second").arg == 1


def test_unrecognised_returns_none() -> None:
    assert match_intent("make it cinematic please") is None
    assert match_intent("") is None


def test_grammar_expands_parameterised_families() -> None:
    grammar = build_jsgf_grammar()
    assert "video track two" in grammar
    assert "back ten seconds" in grammar
    assert "cut" in grammar
    # every expanded grammar phrase round-trips to a valid intent (except sink)
    for phrase in grammar:
        if phrase == "[unk]":
            continue
        if phrase in ("video track", "audio track", "back", "forward"):
            continue  # bare families aren't valid standalone utterances
        assert match_intent(phrase) is not None, phrase
