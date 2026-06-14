"""Runtime configuration for NulEdit.

Kept as a plain dataclass with env overrides so it works identically on
Windows and Linux. Latency compensation and the D-Bus bus name are the two
values most likely to be tuned per machine (see PLAN: "Latency compensation").
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(slots=True)
class Config:
    # D-Bus service exposed by the forked Kdenlive. Confirm the real name in
    # Phase 0 (plan keeps "org.kde.kdenlive.scripting" vs "org.nuldrums.kdenlive").
    dbus_service: str = "org.kde.kdenlive.scripting"
    dbus_object_path: str = "/kdenlive"

    # Frames to back-date a cut to compensate for ASR latency. Tunable constant
    # for the MVP; refine later with word-onset timestamps.
    asr_latency_frames: int = 6

    # Push-to-talk: held hotkey or USB footswitch keycode. Continuous listening
    # is opt-in and must be isolated from playback audio.
    ptt_hold_to_talk: bool = True

    # Ordinal word -> spoken-track mapping is built at runtime from tracks();
    # this only seeds the recognizer's expected vocabulary size.
    max_tracks: int = 16

    extras: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Config":
        cfg = cls()
        if v := os.environ.get("NULEDIT_DBUS_SERVICE"):
            cfg.dbus_service = v
        if v := os.environ.get("NULEDIT_ASR_LATENCY_FRAMES"):
            cfg.asr_latency_frames = int(v)
        return cfg
