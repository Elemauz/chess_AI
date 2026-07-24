#pragma once

#include <cstdint>

// Tipos base del motor nativo. Los valores enteros de cada enum class replican
// deliberadamente los de `chess_ai_lab.domain.enums` (Python usa Enum con auto(),
// que empieza en 1 y sigue el orden de declaracion) para que el puente Python
// pueda hacer `Color(codigo)` / `PieceType(codigo)` / `MoveType(codigo)` sin tablas
// de traduccion adicionales.
namespace chess_engine {

enum class Color : int { White = 1, Black = 2 };

inline Color opposite(Color color) {
    return color == Color::White ? Color::Black : Color::White;
}

enum class PieceType : int { Pawn = 1, Knight = 2, Bishop = 3, Rook = 4, Queen = 5, King = 6 };

enum class MoveType : int {
    Normal = 1,
    Capture = 2,
    DoublePawnPush = 3,
    EnPassant = 4,
    CastleKingside = 5,
    CastleQueenside = 6,
    Promotion = 7,
    PromotionCapture = 8,
};

enum class GameResult : int {
    InProgress = 1,
    WhiteWins = 2,
    BlackWins = 3,
    DrawStalemate = 4,
    DrawInsufficientMaterial = 5,
    DrawFiftyMove = 6,
    DrawThreefoldRepetition = 7,
};

// Una casilla se codifica como int8_t: 0 = vacia; en otro caso, sign(color)*tipo.
// Blancas -> +tipo (1..6), Negras -> -tipo (-1..-6). Es la representacion idiomatica
// en C++ (un entero por casilla) frente al frozen-dataclass `Piece` de Python, que
// existe alli porque Python no tiene un tipo valor tan barato.
using PieceCode = int8_t;
constexpr PieceCode kEmpty = 0;

constexpr PieceCode make_piece_code(Color color, PieceType type) {
    int t = static_cast<int>(type);
    return static_cast<PieceCode>(color == Color::White ? t : -t);
}

constexpr bool piece_code_is_empty(PieceCode code) { return code == kEmpty; }
constexpr Color piece_code_color(PieceCode code) { return code > 0 ? Color::White : Color::Black; }
constexpr PieceType piece_code_type(PieceCode code) {
    return static_cast<PieceType>(code > 0 ? code : -code);
}

constexpr int square_of(int file, int rank) { return rank * 8 + file; }
constexpr int file_of(int sq) { return sq % 8; }
constexpr int rank_of(int sq) { return sq / 8; }
constexpr bool in_bounds(int file, int rank) { return file >= 0 && file < 8 && rank >= 0 && rank < 8; }

// Valores relativos de pieza, identicos a PIECE_VALUES en domain/enums.py.
// Usados por la evaluacion material nativa (Fase 4).
constexpr int piece_value(PieceType type) {
    switch (type) {
        case PieceType::Pawn: return 100;
        case PieceType::Knight: return 320;
        case PieceType::Bishop: return 330;
        case PieceType::Rook: return 500;
        case PieceType::Queen: return 900;
        case PieceType::King: return 20000;
    }
    return 0;
}

}  // namespace chess_engine
