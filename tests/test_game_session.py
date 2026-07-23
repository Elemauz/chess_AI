import threading

from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.application.search_orchestrator import SearchOrchestrator
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.squares import square_from_name


def test_human_plays_white_ai_plays_black_and_state_advances():
    config = ExperimentConfig(player_color=Color.WHITE, search_depth=2)
    session = GameSession(config)
    assert session.is_human_turn()

    legal = session.legal_moves()
    e4 = next(m for m in legal if m.from_square == square_from_name("e2") and m.to_square == square_from_name("e4"))
    session.play_human_move(e4)
    assert not session.is_human_turn()

    result = session.play_ai_move()
    assert result.best_move is not None
    assert session.is_human_turn()
    assert len(session.state.move_history) == 2


def test_transposition_table_persists_across_moves_within_same_session():
    config = ExperimentConfig(player_color=Color.WHITE, search_depth=2)
    session = GameSession(config)
    legal = session.legal_moves()
    e4 = next(m for m in legal if m.from_square == square_from_name("e2") and m.to_square == square_from_name("e4"))
    session.play_human_move(e4)
    session.play_ai_move()
    entries_after_first_ai_move = len(session.search.transposition_table)

    legal2 = session.legal_moves()
    nf3 = next(m for m in legal2 if m.from_square == square_from_name("g1") and m.to_square == square_from_name("f3"))
    session.play_human_move(nf3)
    session.play_ai_move()
    entries_after_second_ai_move = len(session.search.transposition_table)

    assert entries_after_second_ai_move >= entries_after_first_ai_move


def test_search_orchestrator_runs_ai_move_in_background_thread():
    config = ExperimentConfig(player_color=Color.WHITE, search_depth=2)
    session = GameSession(config)
    legal = session.legal_moves()
    e4 = next(m for m in legal if m.from_square == square_from_name("e2") and m.to_square == square_from_name("e4"))
    session.play_human_move(e4)

    orchestrator = SearchOrchestrator(session)
    done = threading.Event()
    captured = {}

    def on_complete(result):
        captured["result"] = result
        captured["thread"] = threading.current_thread()
        done.set()

    orchestrator.request_ai_move_async(on_complete)
    assert done.wait(timeout=10)
    assert captured["result"].best_move is not None
    assert captured["thread"] is not threading.main_thread()
    assert session.is_human_turn()
