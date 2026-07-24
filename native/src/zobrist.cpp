#include "chess_engine/zobrist.hpp"

#include <random>

namespace chess_engine {

namespace {
constexpr std::uint64_t kSeed = 20240523ULL;
}

ZobristTable::ZobristTable() {
    std::mt19937_64 rng(kSeed);
    for (int sq = 0; sq < 64; ++sq) {
        for (int color_idx = 0; color_idx < 2; ++color_idx) {
            for (int type_idx = 1; type_idx <= 6; ++type_idx) {
                piece_keys_[sq][color_idx][type_idx] = rng();
            }
        }
        en_passant_keys_[sq] = rng();
    }
    white_kingside_key_ = rng();
    white_queenside_key_ = rng();
    black_kingside_key_ = rng();
    black_queenside_key_ = rng();
    side_key_ = rng();
}

const ZobristTable& ZobristTable::instance() {
    static const ZobristTable table;
    return table;
}

std::uint64_t ZobristTable::piece_key(int square, Color color, PieceType type) const {
    int color_idx = color == Color::White ? 0 : 1;
    return piece_keys_[square][color_idx][static_cast<int>(type)];
}

std::uint64_t ZobristTable::en_passant_key(int square) const { return en_passant_keys_[square]; }

std::uint64_t ZobristTable::castling_key(const CastlingRights& rights) const {
    std::uint64_t key = 0;
    if (rights.white_kingside) key ^= white_kingside_key_;
    if (rights.white_queenside) key ^= white_queenside_key_;
    if (rights.black_kingside) key ^= black_kingside_key_;
    if (rights.black_queenside) key ^= black_queenside_key_;
    return key;
}

}  // namespace chess_engine
