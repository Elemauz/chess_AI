#include "chess_engine/transposition_table.hpp"

namespace chess_engine {

std::optional<TTEntry> TranspositionTable::probe(std::uint64_t key, int depth, double alpha, double beta) {
    auto it = table_.find(key);
    if (it == table_.end() || it->second.depth < depth) {
        ++misses_;
        return std::nullopt;
    }
    const TTEntry& entry = it->second;
    bool usable = entry.flag == TTFlag::Exact || (entry.flag == TTFlag::Lower && entry.value >= beta) ||
                  (entry.flag == TTFlag::Upper && entry.value <= alpha);
    if (usable) {
        ++hits_;
        return entry;
    }
    ++misses_;
    return std::nullopt;
}

void TranspositionTable::store(std::uint64_t key, double value, int depth, TTFlag flag, const Move* best_move) {
    auto it = table_.find(key);
    if (it != table_.end() && it->second.depth > depth) return;  // conservar la entrada mas profunda

    TTEntry entry;
    entry.key = key;
    entry.value = value;
    entry.depth = depth;
    entry.flag = flag;
    if (best_move != nullptr) {
        entry.has_best_move = true;
        entry.best_move = *best_move;
    }
    table_[key] = entry;
    ++stores_;
}

}  // namespace chess_engine
