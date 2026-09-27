"""Bounded, non-executing normalization for consumer diagnostic data."""

from __future__ import annotations

import json
import math
from typing import Any


def json_line(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=True, allow_nan=False, separators=(",", ":")) + "\n"


def bounded_value(value: Any, budget: int, *, facts: bool = False) -> tuple[Any, bool]:
    """Visit at most 128 nodes, depth 8, 32 items/container, 4096 chars/string.

    Only exact built-in JSON types (plus tuples) are inspected. No user conversion,
    iteration, or mapping methods run. Whole over-budget values become {} or "".
    """
    remaining = 128
    omitted = False
    active: set[int] = set()

    def visit(item: Any, depth: int) -> Any:
        nonlocal remaining, omitted
        remaining -= 1
        if remaining < 0 or depth > 8:
            omitted = True
            return "<omitted>"
        kind = type(item)
        if item is None or kind is bool:
            return item
        if kind is int and item.bit_length() <= 128:
            return item
        if kind is float and math.isfinite(item):
            return item
        if kind is str:
            limit = min(budget, 4096)
            if len(item) > limit:
                omitted = True
            # Surrogate code points are safely escaped by ensure_ascii=True.
            return item[:limit]
        if kind not in (dict, list, tuple) or id(item) in active:
            omitted = True
            return "<omitted>"
        active.add(id(item))
        try:
            if len(item) > 32:
                omitted = True
            if kind is dict:
                result = {}
                for index, (key, val) in enumerate(item.items()):
                    if index >= 32 or remaining <= 0:
                        omitted = True
                        break
                    if type(key) is not str or len(key) > min(budget, 4096):
                        omitted = True
                        continue
                    result[key] = visit(val, depth + 1)
                return result
            result = []
            for index, val in enumerate(item):
                if index >= 32 or remaining <= 0:
                    omitted = True
                    break
                result.append(visit(val, depth + 1))
            return result
        finally:
            active.remove(id(item))

    if facts and type(value) is not dict:
        return {}, True
    if not facts and type(value) is not str:
        return "", True
    normalized = visit(value, 0)
    encoded = json.dumps(normalized, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("utf-8")
    if len(encoded) > budget:
        return ({} if facts else ""), True
    return normalized, omitted
