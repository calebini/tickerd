from __future__ import annotations

from .types import SafetyContext, SafetyDecision


class AllowSafetyGate:
    def evaluate(self, context: SafetyContext) -> SafetyDecision:
        return SafetyDecision.allow()
