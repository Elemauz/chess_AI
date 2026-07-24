#pragma once

#include <array>
#include <deque>
#include <unordered_map>
#include <vector>

#include "chess_engine/move.hpp"
#include "chess_engine/types.hpp"

// Replica algorithms/move_ordering/*: mismas BANDAS de magnitud disjuntas
// (CAPTURE_BAND > KILLER_BAND > HISTORY_BAND_CAP) para que sumar los tres puntajes
// en una sola pasada respete la jerarquia capturas > killers > historial, igual que
// CompositeMoveOrdering en Python.
namespace chess_engine {

constexpr double kCaptureBand = 1'000'000.0;
constexpr double kKillerBand = 500'000.0;
constexpr double kHistoryBandCap = 100'000.0;

double mvv_lva_score(const Move& move);

class KillerMoveTable {
public:
    explicit KillerMoveTable(int slots_per_depth = 2) : slots_per_depth_(slots_per_depth) {}

    double score(const Move& move, int depth) const;
    void record_cutoff(const Move& move, int depth);

private:
    int slots_per_depth_;
    std::unordered_map<int, std::deque<Move>> killers_by_depth_;

    static bool same_move(const Move& a, const Move& b);
};

class HistoryTable {
public:
    double score(const Move& move, Color mover) const;
    void record_cutoff(const Move& move, Color mover, int depth);

private:
    // Indexado [color][from][to]; 2*64*64 enteros, tamano fijo y barato.
    std::array<std::array<std::array<int, 64>, 64>, 2> scores_{};
};

std::vector<Move> order_moves(std::vector<Move> moves, Color mover, int depth, bool use_mvv_lva,
                               bool use_killer_moves, bool use_history_heuristic,
                               const KillerMoveTable& killers, const HistoryTable& history);

}  // namespace chess_engine
