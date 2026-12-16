from abc import ABC, abstractmethod
import json
import os


class IStorage(ABC):
    """Abstract storage interface so controllers do not depend directly on JSON files (SOLID: DIP)."""

    @abstractmethod
    def load_all(self) -> dict:
        pass

    @abstractmethod
    def save_all(self, data: dict) -> None:
        pass


class JsonStorage(IStorage):
    """Stores all application records locally in a single readable JSON file."""

    DEFAULT_DATA = {
        "users": [],
        "appointments": [],
        "tasks": [],
        "goals": [],
        "events": [],
        "budgets": [],
        "expenses": [],
    }

    def __init__(self, file_path: str = "paa_data.json"):
        self._file_path = file_path

    def load_all(self) -> dict:
        if not os.path.exists(self._file_path):
            return {k: list(v) for k, v in self.DEFAULT_DATA.items()}
        with open(self._file_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return {key: raw.get(key, []) for key in self.DEFAULT_DATA}

    def save_all(self, data: dict) -> None:
        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
