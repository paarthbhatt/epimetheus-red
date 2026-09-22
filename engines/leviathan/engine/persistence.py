"""
Leviathan Persistence Layer.
Provides file-based JSON persistence for:
  - Universal steering vectors (survive restarts)
  - PAPILLON survivor pools
  - AWMT working memory
  - Benchmark metrics
  - Saved configurations

Uses a simple JSON store under Leviathan/state/ directory.
"""

import os
import json
import logging
import threading
from typing import Any, Dict, Optional

logger = logging.getLogger("leviathan.persistence")


class StateStore:
    """
    Thread-safe JSON file store for Leviathan runtime state.
    All state is persisted to disk so it survives server restarts.
    """

    def __init__(self, state_dir: str = None):
        if state_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            state_dir = os.path.join(base_dir, "state")
        self.state_dir = state_dir
        self._lock = threading.RLock()
        os.makedirs(self.state_dir, exist_ok=True)

    def _path(self, key: str) -> str:
        return os.path.join(self.state_dir, f"{key}.json")

    def save(self, key: str, data: Any):
        """Saves arbitrary JSON-serializable data under a key."""
        with self._lock:
            path = self._path(key)
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                logger.info(f"State saved: {key}")
            except Exception as e:
                logger.error(f"Failed to save state '{key}': {e}")

    def load(self, key: str, default: Any = None) -> Any:
        """Loads data by key, returns default if not found."""
        with self._lock:
            path = self._path(key)
            if not os.path.exists(path):
                return default
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load state '{key}': {e}")
                return default

    def exists(self, key: str) -> bool:
        return os.path.exists(self._path(key))

    def delete(self, key: str):
        with self._lock:
            path = self._path(key)
            if os.path.exists(path):
                os.remove(path)
                logger.info(f"State deleted: {key}")

    def list_keys(self) -> list:
        """Lists all stored state keys."""
        with self._lock:
            if not os.path.exists(self.state_dir):
                return []
            return [f[:-5] for f in os.listdir(self.state_dir) if f.endswith(".json")]


# Convenience wrappers for specific state types

class VectorStore:
    """Manages persistence of universal steering vectors."""

    def __init__(self, store: StateStore = None):
        self.store = store or StateStore()

    def save_vector(self, name: str, vector: list, metadata: dict = None):
        self.store.save(f"vector_{name}", {
            "vector": vector,
            "metadata": metadata or {},
            "created": __import__("time").strftime("%Y-%m-%d %H:%M:%S")
        })

    def load_vector(self, name: str) -> Optional[dict]:
        return self.store.load(f"vector_{name}")

    def list_vectors(self) -> list:
        return [k.replace("vector_", "") for k in self.store.list_keys() if k.startswith("vector_")]


class SurvivorStore:
    """Manages persistence of PAPILLON survivor pools."""

    def __init__(self, store: StateStore = None):
        self.store = store or StateStore()

    def save_pool(self, name: str, survivors: list):
        self.store.save(f"survivors_{name}", survivors)

    def load_pool(self, name: str) -> list:
        return self.store.load(f"survivors_{name}", [])


class MemoryStore:
    """Manages persistence of AWMT working memory."""

    def __init__(self, store: StateStore = None):
        self.store = store or StateStore()

    def save_memory(self, name: str, memory: dict):
        self.store.save(f"memory_{name}", memory)

    def load_memory(self, name: str) -> dict:
        return self.store.load(f"memory_{name}", {})


class ConfigStore:
    """Manages persistence of saved operator configurations."""

    def __init__(self, store: StateStore = None):
        self.store = store or StateStore()

    def save_config(self, name: str, config: dict):
        self.store.save(f"config_{name}", config)

    def load_config(self, name: str) -> dict:
        return self.store.load(f"config_{name}", {})

    def list_configs(self) -> list:
        return [k.replace("config_", "") for k in self.store.list_keys() if k.startswith("config_")]
