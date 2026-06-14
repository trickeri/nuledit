"""MCP server exposing Kdenlive editing tools to an LLM (Claude or local Qwen3).

Tool groups (PLAN Phase 5): ``transport.*``, ``edit.*``, ``timeline.*``, and
``subtitle.*`` (the subtitle group is shared with the NulCaption plugin).

This is a scaffold: it declares the intended tool surface and a ``main()`` entry
point. Wiring to the ``mcp`` SDK and the D-Bus bridge is Phase 5 work.
"""
from __future__ import annotations

# Intended tool surface, kept as data so docs/tests can assert on it before the
# server is wired up. name -> one-line description.
TOOL_SURFACE: dict[str, str] = {
    # transport.*
    "transport.play": "Start playback.",
    "transport.pause": "Pause playback.",
    "transport.seek": "Seek the playhead to an absolute frame.",
    # edit.*
    "edit.split": "Split the clip at the playhead.",
    "edit.lift_delete": "Delete the clip, leaving a gap.",
    "edit.ripple_delete": "Delete the clip and close the gap.",
    "edit.close_gap": "Remove the space at the playhead.",
    "edit.undo": "Undo the last action.",
    "edit.redo": "Redo the last undone action.",
    # timeline.*
    "timeline.tracks": "List timeline tracks.",
    "timeline.set_active_track": "Set the active track by index.",
    "timeline.clip_at": "Describe the clip at a track+frame.",
    "timeline.project_state": "Return a JSON snapshot for the agent to reason over.",
    # subtitle.* (shared with NulCaption)
    "subtitle.transcribe": "Transcribe a clip to word-level timestamps.",
    "subtitle.generate_karaoke": "Generate styled ASS karaoke from word timings.",
    "subtitle.apply": "Apply subtitles to a track or burn them in.",
}


def main() -> None:
    """Console entry point (``nuledit-mcp``).

    TODO(phase-5): build the MCP server from ``TOOL_SURFACE``, back each tool
    with a ``KdenliveBridge`` call (subtitle.* delegating to NulCaption), and
    serve over stdio.
    """
    raise SystemExit(
        "nuledit MCP server is a scaffold (Phase 5). Tool surface defined in "
        "nuledit.mcp.server.TOOL_SURFACE."
    )


if __name__ == "__main__":
    main()
