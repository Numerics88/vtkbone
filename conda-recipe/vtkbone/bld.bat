@echo on

if not "%VS_YEAR%"=="2022" (
    echo Expected Conda to activate the Visual Studio 2022 compiler.
    exit /b 1
)
where cl.exe || exit /b 1

set "VTK_DIR="
for /d %%D in ("%LIBRARY_LIB%\cmake\vtk-*") do (
    if exist "%%~fD\vtk-config.cmake" set "VTK_DIR=%%~fD"
)
if not defined VTK_DIR (
    echo VTK CMake config was not found under "%LIBRARY_LIB%\cmake".
    exit /b 1
)

cmake -S . -B build -G Ninja ^
    -DCMAKE_BUILD_TYPE=Release ^
    -DCMAKE_PREFIX_PATH:PATH="%LIBRARY_PREFIX%" ^
    -DCMAKE_INSTALL_PREFIX:PATH="%LIBRARY_PREFIX%" ^
    -DCMAKE_C_COMPILER=cl.exe ^
    -DCMAKE_CXX_COMPILER=cl.exe ^
    -DCMAKE_WINDOWS_EXPORT_ALL_SYMBOLS:BOOL=OFF ^
    -DBUILD_SHARED_LIBS:BOOL=ON ^
    -DENABLE_TESTING:BOOL=ON ^
    -DVTKBONE_WRAP_PYTHON:BOOL=ON ^
    -DVTK_DIR:PATH="%VTK_DIR%" ^
    -DPython3_EXECUTABLE:FILEPATH="%PYTHON%" ^
    -DPython3_INCLUDE_DIR:PATH="%PREFIX%\include" ^
    -DPython3_LIBRARY:FILEPATH="%PREFIX%\libs\python%CONDA_PY%.lib" ^
    -DPython3_ROOT_DIR:PATH="%PREFIX%" ^
    -DPython3_FIND_REGISTRY=NEVER
if errorlevel 1 exit /b 1

cmake --build build --target install --parallel %CPU_COUNT%
if errorlevel 1 exit /b 1

:: VTK's wrapper install path is relative to the library prefix.
move "%LIBRARY_BIN%\Lib\site-packages\vtkbone" "%SP_DIR%\vtkbone"
if errorlevel 1 exit /b 1
if not exist "%SP_DIR%\vtkbone\*.pyd" exit /b 1

ctest --test-dir build --output-on-failure --no-tests=error
if errorlevel 1 exit /b 1
