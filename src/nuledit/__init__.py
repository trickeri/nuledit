"""NulEdit — voice-controlled and agentic editing for a forked Kdenlive.

See ``docs/PLAN.md`` for the phased build plan. Public surface is intentionally
small at the scaffold stage; submodules are imported lazily so that importing
``nuledit`` succeeds on platforms without a D-Bus runtime (e.g. Windows dev).
"""

__version__ = "0.0.1"

__all__ = ["__version__"]
