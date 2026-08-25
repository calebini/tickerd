from __future__ import annotations

import json
from importlib.resources import files
from types import MappingProxyType
from typing import Any, Mapping


RUNTIME_CAPABILITY_ID = "tickerd.runtime-capabilities.v1"


class CapabilityError(ValueError):
    pass


def _load_descriptor() -> dict[str, Any]:
    path = files("tickerd").joinpath("contracts", "tickerd.runtime-capabilities.v1.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType({key: _freeze(value[key]) for key in sorted(value)})
    if isinstance(value, list):
        return tuple(_freeze(item) for item in value)
    return value


RUNTIME_CAPABILITY_DESCRIPTOR: Mapping[str, Any] = _freeze(_load_descriptor())


def runtime_capability_descriptor() -> Mapping[str, Any]:
    return RUNTIME_CAPABILITY_DESCRIPTOR


def require_runtime_capability(required_capability_id: str) -> Mapping[str, Any]:
    if required_capability_id != RUNTIME_CAPABILITY_ID:
        raise CapabilityError(
            f"unsupported runtime capability: required {required_capability_id!r}, "
            f"installed {RUNTIME_CAPABILITY_ID!r}"
        )
    return RUNTIME_CAPABILITY_DESCRIPTOR
