from random import randint
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


app = FastAPI(title="Number Guessing Game API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LEVELS = {
    "easy": {"label": "Easy", "min": 1, "max": 10, "max_attempts": 5},
    "medium": {"label": "Medium", "min": 1, "max": 50, "max_attempts": 7},
    "hard": {"label": "Hard", "min": 1, "max": 100, "max_attempts": 8},
}

games = {}


class NewGameRequest(BaseModel):
    level: str = Field(default="easy")


class GuessRequest(BaseModel):
    guess: int


def public_game(game_id: str, game: dict) -> dict:
    level = LEVELS[game["level"]]
    attempts_left = level["max_attempts"] - len(game["guesses"])
    return {
        "game_id": game_id,
        "level": game["level"],
        "level_label": level["label"],
        "min": level["min"],
        "max": level["max"],
        "max_attempts": level["max_attempts"],
        "attempts_used": len(game["guesses"]),
        "attempts_left": attempts_left,
        "guesses": game["guesses"],
        "status": game["status"],
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/levels")
def get_levels() -> dict:
    return {"levels": LEVELS}


@app.post("/games")
def create_game(request: NewGameRequest) -> dict:
    if request.level not in LEVELS:
        raise HTTPException(status_code=400, detail="Unknown level")

    level = LEVELS[request.level]
    game_id = str(uuid4())
    games[game_id] = {
        "level": request.level,
        "answer": randint(level["min"], level["max"]),
        "guesses": [],
        "status": "playing",
    }

    return public_game(game_id, games[game_id])


@app.post("/games/{game_id}/guesses")
def submit_guess(game_id: str, request: GuessRequest) -> dict:
    if game_id not in games:
        raise HTTPException(status_code=404, detail="Game not found")

    game = games[game_id]
    level = LEVELS[game["level"]]

    if game["status"] != "playing":
        return {
            **public_game(game_id, game),
            "result": game["status"],
            "message": "This game is already finished. Start a new game to continue.",
            "answer": game["answer"],
        }

    if request.guess < level["min"] or request.guess > level["max"]:
        raise HTTPException(
            status_code=400,
            detail=f"Guess must be between {level['min']} and {level['max']}",
        )

    game["guesses"].append(request.guess)

    if request.guess == game["answer"]:
        game["status"] = "won"
        result = "correct"
        message = "Correct. You guessed the number."
    elif len(game["guesses"]) >= level["max_attempts"]:
        game["status"] = "lost"
        result = "lost"
        message = "No attempts left. Start a new game and try again."
    elif request.guess < game["answer"]:
        result = "low"
        message = "Too low. Try a higher number."
    else:
        result = "high"
        message = "Too high. Try a lower number."

    response = {
        **public_game(game_id, game),
        "result": result,
        "message": message,
    }

    if game["status"] != "playing":
        response["answer"] = game["answer"]

    return response
