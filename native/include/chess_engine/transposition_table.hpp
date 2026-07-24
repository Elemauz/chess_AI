#pragma once

#include <cstdint>
#include <optional>
#include <unordered_map>

#include "chess_engine/move.hpp"

// Replica datastructures/transposition_table.py + tt_entry.py: mismo esquema de
// flags (Exact/Lower/Upper) y misma semantica de probe/store. Se omite el limite
// FIFO de entradas de la version Python (max_entries): a las profundidades de esta
// demo (<=6) el numero de posiciones distintas es acotado y no genera presion de
// memoria real; anadirlo seria complejidad sin beneficio observable aqui.
namespace chess_engine {

enum class TTFlag { Exact, Lower, Upper };

struct TTEntry {
    std::uint64_t key = 0;
    double value = 0.0;
    int depth = 0;
    TTFlag flag = TTFlag::Exact;
    bool has_best_move = false;
    Move best_move;
};

class TranspositionTable {
public:
    std::optional<TTEntry> probe(std::uint64_t key, int depth, double alpha, double beta);
    void store(std::uint64_t key, double value, int depth, TTFlag flag, const Move* best_move);
    std::size_t size() const { return table_.size(); }

    // Contadores para instrumentacion (TT hits/misses/stores), leidos por el puente
    // Python tras cada busqueda -- evita tener que emitir un evento por cada probe.
    int hits() const { return hits_; }
    int misses() const { return misses_; }
    int stores() const { return stores_; }

private:
    std::unordered_map<std::uint64_t, TTEntry> table_;
    int hits_ = 0;
    int misses_ = 0;
    int stores_ = 0;
};

}  // namespace chess_engine
