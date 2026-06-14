"""Voice fast path: constrained-grammar streaming ASR → deterministic intent."""

from .intent import Intent, IntentKind, match_intent
from .grammar import COMMAND_PHRASES, build_jsgf_grammar

__all__ = [
    "Intent",
    "IntentKind",
    "match_intent",
    "COMMAND_PHRASES",
    "build_jsgf_grammar",
]
