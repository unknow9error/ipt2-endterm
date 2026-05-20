from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from re import fullmatch
from uuid import uuid4


LEVEL_ORDER = ("easy", "medium", "hard")


@dataclass(frozen=True)
class LevelConfig:
    key: str
    label: str
    min_number: int
    max_number: int
    max_attempts: int
    score_multiplier: int

    def to_public(self) -> dict:
        return {
            "label": self.label,
            "min": self.min_number,
            "max": self.max_number,
            "max_attempts": self.max_attempts,
            "score_multiplier": self.score_multiplier,
        }


LEVELS = {
    "easy": LevelConfig("easy", "Easy", 1, 10, 5, 1),
    "medium": LevelConfig("medium", "Medium", 1, 50, 7, 2),
    "hard": LevelConfig("hard", "Hard", 1, 100, 8, 3),
}


@dataclass(frozen=True)
class Player:
    name: str

    @classmethod
    def from_input(cls, value: str) -> "Player":
        name = " ".join(value.strip().split())
        if not fullmatch(r"[A-Za-z0-9 _-]{2,30}", name):
            raise ValueError("Player name must be 2-30 characters: letters, numbers, spaces, _ or -.")
        return cls(name=name)


@dataclass
class GuessResult:
    result: str
    message: str
    duplicate_guess: bool = False


@dataclass
class Game:
    player: Player
    level_key: str
    answer: int
    game_id: str = field(default_factory=lambda: str(uuid4()))
    guesses: list[int] = field(default_factory=list)
    status: str = "playing"
    started_at: str = field(default_factory=lambda: utc_now())
    finished_at: str | None = None

    @property
    def level(self) -> LevelConfig:
        return LEVELS[self.level_key]

    @property
    def unique_guesses(self) -> set[int]:
        return set(self.guesses)

    @property
    def attempts_left(self) -> int:
        return self.level.max_attempts - len(self.guesses)

    @property
    def score(self) -> int:
        if self.status != "won":
            return 0
        return (self.attempts_left + 1) * 100 * self.level.score_multiplier

    def submit_guess(self, guess: int) -> GuessResult:
        if self.status != "playing":
            return GuessResult(
                self.status,
                "This game is already finished. Start a new game to continue.",
            )

        if guess < self.level.min_number or guess > self.level.max_number:
            raise ValueError(f"Guess must be between {self.level.min_number} and {self.level.max_number}")

        duplicate_guess = guess in self.unique_guesses
        self.guesses.append(guess)

        if guess == self.answer:
            self.status = "won"
            self.finished_at = utc_now()
            return GuessResult("correct", "Correct. You guessed the number.", duplicate_guess)

        if len(self.guesses) >= self.level.max_attempts:
            self.status = "lost"
            self.finished_at = utc_now()
            return GuessResult("lost", "No attempts left. Start a new game and try again.", duplicate_guess)

        direction = "higher" if guess < self.answer else "lower"
        result = "low" if guess < self.answer else "high"
        repeat_note = " You already tried that number." if duplicate_guess else ""
        return GuessResult(result, f"Too {result}. Try a {direction} number.{repeat_note}", duplicate_guess)

    def to_public(self, include_answer: bool = False) -> dict:
        payload = {
            "game_id": self.game_id,
            "player_name": self.player.name,
            "level": self.level_key,
            "level_label": self.level.label,
            "min": self.level.min_number,
            "max": self.level.max_number,
            "max_attempts": self.level.max_attempts,
            "attempts_used": len(self.guesses),
            "attempts_left": self.attempts_left,
            "guesses": self.guesses,
            "unique_guesses": sorted(self.unique_guesses),
            "status": self.status,
            "score": self.score,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }
        if include_answer or self.status != "playing":
            payload["answer"] = self.answer
        return payload

    def to_record(self) -> dict:
        record = self.to_public(include_answer=True)
        record["won"] = self.status == "won"
        return record

    def to_storage(self) -> dict:
        return {
            "game_id": self.game_id,
            "player_name": self.player.name,
            "level": self.level_key,
            "answer": self.answer,
            "guesses": self.guesses,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }

    @classmethod
    def from_storage(cls, data: dict) -> "Game":
        return cls(
            game_id=data["game_id"],
            player=Player.from_input(data["player_name"]),
            level_key=data["level"],
            answer=int(data["answer"]),
            guesses=[int(item) for item in data.get("guesses", [])],
            status=data.get("status", "playing"),
            started_at=data.get("started_at") or utc_now(),
            finished_at=data.get("finished_at"),
        )


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
