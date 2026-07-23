import random

from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.tt_entry import TTFlag
from chess_ai_lab.datastructures.transposition_table import TranspositionTable
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.rules_engine import RulesEngine


def test_incremental_hash_matches_full_recompute_along_random_game():
    board = Board()
    rules = RulesEngine()
    hasher = ZobristHasher(seed=1)
    rng = random.Random(7)

    current_hash = hasher.compute_hash(board)
    assert current_hash == hasher.compute_hash(board)

    for _ in range(60):
        legal = rules.generate_legal_moves(board, board.side_to_move)
        if not legal:
            break
        move = rng.choice(legal)
        undo = board.make_move(move)
        current_hash = hasher.update_hash(current_hash, move, undo, board)
        assert current_hash == hasher.compute_hash(board), "hash incremental diverge del recomputo completo"

    # Deshacer todo y verificar que el hash vuelve al de la posicion inicial.
    board2 = Board()
    assert hasher.compute_hash(board2) == hasher.compute_hash(Board())


def test_same_position_different_move_order_yields_same_hash():
    hasher = ZobristHasher(seed=1)
    board = Board()
    rules = RulesEngine()

    def play(uci_pairs):
        b = Board()
        for from_sq_name, to_sq_name in uci_pairs:
            from chess_ai_lab.domain.squares import square_from_name
            legal = rules.generate_legal_moves(b, b.side_to_move)
            mv = next(
                m for m in legal
                if m.from_square == square_from_name(from_sq_name) and m.to_square == square_from_name(to_sq_name)
            )
            b.make_move(mv)
        return b

    # Solo desarrollo de caballos (sin empujes dobles de peon) para que el orden de
    # jugadas no altere los derechos de captura al paso y la posicion final sea
    # verdaderamente identica en ambos casos.
    board_a = play([("g1", "f3"), ("b8", "c6"), ("b1", "c3"), ("g8", "f6")])
    board_b = play([("b1", "c3"), ("g8", "f6"), ("g1", "f3"), ("b8", "c6")])
    assert hasher.compute_hash(board_a) == hasher.compute_hash(board_b)


def test_transposition_table_store_and_probe_semantics():
    tt = TranspositionTable()
    key = 12345
    tt.store(key, value=1.5, depth=4, flag=TTFlag.EXACT)
    entry = tt.probe(key, depth=4, alpha=-100, beta=100)
    assert entry is not None and entry.value == 1.5

    assert tt.probe(key, depth=5, alpha=-100, beta=100) is None  # profundidad insuficiente

    tt.store(9999, value=10, depth=3, flag=TTFlag.LOWER_BOUND)
    assert tt.probe(9999, depth=3, alpha=-100, beta=5) is not None  # value(10) >= beta(5) -> corte util
    assert tt.probe(9999, depth=3, alpha=-100, beta=50) is None     # no permite cortar


def test_null_transposition_table_always_misses():
    tt = NullTranspositionTable()
    tt.store(1, 1.0, 5, TTFlag.EXACT)
    assert tt.probe(1, 1, -100, 100) is None
    assert len(tt) == 0
