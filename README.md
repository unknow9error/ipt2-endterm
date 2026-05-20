# Final Project A13: Number Guessing Game with Levels

Full-stack number guessing game with a Python API backend and React web frontend.

## Project Structure

```text
api/     Python FastAPI backend
web/     React + Vite frontend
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

## API Endpoints

- `GET /health` checks API status.
- `GET /levels` returns easy, medium, and hard level settings.
- `POST /games` starts a game. Body: `{ "level": "easy" }`.
- `POST /games/{game_id}/guesses` submits a guess. Body: `{ "guess": 7 }`.
