from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.instrumentation.metrics_snapshot import MetricsSnapshot
from chess_ai_lab.persistence.config_repository import ConfigRepository
from chess_ai_lab.persistence.metrics_exporter import export_to_csv, export_to_json
from chess_ai_lab.persistence.serializers import moves_to_uci, replay_uci_moves
from chess_ai_lab.persistence.session_repository import SessionRecord, SessionRepository
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.squares import square_from_name


def test_config_repository_roundtrip(tmp_path):
    repo = ConfigRepository(base_dir=tmp_path)
    original = ExperimentConfig(search_depth=5, player_color=Color.BLACK, evaluation_function_name="material")
    repo.save("mi_experimento", original)

    assert "mi_experimento" in repo.list_saved()
    loaded = repo.load("mi_experimento")
    assert loaded == original


def test_config_repository_missing_raises(tmp_path):
    repo = ConfigRepository(base_dir=tmp_path)
    try:
        repo.load("no_existe")
        assert False, "deberia haber lanzado FileNotFoundError"
    except FileNotFoundError:
        pass


def test_replay_uci_moves_reconstructs_same_position():
    state = GameState()
    legal = state.legal_moves()
    e4 = next(m for m in legal if m.from_square == square_from_name("e2") and m.to_square == square_from_name("e4"))
    state.play_move(e4)
    legal2 = state.legal_moves()
    e5 = next(m for m in legal2 if m.from_square == square_from_name("e7") and m.to_square == square_from_name("e5"))
    state.play_move(e5)

    uci_moves = moves_to_uci(state.move_history)
    replayed = replay_uci_moves(uci_moves)
    assert replayed.board.squares == state.board.squares
    assert replayed.side_to_move == state.side_to_move


def test_session_repository_roundtrip(tmp_path):
    repo = SessionRepository(base_dir=tmp_path)
    record = SessionRecord(
        label="partida_1",
        config=ExperimentConfig(),
        uci_moves=["e2e4", "e7e5"],
        result="IN_PROGRESS",
        total_elapsed_seconds=1.23,
        total_nodes_visited=456,
    )
    repo.save(record)
    loaded = repo.load("partida_1")
    assert loaded == record
    assert "partida_1" in repo.list_saved()


def test_metrics_exporter_writes_csv_and_json(tmp_path):
    snapshots = [MetricsSnapshot(nodes_visited=10), MetricsSnapshot(nodes_visited=20)]
    csv_path = tmp_path / "metrics.csv"
    json_path = tmp_path / "metrics.json"
    export_to_csv(snapshots, csv_path)
    export_to_json(snapshots, json_path)
    assert csv_path.exists() and csv_path.stat().st_size > 0
    assert json_path.exists() and json_path.stat().st_size > 0
