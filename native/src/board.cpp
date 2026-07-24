#include "chess_engine/board.hpp"

#include <algorithm>

#include "chess_engine/zobrist.hpp"

namespace chess_engine {

namespace {

constexpr int kWhiteKingHome = 4;
constexpr int kBlackKingHome = 60;
constexpr int kWhiteRookQueensideHome = 0;
constexpr int kWhiteRookKingsideHome = 7;
constexpr int kBlackRookQueensideHome = 56;
constexpr int kBlackRookKingsideHome = 63;

const std::vector<std::pair<int, int>> kKnightOffsets = {
    {1, 2}, {2, 1}, {2, -1}, {1, -2}, {-1, -2}, {-2, -1}, {-2, 1}, {-1, 2},
};

const std::vector<std::pair<int, int>> kKingOffsets = {
    {-1, -1}, {-1, 0}, {-1, 1}, {0, -1}, {0, 1}, {1, -1}, {1, 0}, {1, 1},
};

const std::vector<std::pair<int, int>> kBishopDirections = {
    {1, 1}, {1, -1}, {-1, 1}, {-1, -1},
};

const std::vector<std::pair<int, int>> kRookDirections = {
    {1, 0}, {-1, 0}, {0, 1}, {0, -1},
};

std::vector<std::pair<int, int>> queen_directions() {
    std::vector<std::pair<int, int>> dirs = kBishopDirections;
    dirs.insert(dirs.end(), kRookDirections.begin(), kRookDirections.end());
    return dirs;
}

}  // namespace

Board::Board() { setup_initial_position(); }

Board::Board(const std::array<PieceCode, 64>& squares, Color side_to_move,
             CastlingRights castling_rights, int en_passant_square, int halfmove_clock,
             int fullmove_number)
    : squares_(squares),
      side_to_move_(side_to_move),
      castling_rights_(castling_rights),
      en_passant_square_(en_passant_square),
      halfmove_clock_(halfmove_clock),
      fullmove_number_(fullmove_number) {
    hash_ = compute_hash_from_scratch();
    position_history_.push_back(hash_);
}

void Board::setup_initial_position() {
    squares_.fill(kEmpty);
    static const PieceType kBackRank[8] = {
        PieceType::Rook, PieceType::Knight, PieceType::Bishop, PieceType::Queen,
        PieceType::King, PieceType::Bishop, PieceType::Knight, PieceType::Rook,
    };
    for (int file = 0; file < 8; ++file) {
        squares_[square_of(file, 0)] = make_piece_code(Color::White, kBackRank[file]);
        squares_[square_of(file, 7)] = make_piece_code(Color::Black, kBackRank[file]);
        squares_[square_of(file, 1)] = make_piece_code(Color::White, PieceType::Pawn);
        squares_[square_of(file, 6)] = make_piece_code(Color::Black, PieceType::Pawn);
    }
    side_to_move_ = Color::White;
    castling_rights_ = CastlingRights{};
    en_passant_square_ = -1;
    halfmove_clock_ = 0;
    fullmove_number_ = 1;
    hash_ = compute_hash_from_scratch();
    position_history_.clear();
    position_history_.push_back(hash_);
}

std::uint64_t Board::compute_hash_from_scratch() const {
    const ZobristTable& zt = ZobristTable::instance();
    std::uint64_t h = 0;
    for (int sq = 0; sq < 64; ++sq) {
        PieceCode code = squares_[sq];
        if (!piece_code_is_empty(code)) {
            h ^= zt.piece_key(sq, piece_code_color(code), piece_code_type(code));
        }
    }
    if (side_to_move_ == Color::Black) h ^= zt.side_key();
    h ^= zt.castling_key(castling_rights_);
    if (en_passant_square_ >= 0) h ^= zt.en_passant_key(en_passant_square_);
    return h;
}

int Board::king_square(Color color) const {
    PieceCode target = make_piece_code(color, PieceType::King);
    for (int sq = 0; sq < 64; ++sq) {
        if (squares_[sq] == target) return sq;
    }
    return -1;
}

int Board::repetition_count() const {
    return static_cast<int>(std::count(position_history_.begin(), position_history_.end(), hash_));
}

bool Board::is_square_attacked(int target_square, Color by_color) const {
    int target_file = file_of(target_square);
    int target_rank = rank_of(target_square);

    int pawn_direction = by_color == Color::White ? -1 : 1;
    for (int df : {-1, 1}) {
        int f = target_file + df;
        int r = target_rank + pawn_direction;
        if (in_bounds(f, r) && squares_[square_of(f, r)] == make_piece_code(by_color, PieceType::Pawn)) {
            return true;
        }
    }

    for (const auto& [df, dr] : kKnightOffsets) {
        int f = target_file + df;
        int r = target_rank + dr;
        if (in_bounds(f, r) && squares_[square_of(f, r)] == make_piece_code(by_color, PieceType::Knight)) {
            return true;
        }
    }

    for (const auto& [df, dr] : kKingOffsets) {
        int f = target_file + df;
        int r = target_rank + dr;
        if (in_bounds(f, r) && squares_[square_of(f, r)] == make_piece_code(by_color, PieceType::King)) {
            return true;
        }
    }

    auto ray_has_attacker = [&](const std::vector<std::pair<int, int>>& directions, PieceType a, PieceType b) {
        for (const auto& [df, dr] : directions) {
            int f = target_file + df;
            int r = target_rank + dr;
            while (in_bounds(f, r)) {
                PieceCode code = squares_[square_of(f, r)];
                if (!piece_code_is_empty(code)) {
                    if (piece_code_color(code) == by_color) {
                        PieceType t = piece_code_type(code);
                        if (t == a || t == b) return true;
                    }
                    break;
                }
                f += df;
                r += dr;
            }
        }
        return false;
    };

    if (ray_has_attacker(kBishopDirections, PieceType::Bishop, PieceType::Queen)) return true;
    if (ray_has_attacker(kRookDirections, PieceType::Rook, PieceType::Queen)) return true;
    return false;
}

bool Board::is_in_check(Color color) const {
    int king_sq = king_square(color);
    if (king_sq < 0) return false;
    return is_square_attacked(king_sq, opposite(color));
}

std::vector<Move> Board::offset_moves(int sq, Color color, PieceType type,
                                       const std::vector<std::pair<int, int>>& offsets) const {
    std::vector<Move> moves;
    int file = file_of(sq);
    int rank = rank_of(sq);
    for (const auto& [df, dr] : offsets) {
        int f = file + df;
        int r = rank + dr;
        if (!in_bounds(f, r)) continue;
        int target = square_of(f, r);
        PieceCode occupant = squares_[target];
        Move m;
        m.from_square = sq;
        m.to_square = target;
        m.piece_color = color;
        m.piece_type = type;
        if (piece_code_is_empty(occupant)) {
            m.move_type = MoveType::Normal;
            moves.push_back(m);
        } else if (piece_code_color(occupant) != color) {
            m.move_type = MoveType::Capture;
            m.has_capture = true;
            m.captured_color = piece_code_color(occupant);
            m.captured_type = piece_code_type(occupant);
            moves.push_back(m);
        }
    }
    return moves;
}

std::vector<Move> Board::sliding_moves(int sq, Color color, PieceType type,
                                        const std::vector<std::pair<int, int>>& directions) const {
    std::vector<Move> moves;
    int file = file_of(sq);
    int rank = rank_of(sq);
    for (const auto& [df, dr] : directions) {
        int f = file + df;
        int r = rank + dr;
        while (in_bounds(f, r)) {
            int target = square_of(f, r);
            PieceCode occupant = squares_[target];
            Move m;
            m.from_square = sq;
            m.to_square = target;
            m.piece_color = color;
            m.piece_type = type;
            if (piece_code_is_empty(occupant)) {
                m.move_type = MoveType::Normal;
                moves.push_back(m);
            } else {
                if (piece_code_color(occupant) != color) {
                    m.move_type = MoveType::Capture;
                    m.has_capture = true;
                    m.captured_color = piece_code_color(occupant);
                    m.captured_type = piece_code_type(occupant);
                    moves.push_back(m);
                }
                break;
            }
            f += df;
            r += dr;
        }
    }
    return moves;
}

std::vector<Move> Board::pawn_moves(int sq, Color color) const {
    std::vector<Move> moves;
    int direction = color == Color::White ? 1 : -1;
    int start_rank = color == Color::White ? 1 : 6;
    int promotion_rank = color == Color::White ? 7 : 0;
    int file = file_of(sq);
    int rank = rank_of(sq);

    auto push_advance_or_promotion = [&](int target, int target_rank) {
        if (target_rank == promotion_rank) {
            for (PieceType promo : {PieceType::Queen, PieceType::Rook, PieceType::Bishop, PieceType::Knight}) {
                Move m;
                m.from_square = sq;
                m.to_square = target;
                m.piece_color = color;
                m.piece_type = PieceType::Pawn;
                m.move_type = MoveType::Promotion;
                m.has_promotion = true;
                m.promotion_type = promo;
                moves.push_back(m);
            }
        } else {
            Move m;
            m.from_square = sq;
            m.to_square = target;
            m.piece_color = color;
            m.piece_type = PieceType::Pawn;
            m.move_type = MoveType::Normal;
            moves.push_back(m);
        }
    };

    int one_step_rank = rank + direction;
    if (in_bounds(file, one_step_rank) && piece_code_is_empty(squares_[square_of(file, one_step_rank)])) {
        int target = square_of(file, one_step_rank);
        push_advance_or_promotion(target, one_step_rank);

        int two_step_rank = rank + 2 * direction;
        if (rank == start_rank && piece_code_is_empty(squares_[square_of(file, two_step_rank)])) {
            Move m;
            m.from_square = sq;
            m.to_square = square_of(file, two_step_rank);
            m.piece_color = color;
            m.piece_type = PieceType::Pawn;
            m.move_type = MoveType::DoublePawnPush;
            m.en_passant_target = square_of(file, rank + direction);
            moves.push_back(m);
        }
    }

    for (int df : {-1, 1}) {
        int f = file + df;
        int r = rank + direction;
        if (!in_bounds(f, r)) continue;
        int target = square_of(f, r);
        PieceCode occupant = squares_[target];
        if (!piece_code_is_empty(occupant) && piece_code_color(occupant) != color) {
            if (r == promotion_rank) {
                for (PieceType promo : {PieceType::Queen, PieceType::Rook, PieceType::Bishop, PieceType::Knight}) {
                    Move m;
                    m.from_square = sq;
                    m.to_square = target;
                    m.piece_color = color;
                    m.piece_type = PieceType::Pawn;
                    m.move_type = MoveType::PromotionCapture;
                    m.has_capture = true;
                    m.captured_color = piece_code_color(occupant);
                    m.captured_type = piece_code_type(occupant);
                    m.has_promotion = true;
                    m.promotion_type = promo;
                    moves.push_back(m);
                }
            } else {
                Move m;
                m.from_square = sq;
                m.to_square = target;
                m.piece_color = color;
                m.piece_type = PieceType::Pawn;
                m.move_type = MoveType::Capture;
                m.has_capture = true;
                m.captured_color = piece_code_color(occupant);
                m.captured_type = piece_code_type(occupant);
                moves.push_back(m);
            }
        } else if (target == en_passant_square_) {
            Move m;
            m.from_square = sq;
            m.to_square = target;
            m.piece_color = color;
            m.piece_type = PieceType::Pawn;
            m.move_type = MoveType::EnPassant;  // captured_* se resuelve en make_move
            moves.push_back(m);
        }
    }
    return moves;
}

std::vector<Move> Board::castling_moves(int king_sq, Color color) const {
    std::vector<Move> moves;
    Color opponent = opposite(color);
    int rank = rank_of(king_sq);
    if (is_square_attacked(king_sq, opponent)) return moves;

    bool kingside_right =
        color == Color::White ? castling_rights_.white_kingside : castling_rights_.black_kingside;
    bool queenside_right =
        color == Color::White ? castling_rights_.white_queenside : castling_rights_.black_queenside;

    if (kingside_right) {
        int f_sq = square_of(5, rank);
        int g_sq = square_of(6, rank);
        int h_sq = square_of(7, rank);
        if (piece_code_is_empty(squares_[f_sq]) && piece_code_is_empty(squares_[g_sq]) &&
            squares_[h_sq] == make_piece_code(color, PieceType::Rook) &&
            !is_square_attacked(f_sq, opponent) && !is_square_attacked(g_sq, opponent)) {
            Move m;
            m.from_square = king_sq;
            m.to_square = g_sq;
            m.piece_color = color;
            m.piece_type = PieceType::King;
            m.move_type = MoveType::CastleKingside;
            moves.push_back(m);
        }
    }

    if (queenside_right) {
        int d_sq = square_of(3, rank);
        int c_sq = square_of(2, rank);
        int b_sq = square_of(1, rank);
        int a_sq = square_of(0, rank);
        if (piece_code_is_empty(squares_[d_sq]) && piece_code_is_empty(squares_[c_sq]) &&
            piece_code_is_empty(squares_[b_sq]) && squares_[a_sq] == make_piece_code(color, PieceType::Rook) &&
            !is_square_attacked(d_sq, opponent) && !is_square_attacked(c_sq, opponent)) {
            Move m;
            m.from_square = king_sq;
            m.to_square = c_sq;
            m.piece_color = color;
            m.piece_type = PieceType::King;
            m.move_type = MoveType::CastleQueenside;
            moves.push_back(m);
        }
    }
    return moves;
}

std::vector<Move> Board::generate_pseudo_legal_moves(Color color) const {
    std::vector<Move> moves;
    static const std::vector<std::pair<int, int>> kQueenDirections = queen_directions();
    for (int sq = 0; sq < 64; ++sq) {
        PieceCode code = squares_[sq];
        if (piece_code_is_empty(code) || piece_code_color(code) != color) continue;
        PieceType type = piece_code_type(code);
        std::vector<Move> generated;
        switch (type) {
            case PieceType::Pawn:
                generated = pawn_moves(sq, color);
                break;
            case PieceType::Knight:
                generated = offset_moves(sq, color, type, kKnightOffsets);
                break;
            case PieceType::King: {
                generated = offset_moves(sq, color, type, kKingOffsets);
                auto castles = castling_moves(sq, color);
                generated.insert(generated.end(), castles.begin(), castles.end());
                break;
            }
            case PieceType::Bishop:
                generated = sliding_moves(sq, color, type, kBishopDirections);
                break;
            case PieceType::Rook:
                generated = sliding_moves(sq, color, type, kRookDirections);
                break;
            case PieceType::Queen:
                generated = sliding_moves(sq, color, type, kQueenDirections);
                break;
        }
        moves.insert(moves.end(), generated.begin(), generated.end());
    }
    return moves;
}

CastlingRights Board::updated_castling_rights(const Move& move) const {
    CastlingRights rights = castling_rights_;
    if (move.from_square == kWhiteKingHome) {
        rights.white_kingside = false;
        rights.white_queenside = false;
    }
    if (move.from_square == kBlackKingHome) {
        rights.black_kingside = false;
        rights.black_queenside = false;
    }
    if (move.from_square == kWhiteRookQueensideHome || move.to_square == kWhiteRookQueensideHome) {
        rights.white_queenside = false;
    }
    if (move.from_square == kWhiteRookKingsideHome || move.to_square == kWhiteRookKingsideHome) {
        rights.white_kingside = false;
    }
    if (move.from_square == kBlackRookQueensideHome || move.to_square == kBlackRookQueensideHome) {
        rights.black_queenside = false;
    }
    if (move.from_square == kBlackRookKingsideHome || move.to_square == kBlackRookKingsideHome) {
        rights.black_kingside = false;
    }
    return rights;
}

UndoInfo Board::make_move(const Move& move) {
    const ZobristTable& zt = ZobristTable::instance();
    UndoInfo undo;
    undo.move = move;
    undo.prev_castling_rights = castling_rights_;
    undo.prev_en_passant_square = en_passant_square_;
    undo.prev_halfmove_clock = halfmove_clock_;
    undo.prev_hash = hash_;

    int captured_square = move.to_square;
    bool has_capture = move.has_capture;
    Color captured_color = move.captured_color;
    PieceType captured_type = move.captured_type;

    if (move.move_type == MoveType::EnPassant) {
        int direction = move.piece_color == Color::White ? 1 : -1;
        captured_square = move.to_square - direction * 8;
        PieceCode code = squares_[captured_square];
        has_capture = true;
        captured_color = piece_code_color(code);
        captured_type = piece_code_type(code);
        squares_[captured_square] = kEmpty;
    }

    squares_[move.from_square] = kEmpty;
    PieceCode placed = move.has_promotion ? make_piece_code(move.piece_color, move.promotion_type)
                                           : make_piece_code(move.piece_color, move.piece_type);
    squares_[move.to_square] = placed;

    int rook_from = -1;
    int rook_to = -1;
    if (move.move_type == MoveType::CastleKingside || move.move_type == MoveType::CastleQueenside) {
        int rank = rank_of(move.from_square);
        if (move.move_type == MoveType::CastleKingside) {
            rook_from = square_of(7, rank);
            rook_to = square_of(5, rank);
        } else {
            rook_from = square_of(0, rank);
            rook_to = square_of(3, rank);
        }
        squares_[rook_to] = squares_[rook_from];
        squares_[rook_from] = kEmpty;
    }

    CastlingRights new_rights = updated_castling_rights(move);
    int new_en_passant = move.move_type == MoveType::DoublePawnPush ? move.en_passant_target : -1;

    // --- actualizacion incremental del hash (antes de mutar los campos "nuevos") ---
    std::uint64_t h = hash_;
    h ^= zt.piece_key(move.from_square, move.piece_color, move.piece_type);
    h ^= zt.piece_key(move.to_square, move.piece_color,
                       move.has_promotion ? move.promotion_type : move.piece_type);
    if (has_capture) h ^= zt.piece_key(captured_square, captured_color, captured_type);
    if (rook_from >= 0) {
        h ^= zt.piece_key(rook_from, move.piece_color, PieceType::Rook);
        h ^= zt.piece_key(rook_to, move.piece_color, PieceType::Rook);
    }
    h ^= zt.side_key();
    h ^= zt.castling_key(castling_rights_);
    h ^= zt.castling_key(new_rights);
    if (en_passant_square_ >= 0) h ^= zt.en_passant_key(en_passant_square_);
    if (new_en_passant >= 0) h ^= zt.en_passant_key(new_en_passant);

    castling_rights_ = new_rights;
    en_passant_square_ = new_en_passant;

    if (move.piece_type == PieceType::Pawn || has_capture) {
        halfmove_clock_ = 0;
    } else {
        halfmove_clock_ += 1;
    }
    if (move.piece_color == Color::Black) fullmove_number_ += 1;

    side_to_move_ = opposite(side_to_move_);
    hash_ = h;
    position_history_.push_back(hash_);

    undo.has_capture = has_capture;
    undo.captured_color = captured_color;
    undo.captured_type = captured_type;
    undo.captured_square = has_capture ? captured_square : -1;
    undo.rook_from = rook_from;
    undo.rook_to = rook_to;
    return undo;
}

void Board::unmake_move(const UndoInfo& undo) {
    const Move& move = undo.move;
    position_history_.pop_back();
    side_to_move_ = opposite(side_to_move_);
    if (move.piece_color == Color::Black) fullmove_number_ -= 1;

    squares_[move.from_square] = make_piece_code(move.piece_color, move.piece_type);
    squares_[move.to_square] = kEmpty;
    if (undo.captured_square >= 0) {
        squares_[undo.captured_square] = make_piece_code(undo.captured_color, undo.captured_type);
    }
    if (undo.rook_from >= 0) {
        squares_[undo.rook_from] = squares_[undo.rook_to];
        squares_[undo.rook_to] = kEmpty;
    }

    castling_rights_ = undo.prev_castling_rights;
    en_passant_square_ = undo.prev_en_passant_square;
    halfmove_clock_ = undo.prev_halfmove_clock;
    hash_ = undo.prev_hash;
}

}  // namespace chess_engine
