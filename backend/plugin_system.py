from __future__ import annotations

import importlib.util
import inspect
import os
import sys
from pathlib import Path
from typing import Any, Type

from .contracts import PluginManifest, PluginRegistryReport

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLUGINS_DIR = PROJECT_ROOT / "plugins"


class BaseMyceliumPlugin:
    """Base class for all Economic Mycelium private plugins."""

    plugin_id: str = "base_plugin"
    plugin_name: str = "Base Plugin"
    version: str = "1.0.0"
    author: str = "Local User"
    description: str = "Base plugin template."

    def register_nodes(self) -> list[dict[str, Any]]:
        """Return custom graph nodes to inject into the macro network."""
        return []

    def register_edges(self) -> list[dict[str, Any]]:
        """Return custom graph edges connecting custom nodes to existing network nodes."""
        return []

    def fetch_custom_data(self, series_id: str) -> dict[str, Any] | None:
        """Custom data connector hook for user-defined macro series."""
        return None


class PluginManager:
    _instance: PluginManager | None = None

    def __init__(self) -> None:
        self.loaded_plugins: dict[str, BaseMyceliumPlugin] = {}
        self.discover_and_load_plugins()

    @classmethod
    def get_instance(cls) -> PluginManager:
        if cls._instance is None:
            cls._instance = PluginManager()
        return cls._instance

    def discover_and_load_plugins(self) -> None:
        self.loaded_plugins.clear()

        # Always check plugins/ directory
        if not PLUGINS_DIR.exists():
            try:
                PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass

        if PLUGINS_DIR.exists():
            for entry in os.listdir(PLUGINS_DIR):
                if entry.endswith(".py") and not entry.startswith("_"):
                    file_path = PLUGINS_DIR / entry
                    self._load_plugin_from_path(file_path)

    def _load_plugin_from_path(self, file_path: Path) -> None:
        module_name = f"mycelium_plugin_{file_path.stem}"
        try:
            spec = importlib.util.spec_from_file_location(module_name, str(file_path))
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules[module_name] = module
                spec.loader.exec_module(module)

                for name, obj in inspect.getmembers(module, inspect.isclass):
                    if (
                        obj.__name__ != "BaseMyceliumPlugin"
                        and any(base.__name__ == "BaseMyceliumPlugin" for base in inspect.getmro(obj))
                    ):
                        instance = obj()
                        if instance.plugin_id and instance.plugin_id != "base_plugin":
                            self.loaded_plugins[instance.plugin_id] = instance
        except Exception as err:
            print(f"[PluginManager] Warning: failed to load plugin {file_path.name}: {err}")

    def get_manifests(self) -> list[PluginManifest]:
        manifests: list[PluginManifest] = []
        for pid, plugin in self.loaded_plugins.items():
            nodes = plugin.register_nodes()
            edges = plugin.register_edges()
            manifests.append(
                PluginManifest(
                    plugin_id=plugin.plugin_id,
                    plugin_name=plugin.plugin_name,
                    version=plugin.version,
                    author=plugin.author,
                    description=plugin.description,
                    is_active=True,
                    custom_nodes_count=len(nodes),
                    custom_edges_count=len(edges),
                )
            )
        return manifests

    def get_all_custom_nodes(self) -> list[dict[str, Any]]:
        nodes: list[dict[str, Any]] = []
        for plugin in self.loaded_plugins.values():
            nodes.extend(plugin.register_nodes())
        return nodes

    def get_all_custom_edges(self) -> list[dict[str, Any]]:
        edges: list[dict[str, Any]] = []
        for plugin in self.loaded_plugins.values():
            edges.extend(plugin.register_edges())
        return edges


def get_plugin_registry_report() -> PluginRegistryReport:
    pm = PluginManager.get_instance()
    manifests = pm.get_manifests()
    total_nodes = sum(m.custom_nodes_count for m in manifests)
    total_edges = sum(m.custom_edges_count for m in manifests)

    return PluginRegistryReport(
        active_plugins=manifests,
        total_custom_nodes=total_nodes,
        total_custom_edges=total_edges,
    )


def reload_plugins() -> PluginRegistryReport:
    pm = PluginManager.get_instance()
    pm.discover_and_load_plugins()
    return get_plugin_registry_report()
