"""Constrained command grammar for the realtime recognizer.

Limiting the streaming recognizer (VOSK) to this phrase set gives high accuracy
and low false-accept — the realtime path prioritises latency + low false-accept
over open-vocabulary accuracy (see PLAN: "Grammar constraint").

The number words let "video track <n>" and relative seeks resolve without an
open vocabulary.
"""
from __future__ import annotations

NUMBER_WORDS: tuple[str, ...] = (
    "one", "two", "three", "four", "five",
    "six", "seven", "eight", "nine", "ten",
)

# Canonical command phrases (the MVP vocabulary from the build plan).
COMMAND_PHRASES: tuple[str, ...] = (
    "cut", "split",
    "next segment", "previous segment",
    "select",
    "delete", "ripple delete",
    "close gap",
    "play", "pause", "stop",
    "undo", "redo",
    # parameterised families (number word filled in at recognition time):
    "video track", "audio track",
    "back", "forward",  # "back two seconds"
)


def build_jsgf_grammar() -> list[str]:
    """Return the flat word/phrase list VOSK accepts as a grammar constraint.

    VOSK takes a JSON array of allowed utterances; expand the parameterised
    families against NUMBER_WORDS so the recognizer only emits valid commands.
    """
    grammar: list[str] = []
    for phrase in COMMAND_PHRASES:
        if phrase in ("video track", "audio track"):
            grammar += [f"{phrase} {n}" for n in NUMBER_WORDS]
        elif phrase in ("back", "forward"):
            grammar += [f"{phrase} {n} seconds" for n in NUMBER_WORDS]
            grammar += [f"{phrase} {n} second" for n in NUMBER_WORDS]
        else:
            grammar.append(phrase)
    grammar.append("[unk]")  # VOSK out-of-grammar sink
    return grammar
