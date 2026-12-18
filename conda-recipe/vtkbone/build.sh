set -ex

vtk_configs=("${PREFIX}"/lib/cmake/vtk-*/vtk-config.cmake)
if [[ ${#vtk_configs[@]} -ne 1 || ! -f ${vtk_configs[0]} ]]; then
    echo "Expected one VTK CMake config under ${PREFIX}/lib/cmake" >&2
    exit 1
fi

# Resolve the interpreter and development artifacts from the same Conda prefix.
platform_flags=()
case "${target_platform}" in
    linux-*)
        platform_flags+=(-DCMAKE_INSTALL_RPATH:PATH="${PREFIX}/lib")
        python_library="${PREFIX}/lib/libpython${PY_VER}.so"
        ;;
    osx-*)
        platform_flags+=(
            -DCMAKE_OSX_SYSROOT:PATH="${CONDA_BUILD_SYSROOT}"
            -DPython3_FIND_FRAMEWORK=NEVER
        )
        export DYLD_FALLBACK_LIBRARY_PATH="${PREFIX}/lib${DYLD_FALLBACK_LIBRARY_PATH:+:${DYLD_FALLBACK_LIBRARY_PATH}}"
        python_library="${PREFIX}/lib/libpython${PY_VER}.dylib"
        ;;
esac

cmake -S . -B build -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_PREFIX_PATH:PATH="${PREFIX}" \
    -DCMAKE_INSTALL_PREFIX:PATH="${PREFIX}" \
    -DBUILD_SHARED_LIBS:BOOL=ON \
    -DENABLE_TESTING:BOOL=ON \
    -DVTKBONE_WRAP_PYTHON:BOOL=ON \
    -DVTK_DIR:PATH="$(dirname "${vtk_configs[0]}")" \
    -DPython3_EXECUTABLE:FILEPATH="${PYTHON}" \
    -DPython3_INCLUDE_DIR:PATH="${PREFIX}/include/python${PY_VER}" \
    -DPython3_LIBRARY:FILEPATH="${python_library}" \
    -DPython3_ROOT_DIR:PATH="${PREFIX}" \
    -DPython3_FIND_STRATEGY=LOCATION \
    "${platform_flags[@]}"

cmake --build build --target install --parallel "${CPU_COUNT}"
ctest --test-dir build --output-on-failure --no-tests=error
