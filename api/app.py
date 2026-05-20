from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from models import LEVEL_ORDER, LEVELS
from services import GameManager


app = FastAPI(title="Number Guessing Game API")
manager = GameManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class NewGameRequest(BaseModel):
    player_name: str = Field(default="Player", min_length=2, max_length=30)
    level: str = Field(default="easy")


class GuessRequest(BaseModel):
    guess: int


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "storage": manager.storage_status()}


@app.get("/levels")
def get_levels() -> dict:
    return {
        "order": LEVEL_ORDER,
        "levels": {key: LEVELS[key].to_public() for key in LEVEL_ORDER},
    }


@app.post("/games")
def create_game(request: NewGameRequest) -> dict:
    try:
        return manager.start_game(request.player_name, request.level)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/games/{game_id}")
def get_game(game_id: str) -> dict:
    try:
        return manager.get_game(game_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc


@app.post("/games/{game_id}/guesses")
def submit_guess(game_id: str, request: GuessRequest) -> dict:
    try:
        return manager.submit_guess(game_id, request.guess)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Game not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/leaderboard")
def leaderboard(limit: int = Query(default=10, ge=1, le=50)) -> dict:
    return {"leaderboard": manager.leaderboard(limit)}


@app.get("/players/{player_name}/stats")
def player_stats(player_name: str) -> dict:
    try:
        return manager.player_stats(player_name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/players/{player_name}/history")
def player_history(player_name: str, limit: int = Query(default=10, ge=1, le=50)) -> dict:
    try:
        return {"history": manager.player_history(player_name, limit)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/requirements-coverage")
def requirements_coverage() -> dict:
    return manager.requirement_coverage()
