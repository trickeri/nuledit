"""D-Bus bridge to the forked Kdenlive's scripting interface."""

from .dbus_client import KdenliveBridge, BridgeUnavailable

__all__ = ["KdenliveBridge", "BridgeUnavailable"]
