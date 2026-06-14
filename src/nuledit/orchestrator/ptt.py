"""Push-to-talk gating and latency compensation.

Default to held hotkey / USB footswitch for the command channel. Continuous
listening is opt-in and MUST be isolated from playback audio (separate input
device / VAD gating) or it triggers on the clip's own dialogue. Non-negotiable
for a streamer workflow (see PLAN: "Push-to-talk / command mode").
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class PushToTalk:
    """Tracks the talk gate and the playhead captured at speech onset.

    ASR completes a few hundred ms after the word was *spoken*, so we record the
    playhead at onset and apply ``asr_latency_frames`` when an edit lands, so the
    cut hits where the user heard it rather than where playback drifted to.
    """

    hold_to_talk: bool = True
    _engaged: bool = False
    _onset_frame: int | None = field(default=None, repr=False)

    @property
    def engaged(self) -> bool:
        return self._engaged

    def press(self, playhead_frame: int) -> None:
        """Footswitch/hotkey down: open the gate, snapshot the playhead."""
        self._engaged = True
        self._onset_frame = playhead_frame

    def release(self) -> None:
        """Footswitch/hotkey up: close the gate (in hold-to-talk mode)."""
        if self.hold_to_talk:
            self._engaged = False

    def compensated_frame(self, latency_frames: int, fallback_playhead: int) -> int:
        """Frame an edit should target, compensating for ASR latency."""
        base = self._onset_frame if self._onset_frame is not None else fallback_playhead
        return max(0, base - latency_frames)
