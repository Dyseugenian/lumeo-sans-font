"""Replace freetype-py's bundled native library inside a dedicated virtualenv."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen

VERSION = "2.14.3"
DIGEST = "36bc4f1cc413335368ee656c42afca65c5a3987e8768cc28cf11ba775e785a5f"
URL = f"https://download.savannah.gnu.org/releases/freetype/freetype-{VERSION}.tar.xz"


def install():
    if sys.prefix == sys.base_prefix:
        raise SystemExit("Use a project virtual environment")
    site = Path(sysconfig.get_path("platlib"))
    windows = sys.platform == "win32"
    ext = "dll" if windows else "dylib" if sys.platform == "darwin" else "so"
    dest = site / "freetype" / ("libfreetype." + ext)
    cmake = site / "cmake/data/bin" / ("cmake.exe" if windows else "cmake")
    if not dest.is_file() or not dest.resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise SystemExit("Expected a bundled FreeType in the virtual environment")
    with TemporaryDirectory() as temp:
        root = Path(temp)
        archive = root / "source.tar.xz"
        if len(sys.argv) == 2:
            shutil.copyfile(sys.argv[1], archive)
        else:
            with urlopen(URL, timeout=90) as response:
                archive.write_bytes(response.read(8_000_000))
        if sha256(archive.read_bytes()).hexdigest() != DIGEST:
            raise SystemExit("FreeType source digest mismatch")
        with tarfile.open(archive) as tar:
            tar.extractall(root, filter="data")
        build = root / "build"
        flags = ["-DFT_DISABLE_" + lib + "=ON" for lib in
                 ("ZLIB", "BZIP2", "PNG", "HARFBUZZ", "BROTLI")]
        subprocess.run([cmake, "-S", root / f"freetype-{VERSION}", "-B", build,
                        "-DBUILD_SHARED_LIBS=ON", "-DCMAKE_BUILD_TYPE=Release", *flags], check=True)
        subprocess.run([cmake, "--build", build, "--config", "Release",
                        "--target", "freetype", "--parallel", "4"], check=True)
        binary, = build.rglob("freetype.dll" if windows else dest.name)
        pending = dest.with_suffix(".new")
        if pending.exists() or pending.is_symlink():
            raise SystemExit(f"Unexpected staging file {pending}")
        shutil.copyfile(binary, pending)
        pending.replace(dest)
    import freetype
    if ".".join(map(str, freetype.version())) != VERSION or not dest.samefile(freetype.raw.filename):
        raise SystemExit("Unexpected FreeType runtime")
    print("Verified FreeType", VERSION, dest)


if __name__ == "__main__":
    install()
