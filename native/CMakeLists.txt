cmake_minimum_required(VERSION 3.18)
project(chess_engine_native LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

find_package(Python3 COMPONENTS Interpreter Development.Module REQUIRED)

# pybind11 (instalado via pip) trae su propia configuracion de CMake; la ubicamos
# preguntandole al mismo interprete de Python que se va a usar para correr la app,
# en vez de exigir que el usuario pase -DCMAKE_PREFIX_PATH manualmente.
execute_process(
    COMMAND "${Python3_EXECUTABLE}" -m pybind11 --cmakedir
    OUTPUT_VARIABLE pybind11_DIR
    OUTPUT_STRIP_TRAILING_WHITESPACE
)
find_package(pybind11 CONFIG REQUIRED)

pybind11_add_module(chess_engine_native
    bindings/module.cpp
    src/board.cpp
    src/rules.cpp
    src/zobrist.cpp
    src/evaluation.cpp
    src/move_ordering.cpp
    src/transposition_table.cpp
    src/search.cpp
)

target_include_directories(chess_engine_native PRIVATE include)

if(MSVC)
    target_compile_options(chess_engine_native PRIVATE /O2 /W4)
else()
    target_compile_options(chess_engine_native PRIVATE -O3 -Wall -Wextra)
    if(MINGW)
        # Enlaza estaticamente el runtime de MinGW (libgcc/libstdc++/winpthread) para
        # que el .pyd no dependa de esas DLLs en tiempo de ejecucion: desde Python 3.8,
        # `import` en Windows ya no busca dependencias de extensiones en el PATH
        # (bpo-36085), asi que sin esto el modulo falla al importar en cualquier
        # maquina que no tenga esas DLLs junto al .pyd o en una dll-directory anadida
        # explicitamente.
        target_link_options(chess_engine_native PRIVATE -static-libgcc -static-libstdc++ -static)
    endif()
endif()

# Copia el binario compilado directamente al paquete Python (chess_ai_lab/native/)
# para que sea importable como `chess_ai_lab.native.chess_engine_native` sin pasos
# manuales adicionales -- ver chess_ai_lab/algorithms/native/__init__.py.
set(PYTHON_PACKAGE_NATIVE_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../chess_ai_lab/native")
add_custom_command(TARGET chess_engine_native POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E make_directory "${PYTHON_PACKAGE_NATIVE_DIR}"
    COMMAND ${CMAKE_COMMAND} -E copy $<TARGET_FILE:chess_engine_native> "${PYTHON_PACKAGE_NATIVE_DIR}/"
    COMMENT "Copiando chess_engine_native a chess_ai_lab/native/"
)
