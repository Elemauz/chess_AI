#include "chess_engine/search.hpp"

#include <algorithm>
#include <chrono>
#include <limits>

#include "chess_engine/rules.hpp"

namespace chess_engine {

namespace {
constexpr double kMateValue = 1'000'000.0;
const double kInfinity = std::numeric_limits<double>::infinity();
}  // namespace

void SearchEngine::emit(const EventCallback& on_event, SearchEvent event) const { on_event(event); }

std::pair<double, std::optional<Move>> SearchEngine::search_node(
    Board& board, int depth, bool maximizing, double alpha, double beta, int parent_id,
    std::uint64_t node_hash, const std::optional<Move>& incoming_move, const EventCallback& on_event) {
    int node_id = next_node_id_++;
    nodes_visited_ += 1;

    if (on_event) {
        SearchEvent e;
        e.name = "node_visited";
        e.node_id = node_id;
        e.parent_id = parent_id;
        e.depth = depth;
        if (incoming_move) {
            e.has_move = true;
            e.move = *incoming_move;
        }
        e.state_hash = node_hash;
        emit(on_event, std::move(e));
    }

    Color side_to_move = maximizing ? Color::White : Color::Black;
    bool game_over = rules::is_game_over(board, side_to_move);

    if (game_over || depth == 0) {
        double value;
        if (game_over) {
            GameResult result = rules::game_result(board, side_to_move);
            if (result == GameResult::WhiteWins) {
                value = kMateValue + depth;
            } else if (result == GameResult::BlackWins) {
                value = -(kMateValue + depth);
            } else {
                value = 0.0;
            }
        } else {
            value = chess_engine::evaluate(board, config_.evaluator);
        }
        nodes_evaluated_ += 1;
        leaves_ += 1;
        if (on_event) {
            SearchEvent e;
            e.name = "node_evaluated";
            e.node_id = node_id;
            e.value = value;
            e.is_leaf = true;
            emit(on_event, std::move(e));
        }
        return {value, std::nullopt};
    }

    if (config_.use_transposition_table) {
        std::optional<TTEntry> cached = tt_.probe(node_hash, depth, alpha, beta);
        if (cached) {
            std::optional<Move> cached_move;
            if (cached->has_best_move) cached_move = cached->best_move;
            return {cached->value, cached_move};
        }
    }

    double original_alpha = alpha;
    double original_beta = beta;

    std::vector<Move> moves = rules::generate_legal_moves(board, side_to_move);
    moves = order_moves(std::move(moves), side_to_move, depth, config_.use_mvv_lva, config_.use_killer_moves,
                         config_.use_history_heuristic, killer_, history_);

    double best_value = maximizing ? -kInfinity : kInfinity;
    std::optional<Move> best_move;

    for (std::size_t i = 0; i < moves.size(); ++i) {
        const Move& move = moves[i];
        if (on_event) {
            SearchEvent e;
            e.name = "move_considered";
            e.node_id = node_id;
            e.has_move = true;
            e.move = move;
            e.move_index = static_cast<int>(i);
            e.total_moves = static_cast<int>(moves.size());
            emit(on_event, std::move(e));
        }

        UndoInfo undo = board.make_move(move);
        std::uint64_t child_hash = board.zobrist_hash();
        auto [value, _] =
            search_node(board, depth - 1, !maximizing, alpha, beta, node_id, child_hash, move, on_event);
        board.unmake_move(undo);
        backtracks_ += 1;
        if (on_event) {
            SearchEvent e;
            e.name = "backtrack";
            e.node_id = node_id;
            e.parent_id = parent_id;
            e.depth = depth;
            emit(on_event, std::move(e));
        }

        bool improved = maximizing ? value > best_value : value < best_value;
        if (improved) {
            best_value = value;
            best_move = move;
            if (on_event) {
                SearchEvent e;
                e.name = "best_move_updated";
                e.node_id = node_id;
                e.has_move = true;
                e.move = move;
                e.value = value;
                emit(on_event, std::move(e));
            }
        }

        if (config_.use_alpha_beta) {
            if (maximizing) {
                alpha = std::max(alpha, best_value);
            } else {
                beta = std::min(beta, best_value);
            }
            if (on_event) {
                SearchEvent e;
                e.name = "alpha_beta_updated";
                e.node_id = node_id;
                e.alpha = alpha;
                e.beta = beta;
                emit(on_event, std::move(e));
            }
            if (alpha >= beta) {
                int skipped = static_cast<int>(moves.size()) - static_cast<int>(i) - 1;
                nodes_pruned_ += skipped;
                if (on_event) {
                    SearchEvent e;
                    e.name = "prune";
                    e.node_id = node_id;
                    e.cut_type = maximizing ? "beta" : "alpha";
                    e.alpha = alpha;
                    e.beta = beta;
                    e.moves_skipped = skipped;
                    emit(on_event, std::move(e));
                }
                if (config_.use_killer_moves) killer_.record_cutoff(move, depth);
                if (config_.use_history_heuristic) history_.record_cutoff(move, side_to_move, depth);
                break;
            }
        }
    }

    if (config_.use_transposition_table) {
        TTFlag flag = TTFlag::Exact;
        if (best_value <= original_alpha) {
            flag = TTFlag::Upper;
        } else if (best_value >= original_beta) {
            flag = TTFlag::Lower;
        }
        tt_.store(node_hash, best_value, depth, flag, best_move ? &*best_move : nullptr);
    }

    return {best_value, best_move};
}

SearchResult SearchEngine::find_best_move(Board& board, Color side_to_move, int depth,
                                           const EventCallback& on_event) {
    next_node_id_ = 0;
    nodes_visited_ = 0;
    nodes_evaluated_ = 0;
    nodes_pruned_ = 0;
    backtracks_ = 0;
    leaves_ = 0;

    if (on_event) {
        SearchEvent e;
        e.name = "search_started";
        e.depth = depth;
        emit(on_event, std::move(e));
    }

    auto start = std::chrono::steady_clock::now();
    bool maximizing = side_to_move == Color::White;
    std::uint64_t root_hash = board.zobrist_hash();

    auto [value, best_move] =
        search_node(board, depth, maximizing, -kInfinity, kInfinity, -1, root_hash, std::nullopt, on_event);

    double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();

    if (on_event) {
        SearchEvent e;
        e.name = "search_completed";
        if (best_move) {
            e.has_best_move = true;
            e.best_move = *best_move;
        }
        e.value = value;
        e.nodes_visited = nodes_visited_;
        e.elapsed_seconds = elapsed;
        emit(on_event, std::move(e));
    }

    SearchResult result;
    result.has_best_move = best_move.has_value();
    if (best_move) result.best_move = *best_move;
    result.value = value;
    result.depth = depth;
    result.nodes_visited = nodes_visited_;
    result.nodes_evaluated = nodes_evaluated_;
    result.nodes_pruned = nodes_pruned_;
    result.backtracks = backtracks_;
    result.leaves = leaves_;
    result.elapsed_seconds = elapsed;
    return result;
}

}  // namespace chess_engine
