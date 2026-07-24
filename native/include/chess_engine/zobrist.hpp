#pragma once

#include <array>
#include <cstdint>

#include "chess_engine/move.hpp"
#include "chess_engine/types.hpp"

// ZobristTable: singleton con las claves aleatorias de 64 bits.
//
// A diferencia de `ZobristHasher` en Python (una clase separada que Board/algoritmos
// deben pasarse explicitamente por la recursion), aqui el hash se mantiene DENTRO de
// `Board` (actualizado incrementalmente en make_move/unmake_move). Es una decision de
// diseno deliberada, no una traduccion literal: en C++, Board ya muta su estado en
// make/unmake, asi que mantener el hash como un campo mas de Board evita tener que
// pasarlo como parametro adicional en cada llamada de busqueda nativa (Fase 4).
//
// IMPORTANTE: los valores numericos del hash NO tienen por que coincidir entre esta
// tabla y la de Python (cada una usa su propio generador aleatorio). Un hash de
// Zobrist solo necesita ser consistente DENTRO de un mismo motor (para su propia
// Tabla de Transposicion); la equivalencia Python/C++ se valida comparando
// comportamiento (mismo resultado de busqueda), nunca el valor numerico del hash.
namespace chess_engine {

class ZobristTable {
public:
    static const ZobristTable& instance();

    std::uint64_t piece_key(int square, Color color, PieceType type) const;
    std::uint64_t en_passant_key(int square) const;
    std::uint64_t castling_key(const CastlingRights& rights) const;
    std::uint64_t side_key() const { return side_key_; }

private:
    ZobristTable();

    std::array<std::array<std::array<std::uint64_t, 7>, 2>, 64> piece_keys_{};
    std::array<std::uint64_t, 64> en_passant_keys_{};
    std::uint64_t white_kingside_key_ = 0;
    std::uint64_t white_queenside_key_ = 0;
    std::uint64_t black_kingside_key_ = 0;
    std::uint64_t black_queenside_key_ = 0;
    std::uint64_t side_key_ = 0;
};

}  // namespace chess_engine
