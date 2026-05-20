import pytest

from services import GameManager
from storage import JsonRepository, PostgresMirror


def fixed_answer(_minimum: int, _maximum: int) -> int:
    return 5


def make_manager(tmp_path):
    repository = JsonRepository(tmp_path)
    postgres = PostgresMirror(database_url=None)
    return GameManager(repository=repository, postgres=postgres, answer_factory=fixed_answer)


def test_player_can_win_and_appear_on_leaderboard(tmp_path):
    manager = make_manager(tmp_path)
    game = manager.start_game("Aruzhan", "easy")

    response = manager.submit_guess(game["game_id"], 5)

    assert response["status"] == "won"
    assert response["score"] == 500
    assert response["answer"] == 5
    assert manager.player_stats("Aruzhan")["wins"] == 1
    assert manager.leaderboard()[0]["player_name"] == "Aruzhan"


def test_invalid_level_is_rejected(tmp_path):
    manager = make_manager(tmp_path)

    with pytest.raises(ValueError, match="Unknown level"):
        manager.start_game("Dias", "expert")


def test_out_of_range_guess_is_rejected(tmp_path):
    manager = make_manager(tmp_path)
    game = manager.start_game("Dias", "easy")

    with pytest.raises(ValueError, match="between 1 and 10"):
        manager.submit_guess(game["game_id"], 99)


def test_repeated_guesses_are_tracked_with_a_set(tmp_path):
    manager = make_manager(tmp_path)
    game = manager.start_game("Mira", "medium")

    manager.submit_guess(game["game_id"], 3)
    response = manager.submit_guess(game["game_id"], 3)

    assert response["duplicate_guess"] is True
    assert response["unique_guesses"] == [3]
    assert response["guesses"] == [3, 3]


def test_history_is_persisted_to_json(tmp_path):
    manager = make_manager(tmp_path)
    game = manager.start_game("Mira", "easy")
    manager.submit_guess(game["game_id"], 5)

    fresh_manager = GameManager(
        repository=JsonRepository(tmp_path),
        postgres=PostgresMirror(database_url=None),
        answer_factory=fixed_answer,
    )

    history = fresh_manager.player_history("Mira")
    assert len(history) == 1
    assert history[0]["status"] == "won"
