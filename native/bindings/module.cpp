#include <pybind11/functional.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include "chess_engine/board.hpp"
#include "chess_engine/evaluation.hpp"
#include "chess_engine/move.hpp"
#include "chess_engine/rules.hpp"
#include "chess_engine/search.hpp"
#include "chess_engine/types.hpp"

namespace py = pybind11;
using namespace chess_engine;

// Bindings de las Fases 2 y 4: la MECANICA del tablero (Board), la LEGALIDAD/fin de
// partida (rules) y el motor de busqueda completo (SearchEngine: Minimax/AlphaBeta +
// Evaluacion + Move Ordering + Transposition Table). `SearchEngine.find_best_move`
// acepta un callback opcional `on_event(name, payload_dict)` -- con la MISMA forma
// cruda que `BacktrackingBase.on_event` en Python -- para que
// `instrumentation.InstrumentedSearch` pueda envolver el motor nativo exactamente
// igual que envuelve MinimaxSearch/AlphaBetaSearch, sin casos especiales.
PYBIND11_MODULE(chess_engine_native, m) {
    m.doc() = "Motor de ajedrez nativo (C++) para Chess AI Lab, expuesto via pybind11.";

    py::enum_<Color>(m, "Color")
        .value("WHITE", Color::White)
        .value("BLACK", Color::Black);

    py::enum_<PieceType>(m, "PieceType")
        .value("PAWN", PieceType::Pawn)
        .value("KNIGHT", PieceType::Knight)
        .value("BISHOP", PieceType::Bishop)
        .value("ROOK", PieceType::Rook)
        .value("QUEEN", PieceType::Queen)
        .value("KING", PieceType::King);

    py::enum_<MoveType>(m, "MoveType")
        .value("NORMAL", MoveType::Normal)
        .value("CAPTURE", MoveType::Capture)
        .value("DOUBLE_PAWN_PUSH", MoveType::DoublePawnPush)
        .value("EN_PASSANT", MoveType::EnPassant)
        .value("CASTLE_KINGSIDE", MoveType::CastleKingside)
        .value("CASTLE_QUEENSIDE", MoveType::CastleQueenside)
        .value("PROMOTION", MoveType::Promotion)
        .value("PROMOTION_CAPTURE", MoveType::PromotionCapture);

    py::enum_<GameResult>(m, "GameResult")
        .value("IN_PROGRESS", GameResult::InProgress)
        .value("WHITE_WINS", GameResult::WhiteWins)
        .value("BLACK_WINS", GameResult::BlackWins)
        .value("DRAW_STALEMATE", GameResult::DrawStalemate)
        .value("DRAW_INSUFFICIENT_MATERIAL", GameResult::DrawInsufficientMaterial)
        .value("DRAW_FIFTY_MOVE", GameResult::DrawFiftyMove)
        .value("DRAW_THREEFOLD_REPETITION", GameResult::DrawThreefoldRepetition);

    py::class_<CastlingRights>(m, "CastlingRights")
        .def(py::init<>())
        .def(py::init([](bool wk, bool wq, bool bk, bool bq) {
            CastlingRights r;
            r.white_kingside = wk;
            r.white_queenside = wq;
            r.black_kingside = bk;
            r.black_queenside = bq;
            return r;
        }))
        .def_readonly("white_kingside", &CastlingRights::white_kingside)
        .def_readonly("white_queenside", &CastlingRights::white_queenside)
        .def_readonly("black_kingside", &CastlingRights::black_kingside)
        .def_readonly("black_queenside", &CastlingRights::black_queenside);

    py::class_<Move>(m, "Move")
        .def_readonly("from_square", &Move::from_square)
        .def_readonly("to_square", &Move::to_square)
        .def_readonly("piece_color", &Move::piece_color)
        .def_readonly("piece_type", &Move::piece_type)
        .def_readonly("move_type", &Move::move_type)
        .def_readonly("has_capture", &Move::has_capture)
        .def_readonly("captured_color", &Move::captured_color)
        .def_readonly("captured_type", &Move::captured_type)
        .def_readonly("has_promotion", &Move::has_promotion)
        .def_readonly("promotion_type", &Move::promotion_type)
        .def_readonly("en_passant_target", &Move::en_passant_target);

    py::class_<UndoInfo>(m, "UndoInfo")
        .def_readonly("move", &UndoInfo::move)
        .def_readonly("has_capture", &UndoInfo::has_capture)
        .def_readonly("captured_color", &UndoInfo::captured_color)
        .def_readonly("captured_type", &UndoInfo::captured_type)
        .def_readonly("captured_square", &UndoInfo::captured_square)
        .def_readonly("prev_castling_rights", &UndoInfo::prev_castling_rights)
        .def_readonly("prev_en_passant_square", &UndoInfo::prev_en_passant_square)
        .def_readonly("prev_halfmove_clock", &UndoInfo::prev_halfmove_clock)
        .def_readonly("rook_from", &UndoInfo::rook_from)
        .def_readonly("rook_to", &UndoInfo::rook_to);

    py::class_<Board>(m, "Board")
        .def(py::init<>())
        .def(py::init<const std::array<PieceCode, 64>&, Color, CastlingRights, int, int, int>(),
             py::arg("squares"), py::arg("side_to_move"), py::arg("castling_rights"),
             py::arg("en_passant_square"), py::arg("halfmove_clock"), py::arg("fullmove_number"))
        .def_property_readonly("squares", &Board::squares)
        .def_property_readonly("side_to_move", &Board::side_to_move)
        .def_property_readonly("castling_rights", &Board::castling_rights)
        .def_property_readonly("en_passant_square", &Board::en_passant_square)
        .def_property_readonly("halfmove_clock", &Board::halfmove_clock)
        .def_property_readonly("fullmove_number", &Board::fullmove_number)
        .def_property_readonly("zobrist_hash", &Board::zobrist_hash)
        .def("piece_at", &Board::piece_at)
        .def("king_square", &Board::king_square)
        .def("generate_pseudo_legal_moves", &Board::generate_pseudo_legal_moves)
        .def("is_square_attacked", &Board::is_square_attacked)
        .def("is_in_check", &Board::is_in_check)
        .def("make_move", &Board::make_move)
        .def("unmake_move", &Board::unmake_move)
        .def("repetition_count", &Board::repetition_count);

    py::module_ rules_module = m.def_submodule("rules", "Legalidad y fin de partida (RulesEngine nativo)");
    rules_module.def("generate_legal_moves", &rules::generate_legal_moves);
    rules_module.def("is_checkmate", &rules::is_checkmate);
    rules_module.def("is_stalemate", &rules::is_stalemate);
    rules_module.def("is_fifty_move_draw", &rules::is_fifty_move_draw);
    rules_module.def("is_threefold_repetition", &rules::is_threefold_repetition);
    rules_module.def("is_insufficient_material", &rules::is_insufficient_material);
    rules_module.def("game_result", &rules::game_result);
    rules_module.def("is_game_over", &rules::is_game_over);

    py::enum_<Evaluator>(m, "Evaluator")
        .value("MATERIAL", Evaluator::Material)
        .value("POSITIONAL", Evaluator::Positional)
        .value("MATERIAL_POSITIONAL", Evaluator::MaterialPositional);

    m.def("evaluate_material", &evaluate_material);
    m.def("evaluate_positional", &evaluate_positional);
    m.def("evaluate", &evaluate);

    py::class_<SearchConfig>(m, "SearchConfig")
        .def(py::init<>())
        .def_readwrite("use_alpha_beta", &SearchConfig::use_alpha_beta)
        .def_readwrite("use_transposition_table", &SearchConfig::use_transposition_table)
        .def_readwrite("use_mvv_lva", &SearchConfig::use_mvv_lva)
        .def_readwrite("use_killer_moves", &SearchConfig::use_killer_moves)
        .def_readwrite("use_history_heuristic", &SearchConfig::use_history_heuristic)
        .def_readwrite("evaluator", &SearchConfig::evaluator);

    py::class_<SearchResult>(m, "SearchResult")
        .def_readonly("has_best_move", &SearchResult::has_best_move)
        .def_readonly("best_move", &SearchResult::best_move)
        .def_readonly("value", &SearchResult::value)
        .def_readonly("depth", &SearchResult::depth)
        .def_readonly("nodes_visited", &SearchResult::nodes_visited)
        .def_readonly("nodes_evaluated", &SearchResult::nodes_evaluated)
        .def_readonly("nodes_pruned", &SearchResult::nodes_pruned)
        .def_readonly("backtracks", &SearchResult::backtracks)
        .def_readonly("leaves", &SearchResult::leaves)
        .def_readonly("elapsed_seconds", &SearchResult::elapsed_seconds);

    py::class_<SearchEngine>(m, "SearchEngine")
        .def(py::init<SearchConfig>())
        .def(
            "find_best_move",
            [](SearchEngine& self, Board& board, Color side_to_move, int depth, py::object on_event) {
                EventCallback callback = nullptr;
                if (!on_event.is_none()) {
                    callback = [on_event](const SearchEvent& e) {
                        py::dict payload;
                        if (e.name == "search_started") {
                            payload["depth"] = e.depth;
                        } else if (e.name == "node_visited") {
                            payload["node_id"] = e.node_id;
                            payload["parent_id"] = e.parent_id >= 0 ? py::cast(e.parent_id) : py::none();
                            payload["depth"] = e.depth;
                            payload["move"] = e.has_move ? py::cast(e.move) : py::none();
                            payload["state_hash"] = e.state_hash;
                        } else if (e.name == "move_considered") {
                            payload["node_id"] = e.node_id;
                            payload["move"] = e.has_move ? py::cast(e.move) : py::none();
                            payload["move_index"] = e.move_index;
                            payload["total_moves"] = e.total_moves;
                        } else if (e.name == "alpha_beta_updated") {
                            payload["node_id"] = e.node_id;
                            payload["alpha"] = e.alpha;
                            payload["beta"] = e.beta;
                        } else if (e.name == "node_evaluated") {
                            payload["node_id"] = e.node_id;
                            payload["value"] = e.value;
                            payload["is_leaf"] = e.is_leaf;
                        } else if (e.name == "best_move_updated") {
                            payload["node_id"] = e.node_id;
                            payload["move"] = e.has_move ? py::cast(e.move) : py::none();
                            payload["value"] = e.value;
                        } else if (e.name == "prune") {
                            payload["node_id"] = e.node_id;
                            payload["cut_type"] = e.cut_type;
                            payload["alpha"] = e.alpha;
                            payload["beta"] = e.beta;
                            payload["moves_skipped"] = e.moves_skipped;
                        } else if (e.name == "backtrack") {
                            payload["node_id"] = e.node_id;
                            payload["parent_id"] = e.parent_id >= 0 ? py::cast(e.parent_id) : py::none();
                            payload["depth"] = e.depth;
                        } else if (e.name == "search_completed") {
                            payload["best_move"] = e.has_best_move ? py::cast(e.best_move) : py::none();
                            payload["value"] = e.value;
                            payload["nodes_visited"] = e.nodes_visited;
                            payload["elapsed_seconds"] = e.elapsed_seconds;
                        }
                        on_event(py::cast(e.name), payload);
                    };
                }
                return self.find_best_move(board, side_to_move, depth, callback);
            },
            py::arg("board"), py::arg("side_to_move"), py::arg("depth"), py::arg("on_event") = py::none())
        .def_property_readonly("transposition_table_size", &SearchEngine::transposition_table_size)
        .def_property_readonly("transposition_hits", &SearchEngine::transposition_hits)
        .def_property_readonly("transposition_misses", &SearchEngine::transposition_misses);
}
