"""File-backed response cache so completed API requests are never repeated."""
from __future__ import annotations

import hashlib
import json
import logging
import threading
from pathlib import Path

from .llm import LLMResponse

logger = logging.getLogger(__name__)


class ResponseCache:
    """Caches only responses that passed validation. The key covers model and full prompt text,
    so editing a prompt template automatically invalidates the affected entries."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._data: dict[str, dict[str, object]] = {}
        if path.exists():
            try:
                self._data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                logger.warning("Cache file %s is corrupt; starting with an empty cache.", path)

    @staticmethod
    def _key(model: str, prompt: str) -> str:
        return hashlib.sha256(f"{model}\n{prompt}".encode("utf-8")).hexdigest()

    def lookup(self, model: str, prompt: str) -> LLMResponse | None:
        with self._lock:
            entry = self._data.get(self._key(model, prompt))
        if entry is None:
            return None
        return LLMResponse(
            text=str(entry["text"]),
            input_tokens=int(entry.get("input_tokens", 0)),  # type: ignore[arg-type]
            output_tokens=int(entry.get("output_tokens", 0)),  # type: ignore[arg-type]
        )

    def store(self, model: str, prompt: str, response: LLMResponse) -> None:
        with self._lock:
            self._data[self._key(model, prompt)] = {
                "text": response.text,
                "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens,
            }
            self._flush()

    def _flush(self) -> None:
        """Write atomically so an interrupted run cannot corrupt the cache."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self._path)
