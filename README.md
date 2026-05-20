# Final Project A13: Number Guessing Game with Levels

Full-stack number guessing game with a Python FastAPI backend and React web frontend. The project includes levels, players, score calculation, saved history, leaderboard, JSON persistence, optional PostgreSQL mirroring, OOP design, validation, and unit tests.

## Project Structure

```text
api/
  app.py                 FastAPI routes
  models.py              OOP domain classes: Player, Game, LevelConfig
  services.py            GameManager business logic
  storage.py             JSON repository and PostgreSQL mirror
  data/                  Runtime JSON persistence files
  tests/                 pytest unit tests
web/
  src/App.jsx            React UI
  src/styles.css         Responsive game dashboard styles
```

## Run the API

```bash
cd api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

The API runs at `http://localhost:8000`.

## Run the Web App

Open a second terminal:

```bash
cd web
npm install
npm run dev
```

The web app runs at `http://localhost:5173`.

## PostgreSQL Setup

The project always saves finished games to JSON files. PostgreSQL is optional and is enabled by setting `DATABASE_URL` before starting the API.

Example local database URL:

```bash
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/guessing_game"
uvicorn app:app --reload
```

When `DATABASE_URL` is set, finished game records are also written to a PostgreSQL table named `game_records`. The table is created automatically.

## API Endpoints

- `GET /health` checks API and storage status.
- `GET /levels` returns easy, medium, and hard level settings.
- `POST /games` starts a game. Body: `{ "player_name": "Ayan", "level": "easy" }`.
- `GET /games/{game_id}` returns current game state.
- `POST /games/{game_id}/guesses` submits a guess. Body: `{ "guess": 7 }`.
- `GET /leaderboard` returns aggregated player scores.
- `GET /players/{player_name}/stats` returns player statistics.
- `GET /players/{player_name}/history` returns saved finished games.
- `GET /requirements-coverage` lists which course requirements are covered.

## Run Tests

```bash
cd api
pytest
```

## Course Requirement Coverage

| Requirement | Implementation |
| --- | --- |
| Clean Python syntax, variables, input/output, arithmetic/comparison | FastAPI request/response code, score calculation, attempts logic |
| Conditionals, logical operators, loops | Guess validation, win/loss decisions, leaderboard aggregation loops |
| Lists, tuples, sets, dictionaries | Guess/history lists, `LEVEL_ORDER` tuple, `unique_guesses` set, level/game dictionaries |
| External files with persistent format | JSON files in `api/data/active_games.json` and `api/data/game_records.json` |
| Functions and reusable modules | Split into `app.py`, `models.py`, `services.py`, `storage.py` |
| Object-oriented programming | `Player`, `Game`, `LevelConfig`, `GameManager`, `JsonRepository`, `PostgresMirror` |
| Exception handling and validation | Pydantic request validation, HTTP errors, JSON file error handling, regex player validation |
| Advanced Python topic | Regular expressions, modules/packages, and pytest unit tests |
| Demonstrable interface | React web dashboard with levels, current game, leaderboard, history, and statistics |
| Database | PostgreSQL mirror via `DATABASE_URL` |

## Defense Notes

Main demo flow:

1. Start API and web app.
2. Enter a player name.
3. Choose easy, medium, or hard.
4. Submit guesses until win/loss.
5. Show saved history, statistics, and leaderboard.
6. Open `api/data/game_records.json` to show persistence.
7. If PostgreSQL is configured, show the `game_records` table.
