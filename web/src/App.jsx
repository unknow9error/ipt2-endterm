import { useEffect, useState } from 'react';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
const defaultLevelOrder = ['easy', 'medium', 'hard'];

function App() {
  const [levels, setLevels] = useState({});
  const [levelOrder, setLevelOrder] = useState(defaultLevelOrder);
  const [selectedLevel, setSelectedLevel] = useState('easy');
  const [playerName, setPlayerName] = useState(() => localStorage.getItem('playerName') ?? 'Player One');
  const [game, setGame] = useState(null);
  const [guess, setGuess] = useState('');
  const [message, setMessage] = useState('Enter your name, choose a level, and start a round.');
  const [leaderboard, setLeaderboard] = useState([]);
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadInitialData() {
      try {
        const [levelResponse, leaderboardResponse] = await Promise.all([
          fetch(`${API_URL}/levels`),
          fetch(`${API_URL}/leaderboard`),
        ]);

        if (!levelResponse.ok || !leaderboardResponse.ok) {
          throw new Error('Could not load game data.');
        }

        const levelData = await levelResponse.json();
        const leaderboardData = await leaderboardResponse.json();
        setLevels(levelData.levels);
        setLevelOrder(levelData.order ?? defaultLevelOrder);
        setLeaderboard(leaderboardData.leaderboard ?? []);
        loadPlayerDashboard(playerName);
      } catch (err) {
        setError('Start the Python API on port 8000, then refresh this page.');
      }
    }

    loadInitialData();
  }, []);

  async function loadPlayerDashboard(name = playerName) {
    const cleanName = name.trim();
    if (cleanName.length < 2) {
      return;
    }

    try {
      const encodedName = encodeURIComponent(cleanName);
      const [statsResponse, historyResponse, leaderboardResponse] = await Promise.all([
        fetch(`${API_URL}/players/${encodedName}/stats`),
        fetch(`${API_URL}/players/${encodedName}/history`),
        fetch(`${API_URL}/leaderboard`),
      ]);

      if (!statsResponse.ok || !historyResponse.ok || !leaderboardResponse.ok) {
        return;
      }

      const statsData = await statsResponse.json();
      const historyData = await historyResponse.json();
      const leaderboardData = await leaderboardResponse.json();
      setStats(statsData);
      setHistory(historyData.history ?? []);
      setLeaderboard(leaderboardData.leaderboard ?? []);
    } catch (err) {
      setError('Dashboard data could not be refreshed. Try again after the API is running.');
    }
  }

  async function startGame(level = selectedLevel) {
    const cleanName = playerName.trim();
    if (cleanName.length < 2) {
      setError('Enter a player name with at least 2 characters.');
      return;
    }

    setIsLoading(true);
    setError('');
    localStorage.setItem('playerName', cleanName);

    try {
      const response = await fetch(`${API_URL}/games`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ player_name: cleanName, level }),
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail ?? 'Could not start a new game.');
      }

      setSelectedLevel(level);
      setGame(data);
      setGuess('');
      setMessage(`Guess a number from ${data.min} to ${data.max}.`);
      loadPlayerDashboard(cleanName);
    } catch (err) {
      setError(err.message);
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

      if (data.status !== 'playing') {
        loadPlayerDashboard(data.player_name);
      }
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
        <h1 id="page-title">Number Guessing Arena</h1>
        <p className="intro">
          Pick a level, guess the secret number, and compete for the leaderboard.
        </p>

        <label className="player-field" htmlFor="player-name">
          <span>Player name</span>
          <input
            id="player-name"
            maxLength="30"
            onBlur={() => loadPlayerDashboard(playerName)}
            onChange={(event) => setPlayerName(event.target.value)}
            placeholder="Example: Ayan"
            type="text"
            value={playerName}
          />
          <small>Use 2-30 letters, numbers, spaces, _ or -.</small>
        </label>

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
                <small>{level ? `${level.max_attempts} attempts, x${level.score_multiplier} score` : 'Please wait'}</small>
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
          {isFinished && <strong>The answer was {game.answer}. Score: {game.score}.</strong>}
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
          <h3>Current guesses</h3>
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

      <section className="dashboard-panel" aria-label="Player dashboard">
        <div className="stats-grid">
          <StatCard label="Games" value={stats?.games ?? 0} />
          <StatCard label="Wins" value={stats?.wins ?? 0} />
          <StatCard label="Win rate" value={`${stats?.win_rate ?? 0}%`} />
          <StatCard label="Score" value={stats?.total_score ?? 0} />
        </div>

        <div className="data-grid">
          <div className="data-card">
            <div className="data-card-header">
              <h3>Leaderboard</h3>
              <button type="button" onClick={() => loadPlayerDashboard(playerName)}>Refresh</button>
            </div>
            {leaderboard.length ? (
              <ol className="leaderboard-list">
                {leaderboard.map((row) => (
                  <li key={row.player_name}>
                    <span>{row.player_name}</span>
                    <strong>{row.total_score} pts</strong>
                    <small>{row.wins}/{row.games} wins</small>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="empty-state">No finished games yet.</p>
            )}
          </div>

          <div className="data-card">
            <h3>Saved history</h3>
            {history.length ? (
              <div className="history-table" role="table" aria-label="Saved game history">
                {history.map((item) => (
                  <div className="history-row" role="row" key={item.game_id}>
                    <span>{item.level_label}</span>
                    <strong>{item.status}</strong>
                    <small>{item.attempts_used} attempts, {item.score} pts</small>
                  </div>
                ))}
              </div>
            ) : (
              <p className="empty-state">Finish a round to save history.</p>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="stat-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export default App;
