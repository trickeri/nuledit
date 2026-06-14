# Kdenlive Voice-Controlled AI Editing Plugin — Build Plan

**Project:** Nuldrums / NulEdit (working name)
**Target host:** Kdenlive (forked), Arch Linux, RTX 4090 / Ryzen 7950X3D / 96GB
**Goal:** Drive a *live, playing* Kdenlive timeline by voice ("cut", "next segment", "video track two", "ripple delete", "close gap", "undo") with sub-perceptual latency, plus a slower agentic/LLM path for natural-language and compound edits.
**Route:** FORK Kdenlive and add a D-Bus scripting interface. (Confirmed.)

---

## ✅ Decisions locked (updated 2026-06-15)

- **Linux-only.** This plugin drives Kdenlive over **D-Bus**, so it requires the **built Linux fork** running on the Arch/4090 box. There is no Windows path — building and running happen on Arch. Windows is not a target for NulEdit.
- **Modify Kdenlive freely.** The earlier "keep the diff tiny" guidance was for easy upstream rebases; the new direction is to **build a proper embedded experience** (scriptable interface + GUI affordances) even if the diff grows. Still keep changes on the `nuldrums` branch and rebase from `master`.
- **Sibling captioning** (NulCaption) is **Vulkan-only whisper.cpp** and already works (see its PLAN). The realtime command path here stays on **VOSK** (CPU streaming, constrained grammar) for latency — that's independent of the captioning GPU choice.
- **Done so far (pure-Python, cross-platform, tested):** deterministic intent matcher + command grammar (`nuledit.voice`). Everything touching D-Bus/Qt is Linux build work.

---

## ⚠️ PHASE 0 — PRE-FLIGHT RESEARCH (AGENT: DO THIS BEFORE WRITING CODE)

This plan references third-party prior art and version-specific facts that change frequently. **Verify all of the following and update the plan inline with findings before implementation. Do not assume any of the asserted details below are still current.**

