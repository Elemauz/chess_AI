#include "chess_engine/rules.hpp"

namespace chess_engine::rules {

std::vector<Move> generate_legal_moves(Board& board, Color color) {
    std::vector<Move> legal;
    for (const Move& move : board.generate_pseudo_legal_moves(color)) {
        UndoInfo undo = board.make_move(move);
        if (!board.is_in_check(color)) legal.push_back(move);
        board.unmake_move(undo);
    }
    return legal;
}

bool is_checkmate(Board& board, Color color) {
    return board.is_in_check(color) && generate_legal_moves(board, color).empty();
}

bool is_stalemate(Board& board, Color color) {
    return !board.is_in_check(color) && generate_legal_moves(board, color).empty();
}

bool is_fifty_move_draw(const Board& board) { return board.halfmove_clock() >= 100; }

bool is_threefold_repetition(const Board& board) { return board.repetition_count() >= 3; }

bool is_insufficient_material(const Board& board) {
    int non_king_count = 0;
    PieceType lone_type = PieceType::Pawn;
    for (PieceCode code : board.squares()) {
        if (piece_code_is_empty(code)) continue;
        if (piece_code_type(code) == PieceType::King) continue;
        non_king_count += 1;
        lone_type = piece_code_type(code);
    }
    if (non_king_count == 0) return true;
    if (non_king_count == 1 && (lone_type == PieceType::Knight || lone_type == PieceType::Bishop)) return true;
    return false;
}

GameResult game_result(Board& board, Color side_to_move) {
    if (is_checkmate(board, side_to_move)) {
        return side_to_move == Color::White ? GameResult::BlackWins : GameResult::WhiteWins;
    }
    if (is_stalemate(board, side_to_move)) return GameResult::DrawStalemate;
    if (is_fifty_move_draw(board)) return GameResult::DrawFiftyMove;
    if (is_threefold_repetition(board)) return GameResult::DrawThreefoldRepetition;
    if (is_insufficient_material(board)) return GameResult::DrawInsufficientMaterial;
    return GameResult::InProgress;
}

bool is_game_over(Board& board, Color side_to_move) {
    return game_result(board, side_to_move) != GameResult::InProgress;
}

}  // namespace chess_engine::rules
