"""Puente perezoso hacia el motor nativo (C++ via pybind11).

Es el UNICO lugar del proyecto que intenta importar el modulo compilado. Si no esta
disponible (no se compilo, o se compilo para otra version/arquitectura de Python), el
resto de la aplicacion sigue funcionando en modo Python sin ningun error -- quien
quiera usar el motor nativo debe consultar `is_available()` antes (la Configuration
UI deshabilita los modos C++/Hibrido/Benchmark cuando esto devuelve False) y
`get_native_module()` lanza un error explicito y accionable si de todos modos se
intenta usar sin estar compilado.
"""

try:
    from chess_ai_lab.native import chess_engine_native as _native_module
except ImportError:
    _native_module = None


def is_available() -> bool:
    return _native_module is not None


def get_native_module():
    if _native_module is None:
        raise RuntimeError(
            "El motor nativo 'chess_engine_native' no esta compilado o no es "
            "importable en este interprete. Compila el proyecto en native/ "
            "(ver native/README.md: cmake -S native -B native/build -G Ninja && "
            "cmake --build native/build) y verifica que el .pyd resultante haya "
            "quedado copiado en chess_ai_lab/native/."
        )
    return _native_module
