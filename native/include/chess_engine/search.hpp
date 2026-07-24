#pragma once

#include <functional>
#include <optional>
#include <string>
#include <utility>

#include "chess_engine/board.hpp"
#include "chess_engine/evaluation.hpp"
#include "chess_engine/move_ordering.hpp"
#include "chess_engine/transposition_table.hpp"

// search.hpp: motor de busqueda nativo completo (Minimax + Alpha-Beta + Evaluacion +
// Move Ordering + Transposition Table), pensado como espejo funcional de
// algorithms/backtracking_base.py + minimax.py + alpha_beta.py -- NO como traduccion
// literal. Diferencia deliberada de diseño: en vez de dos clases separadas
// (MinimaxSearch/AlphaBetaSearch) que duplicarian toda la recursion, aqui hay UNA
// sola funcion recursiva controlada por `SearchConfig::use_alpha_beta`: cuando esta
// en false, jamas se evalua el corte `alpha >= beta` (equivalente a Minimax puro,
// verificado por tests de equivalencia contra las clases Python); cuando esta en
// true, es Alpha-Beta completo. Evita duplicar ~150 lineas de recursion identicas
// por una diferencia de una sola condicion -- una simplificacion legitima en C++,
// no una perdida de comportamiento.
//
// No depende de pybind11: el puente Python (bindings/module.cpp) es quien traduce
// `EventCallback` hacia un callable de Python, manteniendo este archivo reutilizable
// y testeable de forma independiente (ver native/tests/).
namespace chess_engine {

struct SearchConfig {
    bool use_alpha_beta = true;
    bool use_transposition_table = true;
    bool use_mvv_lva = true;
    bool use_killer_moves = true;
    bool use_history_heuristic = true;
    Evaluator evaluator = Evaluator::MaterialPositional;
};

struct SearchResult {
    bool has_best_move = false;
    Move best_move;
    double value = 0.0;
    int depth = 0;
    int nodes_visited = 0;
    int nodes_evaluated = 0;
    int nodes_pruned = 0;
    int backtracks = 0;
    int leaves = 0;
    double elapsed_seconds = 0.0;
};

struct SearchEvent {
    std::string name;
    int node_id = -1;
    int parent_id = -1;
    int depth = 0;
    bool has_move = false;
    Move move;
    std::uint64_t state_hash = 0;
    double alpha = 0.0;
    double beta = 0.0;
    double value = 0.0;
    bool is_leaf = false;
    std::string cut_type;
    int moves_skipped = 0;
    int move_index = 0;
    int total_moves = 0;
    bool has_best_move = false;
    Move best_move;
    int nodes_visited = 0;
    double elapsed_seconds = 0.0;
};

using EventCallback = std::function<void(const SearchEvent&)>;

// SearchEngine mantiene TT/Killer/History como estado propio para que persistan
// entre jugadas sucesivas de una misma partida, igual que SearchComponents en
// application/search_strategy_builder.py mantiene un unico AlphaBetaSearch para
// toda la partida.
class SearchEngine {
public:
    explicit SearchEngine(SearchConfig config) : config_(config) {}

    SearchResult find_best_move(Board& board, Color side_to_move, int depth,
                                 const EventCallback& on_event = nullptr);

    std::size_t transposition_table_size() const { return tt_.size(); }
    int transposition_hits() const { return tt_.hits(); }
    int transposition_misses() const { return tt_.misses(); }

private:
    SearchConfig config_;
    TranspositionTable tt_;
    KillerMoveTable killer_;
    HistoryTable history_;
    int next_node_id_ = 0;
    int nodes_visited_ = 0;
    int nodes_evaluated_ = 0;
    int nodes_pruned_ = 0;
    int backtracks_ = 0;
    int leaves_ = 0;

    std::pair<double, std::optional<Move>> search_node(Board& board, int depth, bool maximizing, double alpha,
                                                         double beta, int parent_id, std::uint64_t node_hash,
                                                         const std::optional<Move>& incoming_move,
                                                         const EventCallback& on_event);

    void emit(const EventCallback& on_event, SearchEvent event) const;
};

}  // namespace chess_engine