1. **D-Ogi/kdenlive-api** (https://github.com/D-Ogi/kdenlive-api)
   - Last commit date, activity level, open issues. Is it maintained or abandoned?
   - Which Kdenlive version/branch does its patch target? Does that patch still apply to current `master`?
   - Enumerate the actual D-Bus methods it exposes (`org.kde.kdenlive.scripting`). Build the real method list — do NOT trust this plan's assumed list.
   - It claims a DaVinci-Resolve-compatible API surface. Confirm which Resolve calls are actually implemented vs. stubbed.
   - License — confirm compatibility with a GPL fork and with any eventual Nuldrums distribution.

2. **mcp-kdenlive** (d-ogi / lobehub listing)
   - Same maintenance/currency check. Does it still wrap the current kdenlive-api?
   - Tool coverage: does it expose timeline edit + subtitle ops, or only basic import/timeline-build?
   - Decide: extend this server, or write a fresh MCP server against our own bridge.

3. **Kdenlive build system & framework versions**
   - Confirm current Kdenlive is on Qt6 / KDE Frameworks 6 + CMake (it migrated; verify exact KF/Qt minimums).
   - Get a CLEAN build of unmodified upstream `master` working FIRST (gate before any fork work). Document exact dependency list for Arch.
   - Identify the `QAction`/`KActionCollection` registration points and the canonical action names for: razor/split at playhead, delete timeline clip (lift), ripple delete, remove space/close gap, undo, redo, transport play/pause, seek, track activation, next/prev edit point. These action names are the backbone of the D-Bus surface (see Phase 2).

4. **MLT version** bundled/required by current Kdenlive. Note it for the captioning plan's libass/subtitle questions.

5. **Realtime ASR backend status**
   - VOSK: current version, streaming + grammar-constraint support, model sizes/latency.
   - whisper.cpp: current streaming example (`stream`) state, VAD options, and **Vulkan backend** status on the 4090 (note: CUDA is typically faster on NVIDIA; Vulkan is the vendor-neutral choice).
   - Decision criterion: realtime command path prioritizes LATENCY + low false-accept over open-vocabulary accuracy.

**Output of Phase 0:** an updated version of this document with verified facts, a real D-Bus method inventory, and a go/no-go on reusing vs. rewriting the prior-art libs.

---

## Architecture

Five layers, two speeds:

```
                     ┌─────────────────────────────┐
  Footswitch/PTT ──► │  Voice Fast Path            │
  + mic              │  streaming ASR (VOSK grammar)│──┐
                     │  → intent match (deterministic)│  │
                     └─────────────────────────────┘  │
                                                       ▼
  Claude / local   ┌──────────────┐   ┌─────────────────────────┐
  Qwen3-Coder ───► │  MCP Server  │──►│  D-Bus Bridge (Python)  │──► org.kde.kdenlive.scripting
  (agent path)     │ (slow path)  │   │  (kdenlive-api, extended)│
                   └──────────────┘   └─────────────────────────┘
                                                       │
                                              ┌────────▼─────────┐
                                              │  FORKED KDENLIVE │
                                              │  Q_SCRIPTABLE +  │
                                              │  D-Bus adaptor   │
                                              └──────────────────┘
```

- **Layer 1 — Forked Kdenlive**: exposes a D-Bus scripting interface. Kept minimal via `triggerAction()` (below).
- **Layer 2 — D-Bus bridge (Python)**: thin client; reuse/extend kdenlive-api. Shared by both speeds.
- **Layer 3 — Voice fast path**: streaming ASR with a *constrained grammar* limited to the command vocabulary → deterministic intent → direct bridge call. No LLM in the loop. This is what makes "cut" land on the right frame.
- **Layer 4 — MCP server (agent path)**: exposes editing/transport/subtitle tools to an LLM (Claude or local Qwen3-Coder via Ollama) for natural-language and compound edits.
- **Layer 5 — Orchestrator**: owns push-to-talk state, latency compensation, mode switching, and the undo-safety guard.

---

## Why the fork stays small: `triggerAction()`

Kdenlive's GUI is action-driven (`KActionCollection` / `QAction`). Nearly every edit op the user wants ("cut", "ripple delete", "close gap", "undo") already exists as a named action that menus and shortcuts fire. So the fork's D-Bus interface is mostly:

```cpp
// org.kde.kdenlive.scripting (extend existing, or org.nuldrums.kdenlive)
Q_SCRIPTABLE bool   triggerAction(const QString &actionName);   // razor, ripple delete, close gap, undo...
Q_SCRIPTABLE void   seek(int frame);
Q_SCRIPTABLE int    playhead();                                  // current frame
Q_SCRIPTABLE void   setPlaying(bool play);
Q_SCRIPTABLE int    activeTrack();
Q_SCRIPTABLE void   setActiveTrack(int trackIndex);
Q_SCRIPTABLE QStringList tracks();
Q_SCRIPTABLE QVariantMap clipAt(int trackIndex, int frame);      // id, in, out, name
Q_SCRIPTABLE void   gotoEdit(int trackIndex, int direction);     // +1 next, -1 prev
Q_SCRIPTABLE void   selectClip(const QString &clipId);
Q_SCRIPTABLE QString projectStateJson();                         // for the agent to reason over
```

Everything destructive routes through Kdenlive's existing undo stack, so "undo" works for free. **Most effort is the ~6 state getters/navigation, not the edit ops.** Confirm the real action names in Phase 0.

---

## Command vocabulary → operation map (MVP)

| Spoken phrase            | Intent                | Mechanism                                              |
|--------------------------|-----------------------|-------------------------------------------------------|
| "cut" / "split"          | split at playhead     | `triggerAction("cut_timeline_clip")` (verify name)    |
| "next segment"           | playhead → next edit  | `gotoEdit(activeTrack, +1)`                            |
| "previous segment"       | playhead → prev edit  | `gotoEdit(activeTrack, -1)`                            |
| "video track two"        | set active track      | `setActiveTrack(idx)` (map "two" → real track index)  |
| "select"                 | select clip @ playhead| `clipAt()` → `selectClip(id)`                          |
| "delete"                 | lift (leave gap)      | `triggerAction("delete_timeline_clip")`               |
| "ripple delete"          | delete + close gap    | `triggerAction("ripple_delete")`                      |
| "close gap"              | remove space @ playhead | `triggerAction("remove_space")`                     |
| "play" / "pause" / "stop"| transport             | `setPlaying()` / `triggerAction("stop")`              |
| "back two seconds"       | relative seek         | `seek(playhead - 2*fps)`                              |
| "undo" / "redo"          | undo stack            | `triggerAction("undo")` / `triggerAction("redo")`     |

Grammar constraint: the streaming recognizer should be limited to this phrase set (JSGF-style grammar in VOSK) for high accuracy + low false-accept. Add a confirmation gate only for irreversible/expensive ops if testing shows misfires.

---

## Critical design details

- **Latency compensation.** ASR completes a few hundred ms after the word was *spoken*. Capture the playhead at speech ONSET (or back-calculate `playhead - asr_latency_frames`) so the cut lands where the user heard it, not where playback drifted to. Make the offset a tunable constant for MVP; refine with word-onset timestamps later.
- **Push-to-talk / command mode.** Default to a held hotkey or USB footswitch for the command channel. Continuous listening is opt-in and must be isolated from playback audio (separate input device / VAD gating) or it will trigger on the clip's own dialogue and your narration. This is non-negotiable for a streamer workflow.
- **Track naming.** "video track two" must map spoken ordinals to Kdenlive's internal track indices (which count audio+video, and order can be top-down). Build an explicit map from `tracks()`; don't assume.
- **Undo safety.** Every voice-destructive action is undoable via the native stack; expose "undo" as a first-class always-available command and consider a short spoken-confirm window for ripple deletes during early use.

---

## Phased build

- **Phase 0 — Research** (above). Gate: verified facts + clean upstream build.
- **Phase 1 — Fork & build.** Fork Kdenlive, reproduce clean build, set up a minimal-diff branch strategy for easy upstream rebases.
- **Phase 2 — D-Bus scripting interface.** Add the `Q_SCRIPTABLE` methods + adaptor. Test with `qdbus`/`busctl` and `gdbus` from the shell before any client code. Acceptance: can split, ripple-delete, close gap, switch track, seek, and read playhead/active track over D-Bus manually.
- **Phase 3 — Python bridge.** Reuse/extend kdenlive-api (or thin custom client). Acceptance: scripted sequence (seek → split → select → ripple delete → close gap) runs end-to-end.
- **Phase 4 — Voice fast path.** Streaming ASR + constrained grammar + deterministic intent → bridge. Footswitch/PTT. Latency compensation. Acceptance: say "cut" on a playing clip, cut lands within ±N frames (define N) of the heard position; full MVP vocabulary works hands-on.
- **Phase 5 — MCP server (agent path).** Tool groups: `transport.*`, `edit.*`, `timeline.*`, `subtitle.*` (subtitle tools shared with the captioning plugin). Wire to local Qwen3-Coder via Ollama and/or Claude. Acceptance: a natural-language compound request executes as a correct sequence of bridge calls.
- **Phase 6 — Hardening.** Expand vocabulary, false-trigger tuning, confirmation gates, persistence of user prefs, docs.

---

## Risks

- **Upstream rebase burden** — mitigated by the `triggerAction()` minimal-diff approach. Keep the fork's footprint tiny.
- **Realtime cut accuracy** — latency compensation is the main lever; validate empirically early (Phase 4 acceptance).
- **False triggers** — PTT/footswitch + grammar constraint + playback-audio isolation.
- **Prior-art staleness** — Phase 0 explicitly decides reuse vs. rewrite; don't build on an unmaintained patch without confirming it applies.
- **Action-name drift** — Kdenlive action names can change between releases; pin the Kdenlive version for the fork and re-verify on upgrade.

---

## Open decisions for Troy

1. Footswitch (hardware) vs. held-hotkey for push-to-talk?
2. Wake word ("Nully …") as an alternative to PTT, accepting added latency?
3. Local Qwen3-Coder as the agent-path brain, Claude via MCP, or both selectable?
