import os
import re
import shutil
from pathlib import Path


library_prefix = Path(os.environ["LIBRARY_PREFIX"])
destination = Path(os.environ["SP_DIR"]) / "vtkbone"

# VTK 9.4 uses lib/site-packages. VTK 9.3 uses bin/Lib/site-packages.
staging_dirs = (
    library_prefix / "lib" / "site-packages" / "vtkbone",
    library_prefix / "bin" / "Lib" / "site-packages" / "vtkbone",
)
source = next((path for path in staging_dirs if any(path.glob("*.pyd"))), None)
if source is None or not (source / "__init__.py").is_file():
    raise SystemExit(f"Could not find the installed vtkbone Python package in {staging_dirs}")
if destination.exists():
    raise SystemExit(f"The vtkbone Python package destination already exists: {destination}")

targets = library_prefix / "CMake" / "vtkbonePython-targets-release.cmake"
old_path = source.relative_to(library_prefix).as_posix()
new_path = Path(os.path.relpath(destination, library_prefix)).as_posix()
config, replacements = re.subn(
    re.escape(f"${{_IMPORT_PREFIX}}/{old_path}/"),
    f"${{_IMPORT_PREFIX}}/{new_path}/",
    targets.read_text(encoding="utf-8"),
    flags=re.IGNORECASE,
)
if not replacements:
    raise SystemExit(f"Could not find the vtkbone Python package path in {targets}")

shutil.move(source, destination)
targets.write_text(config, encoding="utf-8")
