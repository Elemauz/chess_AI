# Motor nativo (C++ / pybind11)

Implementa, en C++ moderno (C++20), un espejo funcional de `chess_ai_lab.domain.board`
y `chess_ai_lab.domain.rules_engine` (Fase 2). Las Fases 4+ añaden aquí también
Minimax/AlphaBeta/Evaluación/Move Ordering/Transposition Table nativos.

No es una traducción línea por línea del Python: usa representaciones más baratas en
C++ (piezas como `int8_t`, hash de Zobrist mantenido dentro de `Board` en vez de una
clase externa) manteniendo el mismo comportamiento observable, verificado con tests
de equivalencia (`tests/test_native_board_equivalence.py`).

## Requisitos

- CMake ≥ 3.18
- Un compilador C++20 (probado con MinGW-w64 g++ 13 vía Ninja; también debería
  funcionar con MSVC si lo prefieres)
- Ninja (recomendado, opcional)
- `pip install pybind11` en el mismo intérprete de Python con el que correrás la app

## Compilar (Windows, MinGW-w64 + Ninja)

```powershell
cmake -S native -B native/build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build native/build
```

Si CMake detecta un Python distinto al que usas para correr la app, fuerza el
correcto:

```powershell
cmake -S native -B native/build -G Ninja -DPython3_EXECUTABLE="C:/ruta/a/python.exe"
```

Al terminar, el binario compilado (`chess_engine_native*.pyd`) se copia
automáticamente a `chess_ai_lab/native/`. Verifica que quedó disponible:

```powershell
python -c "from chess_ai_lab.algorithms import native; print(native.is_available())"
```

Si falta el compilador o pybind11, la aplicación sigue funcionando normalmente en
modo Python; solo se deshabilitan las opciones C++/Híbrido/Benchmark en la
Configuration UI.
