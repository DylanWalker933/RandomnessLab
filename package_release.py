from argparse import ArgumentParser
from importlib.metadata import distribution
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


def main():
    parser = ArgumentParser(description="Package the RandomnessLab Windows build.")
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    parser.add_argument("--archive-name", default="RandomnessLab-Windows-x64.zip")
    args = parser.parse_args()

    dist = args.dist
    executable = dist / "RandomnessLab.exe"
    if not executable.is_file():
        raise FileNotFoundError(f"Missing executable: {executable}")

    source_root = Path(__file__).resolve().parent
    archive_path = dist / args.archive_name
    with ZipFile(archive_path, "w", ZIP_DEFLATED) as archive:
        archive.write(executable, "RandomnessLab.exe", compress_type=ZIP_STORED)
        archive.write(source_root / "快速开始.txt", "快速开始.txt")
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
