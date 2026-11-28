"""The dependency-free browser runtime (`fd.js`), loaded as a package resource."""

from importlib.resources import files


def runtime_source() -> str:
    return (files(__name__) / "fd.js").read_text(encoding="utf-8")
