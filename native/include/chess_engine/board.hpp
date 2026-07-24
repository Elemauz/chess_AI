#pragma once

#include <array>
#include <cstdint>
#include <utility>
#include <vector>

#include "chess_engine/move.hpp"
#include "chess_engine/types.hpp"

// Board: mecanica del tablero (colocacion de piezas, make/unmake, generacion de
// jugadas PSEUDO-legales, deteccion de casillas atacadas). Replica exactamente el
// comportamiento de chess_ai_lab.domain.board.Board -- incluyendo la separacion de
// responsabilidades: la legalidad completa (no dejar al propio rey en jaque) y las
// condiciones de fin de partida viven en rules.hpp, no aqui, igual que en Python
// Board no sabe nada de jaque mate/tablas.
namespace chess_engine {

class Board {
public:
    Board();  // posicion inicial estandar

    // Construye desde una posicion arbitraria (usado por el puente Python para
    // sembrar el motor nativo con el estado actual de una partida en curso).
    Board(const std::array<PieceCode, 64>& squares, Color side_to_move,
          CastlingRights castling_rights, int en_passant_square, int halfmove_clock,
          int fullmove_number);

    const std::array<PieceCode, 64>& squares() const { return squares_; }
    Color side_to_move() const { return side_to_move_; }
    const CastlingRights& castling_rights() const { return castling_rights_; }
    int en_passant_square() const { return en_passant_square_; }
    int halfmove_clock() const { return halfmove_clock_; }
    int fullmove_number() const { return fullmove_number_; }
    std::uint64_t zobrist_hash() const { return hash_; }

    PieceCode piece_at(int sq) const { return squares_[sq]; }
    int king_square(Color color) const;

    std::vector<Move> generate_pseudo_legal_moves(Color color) const;

    bool is_square_attacked(int target_square, Color by_color) const;
    bool is_in_check(Color color) const;

    UndoInfo make_move(const Move& move);
    void unmake_move(const UndoInfo& undo);

    // Cuenta cuantas veces se ha repetido la posicion ACTUAL en el historial
    // (incluyendola). Usa el hash de Zobrist como clave de repeticion (practica
    // estandar en motores; una colision de 64 bits en una partida real es
    // prácticamente imposible).
    int repetition_count() const;

private:
    std::array<PieceCode, 64> squares_{};
    Color side_to_move_ = Color::White;
    CastlingRights castling_rights_{};
    int en_passant_square_ = -1;
    int halfmove_clock_ = 0;
    int fullmove_number_ = 1;
    std::uint64_t hash_ = 0;
    std::vector<std::uint64_t> position_history_;

    void setup_initial_position();
    std::uint64_t compute_hash_from_scratch() const;

    std::vector<Move> pawn_moves(int sq, Color color) const;
    std::vector<Move> offset_moves(int sq, Color color, PieceType type,
                                    const std::vector<std::pair<int, int>>& offsets) const;
    std::vector<Move> sliding_moves(int sq, Color color, PieceType type,
                                     const std::vector<std::pair<int, int>>& directions) const;
    std::vector<Move> castling_moves(int king_sq, Color color) const;

    CastlingRights updated_castling_rights(const Move& move) const;
};

}  // namespace chess_engine
