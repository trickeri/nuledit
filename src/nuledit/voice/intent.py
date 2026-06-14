"""Deterministic phrase -> intent mapping (no LLM in this path).

This is the heart of the fast path: a recognised phrase becomes a typed
``Intent`` that the orchestrator turns into one bridge call. Keeping it pure and
table-driven makes it trivially testable and keeps latency near zero.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


class IntentKind(Enum):
    SPLIT = auto()
    NEXT_SEGMENT = auto()
    PREV_SEGMENT = auto()
    SET_TRACK = auto()        # arg: ("video"|"audio", index:int)
    SELECT = auto()
    LIFT_DELETE = auto()      # delete, leave gap
    RIPPLE_DELETE = auto()    # delete + close gap
    CLOSE_GAP = auto()
    PLAY = auto()
    PAUSE = auto()
    STOP = auto()
    SEEK_RELATIVE = auto()    # arg: seconds:int (negative = back)
    UNDO = auto()
    REDO = auto()


@dataclass(frozen=True, slots=True)
class Intent:
    kind: IntentKind
    arg: object | None = None


# Phrases that map 1:1 with no argument.
_SIMPLE = {
    "cut": IntentKind.SPLIT,
    "split": IntentKind.SPLIT,
    "next segment": IntentKind.NEXT_SEGMENT,
    "previous segment": IntentKind.PREV_SEGMENT,
    "select": IntentKind.SELECT,
    "delete": IntentKind.LIFT_DELETE,
    "ripple delete": IntentKind.RIPPLE_DELETE,
    "close gap": IntentKind.CLOSE_GAP,
    "play": IntentKind.PLAY,
    "pause": IntentKind.PAUSE,
    "stop": IntentKind.STOP,
    "undo": IntentKind.UNDO,
    "redo": IntentKind.REDO,
}


def match_intent(phrase: str) -> Intent | None:
    """Map a recognised phrase to an Intent, or None if unrecognised.

    Recognised phrases are lowercase, whitespace-normalised command strings as
    constrained by ``voice.grammar``.
    """
    text = " ".join(phrase.lower().split())
    if not text:
        return None

    if text in _SIMPLE:
        return Intent(_SIMPLE[text])

    parts = text.split()

    # "video track two" / "audio track three"
    if len(parts) == 3 and parts[1] == "track" and parts[0] in ("video", "audio"):
        if (idx := _NUMBER_WORDS.get(parts[2])) is not None:
            return Intent(IntentKind.SET_TRACK, (parts[0], idx))

    # "back two seconds" / "forward five second"
    if len(parts) == 3 and parts[0] in ("back", "forward") and parts[2].startswith("second"):
        if (n := _NUMBER_WORDS.get(parts[1])) is not None:
            seconds = -n if parts[0] == "back" else n
            return Intent(IntentKind.SEEK_RELATIVE, seconds)

    return None
