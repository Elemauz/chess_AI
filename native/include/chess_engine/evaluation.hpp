#pragma once

#include "chess_engine/board.hpp"

// Replica chess_ai_lab.algorithms.evaluation: mismo valor material y mismas tablas
// piece-square (PST) que MaterialEvaluator/PositionalEvaluator/CompositeEvaluator,
// para que ambos lenguajes evaluen exactamente igual la misma posicion.
namespace chess_engine {

enum class Evaluator { Material, Positional, MaterialPositional };

double evaluate_material(const Board& board);
double evaluate_positional(const Board& board);
double evaluate(const Board& board, Evaluator kind);

}  // namespace chess_engine
