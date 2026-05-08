from __future__ import annotations

from dataclasses import dataclass

from .config import TickerdConfig
from .types import ReconnectStrategy


class ReconnectExhausted(RuntimeError):
    pass


def compute_reconnect_delay_ms(
    strategy: ReconnectStrategy,
    base_backoff_ms: int,
    attempt_index: int,
    max_backoff_ms: int | None = None,
) -> int:
    if attempt_index <= 0:
        raise ValueError("attempt_index must be positive")
    if strategy == ReconnectStrategy.FIXED:
        return base_backoff_ms
    if strategy == ReconnectStrategy.LINEAR:
        return base_backoff_ms * attempt_index
    if strategy == ReconnectStrategy.EXPONENTIAL_CAPPED:
        if max_backoff_ms is None:
            raise ValueError("max_backoff_ms is required for exponential_capped")
        return min(base_backoff_ms * (2 ** (attempt_index - 1)), max_backoff_ms)
    raise ValueError(f"unknown reconnect strategy: {strategy}")


@dataclass
class ReconnectState:
    attempts: int = 0
    exhausted: bool = False

    def register_failure(self, config: TickerdConfig) -> int:
        if self.exhausted:
            raise ReconnectExhausted("reconnect already exhausted")
        self.attempts += 1
        if self.attempts > config.reconnect_max_attempts:
            self.exhausted = True
            raise ReconnectExhausted("reconnect attempts exhausted")
        return compute_reconnect_delay_ms(
            config.reconnect_strategy,
            config.reconnect_backoff_ms,
            self.attempts,
            config.reconnect_max_backoff_ms,
        )

    def register_success(self) -> None:
        self.attempts = 0
        self.exhausted = False
