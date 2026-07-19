from __future__ import annotations

import json
from pathlib import Path

from .data_contracts import SourceDefinition, SourceRegistry

DEFAULT_REGISTRY_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "registry" / "sources.v1.json"
)


class SourceRegistryError(ValueError):
    pass


def load_source_registry(path: Path = DEFAULT_REGISTRY_PATH) -> SourceRegistry:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return SourceRegistry.model_validate(payload)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise SourceRegistryError(f"Could not load source registry: {exc}") from None


def find_source(
    registry: SourceRegistry,
    provider: str,
    series_id: str,
) -> SourceDefinition | None:
    return next(
        (
            source
            for source in registry.sources
            if source.enabled
            and source.provider == provider
            and source.series_id == series_id
        ),
        None,
    )


def find_source_by_id(
    registry: SourceRegistry,
    source_id: str,
) -> SourceDefinition | None:
    return next(
        (
            source
            for source in registry.sources
            if source.enabled and source.source_id == source_id
        ),
        None,
    )
