"""Thin Python client over the forked Kdenlive D-Bus scripting interface.

Mirrors the ``Q_SCRIPTABLE`` surface the fork exposes (see PLAN "Why the fork
stays small: triggerAction()"). The method list here is the *assumed* surface
from the build plan — Phase 0 must replace it with the real, verified inventory
from ``org.kde.kdenlive.scripting``.

D-Bus is a Linux runtime concern; ``dbus-next`` is imported lazily so this
module imports cleanly on Windows for editing/testing the rest of the package.
"""
from __future__ import annotations

from typing import Any

from ..config import Config


class BridgeUnavailable(RuntimeError):
    """Raised when the D-Bus runtime or the Kdenlive service is not reachable."""


class KdenliveBridge:
    """Async client for ``org.kde.kdenlive.scripting``.

    All edit ops route through Kdenlive's existing undo stack, so ``undo`` works
    for free. Most real work is the state getters/navigation, not the edits.
    """

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config.from_env()
        self._proxy: Any | None = None

    async def connect(self) -> None:
        """Attach to the session bus and resolve the Kdenlive object.

        TODO(phase-3): implement with dbus-next:
            from dbus_next.aio import MessageBus
            bus = await MessageBus().connect()
            introspect service/object, build proxy, cache the interface.
        """
        try:
            import dbus_next  # noqa: F401
        except ImportError as e:  # pragma: no cover - platform dependent
            raise BridgeUnavailable(
                "dbus-next not installed / D-Bus unavailable (Linux runtime). "
                "Install the 'dbus' extra on the target machine."
            ) from e
        raise NotImplementedError("Phase 3: wire up dbus-next proxy")

    # --- edit ops (route through native undo stack) ------------------------
    async def trigger_action(self, action_name: str) -> bool:
        """razor/split, ripple delete, close gap, undo/redo, stop, ...

        Action names must be verified in Phase 0 against the pinned Kdenlive
        version; they drift between releases.
        """
        raise NotImplementedError

    # --- transport / navigation -------------------------------------------
    async def seek(self, frame: int) -> None: ...
    async def playhead(self) -> int: ...
    async def set_playing(self, play: bool) -> None: ...
    async def goto_edit(self, track_index: int, direction: int) -> None: ...

    # --- track / clip state -----------------------------------------------
    async def active_track(self) -> int: ...
    async def set_active_track(self, track_index: int) -> None: ...
    async def tracks(self) -> list[str]: ...
    async def clip_at(self, track_index: int, frame: int) -> dict[str, Any]: ...
    async def select_clip(self, clip_id: str) -> None: ...

    # --- whole-project snapshot for the agent path ------------------------
    async def project_state_json(self) -> str: ...
