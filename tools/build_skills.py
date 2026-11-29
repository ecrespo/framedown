"""Build the skill variants under skills/ (REQ-SKL-005, REQ-SKL-007).

Copies the references of the skill bundled in the package into every variant and writes
skills/claude-desktop/framedown.zip (sorted entries, fixed timestamps: the same input gives the
same bytes). With --check nothing is written; stale files are listed and the exit code is 1.

Usage: python tools/build_skills.py [--check] [--skills DIR]
"""

import argparse
import io
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLED = ROOT / "src" / "framedown" / "skills" / "framedown"
VARIANTS = ("claude-code", "claude-desktop", "general")
ZIP_VARIANT = "claude-desktop"
_EPOCH = (1980, 1, 1, 0, 0, 0)


def _files(folder: Path) -> dict[str, bytes]:
    if not folder.is_dir():
        return {}
    return {
        p.relative_to(folder).as_posix(): p.read_bytes()
        for p in sorted(folder.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts
    }


def expected(skills: Path, variant: str) -> dict[str, bytes]:
    """The files of ``skills/<variant>/framedown`` once its references match the bundled skill."""
    own = {k: v for k, v in _files(skills / variant / "framedown").items() if not k.startswith("references/")}
    refs = {f"references/{k}": v for k, v in _files(BUNDLED / "references").items()}
    return dict(sorted({**own, **refs}.items()))


def zip_bytes(entries: dict[str, bytes], top: str = "framedown") -> bytes:
    """A deterministic zip with every entry under ``top/``."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(f"{top}/{name}", date_time=_EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def changes(skills: Path) -> dict[Path, bytes | None]:
    """Paths whose content differs from what the build produces (``None`` = delete)."""
    out: dict[Path, bytes | None] = {}
    for variant in VARIANTS:
        folder = skills / variant / "framedown"
        want, have = expected(skills, variant), _files(folder)
        for name in sorted(set(want) | set(have)):
            if want.get(name) != have.get(name):
                out[folder / name] = want.get(name)
    archive = skills / ZIP_VARIANT / "framedown.zip"
    data = zip_bytes(expected(skills, ZIP_VARIANT))
    if not archive.is_file() or archive.read_bytes() != data:
        out[archive] = data
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the skill variants under skills/.")
    parser.add_argument("--check", action="store_true", help="list stale files, write nothing")
    parser.add_argument("--skills", type=Path, default=ROOT / "skills", help="skills folder")
    args = parser.parse_args(argv)
    skills = args.skills.resolve()
    todo = changes(skills)
    for path, data in todo.items():
        name = path.relative_to(skills).as_posix()
        if args.check:
            print(f"stale: {name}")
        elif data is None:
            path.unlink()
            print(f"removed: {name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(f"wrote: {name}")
    return 1 if args.check and todo else 0


if __name__ == "__main__":
    sys.exit(main())
