from importlib.metadata import distribution
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


def main():
    dist = Path("dist")
    with ZipFile(dist / "RandomnessLab-Windows-x64.zip", "w", ZIP_DEFLATED) as archive:
        archive.write(dist / "RandomnessLab.exe", "RandomnessLab.exe", compress_type=ZIP_STORED)
        archive.write("快速开始.txt")
        python = Path(sys.base_prefix)
        for source, target in (("LICENSE.txt", "Python.txt"), ("tcl/tk8.6/license.terms", "Tk.txt")):
            path = python / source
            if path.exists():
                archive.write(path, "licenses/" + target)
        for package in ("numpy", "scipy", "python-docx", "lxml", "typing-extensions", "PyInstaller"):
            library = distribution(package)
            for file in library.files or ():
                if ".dist-info/" in file.as_posix() and (
                        "/licenses/" in file.as_posix() or file.name.upper().startswith("LICENSE")):
                    root = next(i for i, part in enumerate(file.parts) if part.endswith(".dist-info"))
                    archive.write(library.locate_file(file), Path("licenses", package, *file.parts[root + 1:]))


if __name__ == "__main__":
    main()
