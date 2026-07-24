#include "chess_engine/evaluation.hpp"

namespace chess_engine {

namespace {

// Identicas a _PAWN_PST/_KNIGHT_PST/_BISHOP_PST en
// algorithms/evaluation/positional_evaluator.py (fila 0 = rango "1", igual que
// squares::square()).
constexpr int kPawnPst[64] = {
    0, 0, 0, 0, 0, 0, 0, 0,
    5, 10, 10, -20, -20, 10, 10, 5,
    5, -5, -10, 0, 0, -10, -5, 5,
    0, 0, 0, 20, 20, 0, 0, 0,
    5, 5, 10, 25, 25, 10, 5, 5,
    10, 10, 20, 30, 30, 20, 10, 10,
    50, 50, 50, 50, 50, 50, 50, 50,
    0, 0, 0, 0, 0, 0, 0, 0,
};

constexpr int kKnightPst[64] = {
    -50, -40, -30, -30, -30, -30, -40, -50,
    -40, -20, 0, 5, 5, 0, -20, -40,
    -30, 5, 10, 15, 15, 10, 5, -30,
    -30, 0, 15, 20, 20, 15, 0, -30,
    -30, 5, 15, 20, 20, 15, 5, -30,
    -30, 0, 10, 15, 15, 10, 0, -30,
    -40, -20, 0, 0, 0, 0, -20, -40,
    -50, -40, -30, -30, -30, -30, -40, -50,
};

constexpr int kBishopPst[64] = {
    -20, -10, -10, -10, -10, -10, -10, -20,
    -10, 5, 0, 0, 0, 0, 5, -10,
    -10, 10, 10, 10, 10, 10, 10, -10,
    -10, 0, 10, 10, 10, 10, 0, -10,
    -10, 5, 5, 10, 10, 5, 5, -10,
    -10, 0, 5, 10, 10, 5, 0, -10,
    -10, 0, 0, 0, 0, 0, 0, -10,
    -20, -10, -10, -10, -10, -10, -10, -20,
};

const int* pst_for(PieceType type) {
    switch (type) {
        case PieceType::Pawn: return kPawnPst;
        case PieceType::Knight: return kKnightPst;
        case PieceType::Bishop: return kBishopPst;
        default: return nullptr;
    }
}

}  // namespace

double evaluate_material(const Board& board) {
    int total = 0;
    for (PieceCode code : board.squares()) {
        if (piece_code_is_empty(code)) continue;
        int value = piece_value(piece_code_type(code));
        total += piece_code_color(code) == Color::White ? value : -value;
    }
    return static_cast<double>(total);
}

double evaluate_positional(const Board& board) {
    int total = 0;
    const auto& squares = board.squares();
    for (int sq = 0; sq < 64; ++sq) {
        PieceCode code = squares[sq];
        if (piece_code_is_empty(code)) continue;
        const int* table = pst_for(piece_code_type(code));
        if (table == nullptr) continue;
        int file = file_of(sq);
        int rank = rank_of(sq);
        int lookup_rank = piece_code_color(code) == Color::White ? rank : 7 - rank;
        int bonus = table[lookup_rank * 8 + file];
        total += piece_code_color(code) == Color::White ? bonus : -bonus;
    }
    return static_cast<double>(total);
}

double evaluate(const Board& board, Evaluator kind) {
    switch (kind) {
        case Evaluator::Material: return evaluate_material(board);
        case Evaluator::Positional: return evaluate_positional(board);
        case Evaluator::MaterialPositional: return evaluate_material(board) + evaluate_positional(board);
    }
    return 0.0;
}

}  // namespace chess_engine
