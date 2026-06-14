# NulEdit — Voice-Controlled AI Editing for Kdenlive

Drive a *live, playing* Kdenlive timeline by voice ("cut", "next segment",
"ripple delete", "close gap", "undo") with sub-perceptual latency, plus a
slower agentic/LLM path for natural-language and compound edits.

> **Status:** scaffold. Architecture is laid out; phases are stubbed. See
> [`docs/PLAN.md`](docs/PLAN.md) for the full build plan and Phase 0 research
> gate (do that before writing real logic).

Part of the Nuldrums Kdenlive toolchain:

- **[trickeri/kdenlive](https://github.com/trickeri/kdenlive)** — forked
  Kdenlive (GPL-3.0) exposing a D-Bus scripting interface.
- **NulEdit** (this repo) — voice + agent editing control (MIT).
- **[trickeri/nulcaption](https://github.com/trickeri/nulcaption)** — karaoke
  captioning (MIT). Shares the MCP `subtitle.*` tool group.

## Architecture

```
  Footswitch/PTT ──► Voice Fast Path
  + mic              streaming ASR (VOSK grammar) → deterministic intent ──┐
                                                                           ▼
  Claude / local    ┌──────────────┐   ┌─────────────────────────┐
  Qwen3-Coder ────► │  MCP Server  │──►│  D-Bus Bridge (Python)  │──► org.kde.kdenlive.scripting
  (agent path)      │  (slow path) │   │  (dbus client)          │
                    └──────────────┘   └─────────────────────────┘
                                                   │
                                          FORKED KDENLIVE
                                          Q_SCRIPTABLE + D-Bus adaptor
```

| Layer | Module | Notes |
|-------|--------|-------|
| D-Bus bridge | `nuledit.bridge` | Thin client over `org.kde.kdenlive.scripting`. Linux/D-Bus runtime. |
| Voice fast path | `nuledit.voice` | Constrained-grammar streaming ASR → deterministic intent. No LLM. |
| MCP server (agent) | `nuledit.mcp` | Tool groups `transport.* / edit.* / timeline.* / subtitle.*`. |
| Orchestrator | `nuledit.orchestrator` | PTT state, latency compensation, undo safety. |

## Platforms

Targets **Windows and Linux (Arch / RTX 4090)**. Pure-Python modules
(intent matching, MCP server, ASS helpers) run anywhere. The D-Bus bridge and
the running Kdenlive fork are Linux-side; on Windows the bridge layer is
import-guarded so the rest of the package still imports and tests run.

## Quick start (dev)

```bash
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## License

[MIT](LICENSE). The Kdenlive **fork** it controls is GPL-3.0 and lives in a
separate repo; NulEdit couples to it only over D-Bus (no GPL code linked in).
