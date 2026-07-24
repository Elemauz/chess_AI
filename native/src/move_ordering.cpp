#include "chess_engine/move_ordering.hpp"

#include <algorithm>

namespace chess_engine {

double mvv_lva_score(const Move& move) {
    if (!move.has_capture) return 0.0;
    return kCaptureBand + piece_value(move.captured_type) * 10 - piece_value(move.piece_type);
}

bool KillerMoveTable::same_move(const Move& a, const Move& b) {
    if (a.from_square != b.from_square || a.to_square != b.to_square) return false;
    if (a.has_promotion != b.has_promotion) return false;
    return !a.has_promotion || a.promotion_type == b.promotion_type;
}

double KillerMoveTable::score(const Move& move, int depth) const {
    if (move.has_capture) return 0.0;
    auto it = killers_by_depth_.find(depth);
    if (it == killers_by_depth_.end()) return 0.0;
    int priority = 0;
    for (const Move& killer : it->second) {
        if (same_move(killer, move)) return kKillerBand - priority;
        ++priority;
    }
    return 0.0;
}

void KillerMoveTable::record_cutoff(const Move& move, int depth) {
    if (move.has_capture) return;
    std::deque<Move>& bucket = killers_by_depth_[depth];
    for (const Move& existing : bucket) {
        if (same_move(existing, move)) return;
    }
    bucket.push_front(move);
    if (static_cast<int>(bucket.size()) > slots_per_depth_) bucket.pop_back();
}

double HistoryTable::score(const Move& move, Color mover) const {
    if (move.has_capture) return 0.0;
    int color_idx = mover == Color::White ? 0 : 1;
    int raw = scores_[color_idx][move.from_square][move.to_square];
    return raw < kHistoryBandCap ? static_cast<double>(raw) : kHistoryBandCap;
}

void HistoryTable::record_cutoff(const Move& move, Color mover, int depth) {
    if (move.has_capture) return;
    int color_idx = mover == Color::White ? 0 : 1;
    scores_[color_idx][move.from_square][move.to_square] += depth * depth;
}

std::vector<Move> order_moves(std::vector<Move> moves, Color mover, int depth, bool use_mvv_lva,
                               bool use_killer_moves, bool use_history_heuristic,
                               const KillerMoveTable& killers, const HistoryTable& history) {
    std::vector<std::pair<double, std::size_t>> scored(moves.size());
    for (std::size_t i = 0; i < moves.size(); ++i) {
        double score = 0.0;
        if (use_mvv_lva) score += mvv_lva_score(moves[i]);
        if (use_killer_moves) score += killers.score(moves[i], depth);
        if (use_history_heuristic) score += history.score(moves[i], mover);
        scored[i] = {score, i};
    }
    std::stable_sort(scored.begin(), scored.end(),
                      [](const auto& a, const auto& b) { return a.first > b.first; });

    std::vector<Move> ordered;
    ordered.reserve(moves.size());
    for (const auto& [score, index] : scored) ordered.push_back(moves[index]);
    return ordered;
}

}  // namespace chess_engine
