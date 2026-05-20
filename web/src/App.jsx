import { useEffect, useState } from 'react';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

const levelOrder = ['easy', 'medium', 'hard'];

function App() {
  const [levels, setLevels] = useState({});
  const [selectedLevel, setSelectedLevel] = useState('easy');
  const [game, setGame] = useState(null);
  const [guess, setGuess] = useState('');
  const [message, setMessage] = useState('Choose a level and start your first round.');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadLevels() {
      try {
        const response = await fetch(`${API_URL}/levels`);

        if (!response.ok) {
          throw new Error('Could not load levels.');
        }

        const data = await response.json();
        setLevels(data.levels);
      } catch (err) {
        setError('Start the Python API, then refresh this page.');
      }
    }

    loadLevels();
  }, []);

  async function startGame(level = selectedLevel) {
    setIsLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_URL}/games`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ level }),
      });

      if (!response.ok) {
        throw new Error('Could not start a new game.');
      }

      const data = await response.json();
      setSelectedLevel(level);
      setGame(data);
      setGuess('');
      setMessage(`Guess a number from ${data.min} to ${data.max}.`);
    } catch (err) {
      setError('Unable to reach the API. Check that it is running on port 8000.');
    } finally {
      setIsLoading(false);
    }
  }

  async function submitGuess(event) {
    event.preventDefault();

    if (!game || game.status !== 'playing') {
      return;
    }

    const numericGuess = Number(guess);

    if (!Number.isInteger(numericGuess)) {
      setError('Enter a whole number before guessing.');
      return;
    }

    setIsLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_URL}/games/${game.game_id}/guesses`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ guess: numericGuess }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail ?? 'Could not submit guess.');
      }

      setGame(data);
      setGuess('');
      setMessage(data.message);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  }

  const activeLevel = levels[selectedLevel];
  const isFinished = game && game.status !== 'playing';
  const progress = game ? (game.attempts_used / game.max_attempts) * 100 : 0;

  return (
    <main className="page-shell">
      <section className="hero-panel" aria-labelledby="page-title">
        <div className="eyebrow">Final Project A13</div>
        <h1 id="page-title">Number Guessing Game with Levels</h1>
        <p className="intro">
          Pick a difficulty, start a round, and use each hint to find the secret number before your attempts run out.
        </p>

        <div className="level-grid" aria-label="Difficulty levels">
          {levelOrder.map((levelKey) => {
            const level = levels[levelKey];
            const isActive = selectedLevel === levelKey;

            return (
              <button
                className={`level-card ${isActive ? 'active' : ''}`}
                key={levelKey}
                onClick={() => startGame(levelKey)}
                type="button"
                disabled={!level || isLoading}
                aria-pressed={isActive}
              >
                <span>{level?.label ?? levelKey}</span>
                <strong>{level ? `${level.min}-${level.max}` : 'Loading'}</strong>
                <small>{level ? `${level.max_attempts} attempts` : 'Please wait'}</small>
              </button>
            );
          })}
        </div>
      </section>

      <section className="game-card" aria-labelledby="game-title">
        <div className="game-header">
          <div>
            <p className="section-label">Current Round</p>
            <h2 id="game-title">{game ? game.level_label : activeLevel?.label ?? 'Easy'} Level</h2>
          </div>
          <button className="ghost-button" type="button" onClick={() => startGame()} disabled={isLoading}>
            New Game
          </button>
        </div>

        <div className={`status-box ${game?.status ?? 'idle'}`} role="status" aria-live="polite">
          <p>{message}</p>
          {isFinished && <strong>The answer was {game.answer}.</strong>}
        </div>

        {error && (
          <div className="error-box" role="alert">
            {error}
          </div>
        )}

        <form className="guess-form" onSubmit={submitGuess}>
          <label htmlFor="guess">Your guess</label>
          <div className="input-row">
            <input
              id="guess"
              inputMode="numeric"
              max={game?.max ?? activeLevel?.max ?? 10}
              min={game?.min ?? activeLevel?.min ?? 1}
              onChange={(event) => setGuess(event.target.value)}
              placeholder="Enter number"
              type="number"
              value={guess}
              disabled={!game || game.status !== 'playing' || isLoading}
            />
            <button type="submit" disabled={!game || game.status !== 'playing' || isLoading}>
              {isLoading ? 'Checking...' : 'Guess'}
            </button>
          </div>
        </form>

        <div className="attempts-panel" aria-label="Attempts progress">
          <div className="attempts-copy">
            <span>Attempts used</span>
            <strong>{game ? `${game.attempts_used}/${game.max_attempts}` : '0/0'}</strong>
          </div>
          <div className="progress-track" aria-hidden="true">
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
        </div>

        <div className="history-panel">
          <h3>Guess history</h3>
          {game?.guesses?.length ? (
            <div className="guess-list">
              {game.guesses.map((item, index) => (
                <span key={`${item}-${index}`}>{item}</span>
              ))}
            </div>
          ) : (
            <p>No guesses yet.</p>
          )}
        </div>
      </section>
    </main>
  );
}

export default App;
