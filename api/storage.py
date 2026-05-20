from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


class JsonRepository:
    def __init__(self, data_dir: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir or os.getenv("GAME_DATA_DIR") or Path(__file__).parent / "data")
        self.records_path = self.data_dir / "game_records.json"
        self.active_path = self.data_dir / "active_games.json"
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def load_active_games(self) -> list[dict[str, Any]]:
        return self._read_list(self.active_path)

    def save_active_games(self, games: list[dict[str, Any]]) -> None:
        self._write_list(self.active_path, games)

    def list_records(self) -> list[dict[str, Any]]:
        return self._read_list(self.records_path)

    def save_record(self, record: dict[str, Any]) -> None:
        records = self.list_records()
        records_by_id = {item["game_id"]: item for item in records}
        records_by_id[record["game_id"]] = record
        self._write_list(self.records_path, list(records_by_id.values()))

    def _read_list(self, path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON data in {path.name}") from exc
        except OSError as exc:
            raise ValueError(f"Could not read {path.name}") from exc

        if not isinstance(data, list):
            raise ValueError(f"{path.name} must contain a JSON list")
        return data

    def _write_list(self, path: Path, data: list[dict[str, Any]]) -> None:
        try:
            with path.open("w", encoding="utf-8") as file:
                json.dump(data, file, indent=2)
        except OSError as exc:
            raise ValueError(f"Could not write {path.name}") from exc


class PostgresMirror:
    def __init__(self, database_url: str | None = None) -> None:
        self.database_url = database_url or os.getenv("DATABASE_URL")
        self.enabled = bool(self.database_url)
        self.last_error: str | None = None

    def status(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "connected": self.enabled and self.last_error is None,
            "last_error": self.last_error,
        }

    def save_record(self, record: dict[str, Any]) -> None:
        if not self.enabled:
            return

        try:
            import psycopg

            with psycopg.connect(self.database_url) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        CREATE TABLE IF NOT EXISTS game_records (
                            game_id TEXT PRIMARY KEY,
                            player_name TEXT NOT NULL,
                            level TEXT NOT NULL,
                            status TEXT NOT NULL,
                            answer INTEGER NOT NULL,
                            guesses JSONB NOT NULL,
                            attempts_used INTEGER NOT NULL,
                            score INTEGER NOT NULL,
                            started_at TEXT NOT NULL,
                            finished_at TEXT
                        )
                        """
                    )
                    cursor.execute(
                        """
                        INSERT INTO game_records (
                            game_id, player_name, level, status, answer, guesses,
                            attempts_used, score, started_at, finished_at
                        )
                        VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s, %s)
                        ON CONFLICT (game_id) DO UPDATE SET
                            player_name = EXCLUDED.player_name,
                            level = EXCLUDED.level,
                            status = EXCLUDED.status,
                            answer = EXCLUDED.answer,
                            guesses = EXCLUDED.guesses,
                            attempts_used = EXCLUDED.attempts_used,
                            score = EXCLUDED.score,
                            started_at = EXCLUDED.started_at,
                            finished_at = EXCLUDED.finished_at
                        """,
                        (
                            record["game_id"],
                            record["player_name"],
                            record["level"],
                            record["status"],
                            record["answer"],
                            json.dumps(record["guesses"]),
                            record["attempts_used"],
                            record["score"],
                            record["started_at"],
                            record["finished_at"],
                        ),
                    )
                connection.commit()
            self.last_error = None
        except Exception as exc:  # pragma: no cover - depends on local PostgreSQL service
            self.last_error = str(exc)
