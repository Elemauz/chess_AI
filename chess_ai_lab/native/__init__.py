"""Paquete contenedor del binario compilado del motor nativo.

Tras compilar el proyecto `native/` (CMake + pybind11, ver native/README.md), el
artefacto resultante (`chess_engine_native*.pyd` en Windows) se copia dentro de este
paquete para que sea importable como `chess_ai_lab.native.chess_engine_native`.

Este `__init__.py` se deja intencionalmente vacio: el binario compilado no debe
importarse aqui de forma incondicional (rompería el arranque de la app si aun no se
compilo). El punto unico de import perezoso/con fallback es
`chess_ai_lab.algorithms.native` (ver ese paquete).
"""
