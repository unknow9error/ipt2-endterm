from __future__ import annotations

from random import randint
from typing import Callable

from models import Game, LEVELS, Player
from storage import JsonRepository, PostgresMirror


class GameManager:
    def __init__(
        self,
        repository: JsonRepository | None = None,
        postgres: PostgresMirror | None = None,
        answer_factory: Callable[[int, int], int] = randint,
    ) -> None:
        self.repository = repository or JsonRepository()
        self.postgres = postgres or PostgresMirror()
        self.answer_factory = answer_factory
        self.games: dict[str, Game] = {}
        self.load_active_games()

    def load_active_games(self) -> None:
        self.games = {}
        for item in self.repository.load_active_games():
            game = Game.from_storage(item)
            self.games[game.game_id] = game

    def start_game(self, player_name: str, level_key: str) -> dict:
        player = Player.from_input(player_name)
        if level_key not in LEVELS:
            raise ValueError("Unknown level")

        level = LEVELS[level_key]
        game = Game(player=player, level_key=level_key, answer=self.answer_factory(level.min_number, level.max_number))
        self.games[game.game_id] = game
        self._save_active_games()
        return game.to_public()

    def get_game(self, game_id: str) -> dict:
        game = self._get_game(game_id)
        return game.to_public()

    def submit_guess(self, game_id: str, guess: int) -> dict:
        game = self._get_game(game_id)
        result = game.submit_guess(guess)

        if game.status != "playing":
            record = game.to_record()
            self.repository.save_record(record)
            self.postgres.save_record(record)

        self._save_active_games()
        response = game.to_public()
        response.update(
            {
                "result": result.result,
                "message": result.message,
                "duplicate_guess": result.duplicate_guess,
            }
        )
        return response

    def leaderboard(self, limit: int = 10) -> list[dict]:
        grouped: dict[str, dict] = {}
        for record in self.repository.list_records():
            player_name = record["player_name"]
            stats = grouped.setdefault(
                player_name,
                {
                    "player_name": player_name,
                    "games": 0,
                    "wins": 0,
                    "losses": 0,
                    "total_score": 0,
                    "best_score": 0,
                    "best_attempts": None,
                },
            )
            stats["games"] += 1
            stats["total_score"] += int(record.get("score", 0))
            stats["best_score"] = max(stats["best_score"], int(record.get("score", 0)))

            if record.get("status") == "won":
                stats["wins"] += 1
                attempts = int(record.get("attempts_used", 0))
                if stats["best_attempts"] is None or attempts < stats["best_attempts"]:
                    stats["best_attempts"] = attempts
            else:
                stats["losses"] += 1

        rows = list(grouped.values())
        rows.sort(key=lambda item: (item["total_score"], item["wins"], -(item["best_attempts"] or 999)), reverse=True)
        return rows[:limit]

    def player_stats(self, player_name: str) -> dict:
        player = Player.from_input(player_name)
        records = [item for item in self.repository.list_records() if item["player_name"].lower() == player.name.lower()]
        wins = [item for item in records if item.get("status") == "won"]
        total_score = sum(int(item.get("score", 0)) for item in records)
        levels_played = {item["level"] for item in records}
        attempts = [int(item.get("attempts_used", 0)) for item in wins]
        return {
            "player_name": player.name,
            "games": len(records),
            "wins": len(wins),
            "losses": len(records) - len(wins),
            "win_rate": round((len(wins) / len(records)) * 100, 1) if records else 0,
            "total_score": total_score,
            "levels_played": sorted(levels_played),
            "best_attempts": min(attempts) if attempts else None,
            "average_attempts_on_wins": round(sum(attempts) / len(attempts), 2) if attempts else None,
        }

    def player_history(self, player_name: str, limit: int = 10) -> list[dict]:
        player = Player.from_input(player_name)
        records = [item for item in self.repository.list_records() if item["player_name"].lower() == player.name.lower()]
        records.sort(key=lambda item: item.get("finished_at") or item.get("started_at") or "", reverse=True)
        return records[:limit]

    def requirement_coverage(self) -> dict:
        return {
            "data_structures": ["list: guess/history records", "tuple: level order", "set: unique guesses", "dict: levels and active games"],
            "oop": ["Player", "Game", "LevelConfig", "GameManager", "JsonRepository", "PostgresMirror"],
            "files": ["JSON persistence in api/data/game_records.json and api/data/active_games.json"],
            "database": "PostgreSQL mirror is enabled when DATABASE_URL is set.",
            "advanced_topics": ["regular expression validation", "unit tests with pytest", "modules/packages"],
        }

    def storage_status(self) -> dict:
        return {
            "json_files": {
                "records": str(self.repository.records_path),
                "active_games": str(self.repository.active_path),
            },
            "postgres": self.postgres.status(),
        }

    def _get_game(self, game_id: str) -> Game:
        if game_id not in self.games:
            raise KeyError("Game not found")
        return self.games[game_id]

    def _save_active_games(self) -> None:
        self.repository.save_active_games([game.to_storage() for game in self.games.values()])
