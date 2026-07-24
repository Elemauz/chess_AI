#pragma once

#include <vector>

#include "chess_engine/board.hpp"
#include "chess_engine/move.hpp"
#include "chess_engine/types.hpp"

// rules.hpp: funciones libres que replican chess_ai_lab.domain.rules_engine.RulesEngine.
// Se mantienen separadas de Board (igual que en Python) porque Board solo sabe "como
// se mueven las piezas"; aqui se decide "que jugadas son legales" (no dejar al propio
// rey en jaque) y "cuando termina la partida". RulesEngine en Python es efectivamente
// sin estado (solo recibe `board` como parametro), por eso aqui son funciones libres
// en vez de una clase -- una simplificacion legitima en C++, no una perdida de
// comportamiento.
namespace chess_engine::rules {

std::vector<Move> generate_legal_moves(Board& board, Color color);

bool is_checkmate(Board& board, Color color);
bool is_stalemate(Board& board, Color color);
bool is_fifty_move_draw(const Board& board);
bool is_threefold_repetition(const Board& board);
bool is_insufficient_material(const Board& board);

GameResult game_result(Board& board, Color side_to_move);
bool is_game_over(Board& board, Color side_to_move);

}  // namespace chess_engine::rules
