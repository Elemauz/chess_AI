#pragma once

#include <cstdint>

#include "chess_engine/types.hpp"

// Move/CastlingRights/UndoInfo replican los mismos campos que
// chess_ai_lab.domain.move.Move y chess_ai_lab.domain.board.{CastlingRights,UndoInfo},
// para que el puente Python pueda reconstruir un `domain.move.Move`/`UndoInfo` real
// sin perder ninguna informacion en la frontera.
namespace chess_engine {

struct Move {
    int from_square = -1;
    int to_square = -1;
    Color piece_color = Color::White;
    PieceType piece_type = PieceType::Pawn;
    MoveType move_type = MoveType::Normal;

    bool has_capture = false;
    Color captured_color = Color::White;
    PieceType captured_type = PieceType::Pawn;

    bool has_promotion = false;
    PieceType promotion_type = PieceType::Pawn;

    int en_passant_target = -1;  // solo valido si move_type == DoublePawnPush
};

// Replican Move.is_capture / Move.is_promotion (properties) de domain/move.py.
constexpr bool move_type_is_capture(MoveType type) {
    return type == MoveType::Capture || type == MoveType::EnPassant ||
           type == MoveType::PromotionCapture;
}

constexpr bool move_type_is_promotion(MoveType type) {
    return type == MoveType::Promotion || type == MoveType::PromotionCapture;
}

struct CastlingRights {
    bool white_kingside = true;
    bool white_queenside = true;
    bool black_kingside = true;
    bool black_queenside = true;
};

struct UndoInfo {
    Move move;

    bool has_capture = false;
    Color captured_color = Color::White;
    PieceType captured_type = PieceType::Pawn;
    int captured_square = -1;

    CastlingRights prev_castling_rights;
    int prev_en_passant_square = -1;
    int prev_halfmove_clock = 0;

    int rook_from = -1;
    int rook_to = -1;

    std::uint64_t prev_hash = 0;
};

}  // namespace chess_engine
