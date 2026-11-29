"""Structural similarity on grayscale frames (NumPy only; PNG decoding via ffmpeg)."""

import subprocess
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from framedown.encode import find_ffmpeg
from tests.helpers.png import png_size

Gray = NDArray[np.float64]


def decode_gray(png: bytes) -> Gray:
    width, height = png_size(png)
    raw = subprocess.run(
        [str(find_ffmpeg()), "-v", "error", "-i", "-", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        input=png,
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(height, width).astype(np.float64)


def _box(img: Gray, k: int) -> Gray:
    """Mean over k×k windows (valid region) using an integral image."""
    s = np.pad(img, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (s[k:, k:] - s[:-k, k:] - s[k:, :-k] + s[:-k, :-k]) / (k * k)


def ssim(a: Gray, b: Gray, *, window: int = 8) -> float:
    if a.shape != b.shape:
        return 0.0
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a, mu_b = _box(a, window), _box(b, window)
    var_a = _box(a * a, window) - mu_a**2
    var_b = _box(b * b, window) - mu_b**2
    cov = _box(a * b, window) - mu_a * mu_b
    num = (2 * mu_a * mu_b + c1) * (2 * cov + c2)
    den = (mu_a**2 + mu_b**2 + c1) * (var_a + var_b + c2)
    return float((num / den).mean())


def ssim_png(a: bytes, b: bytes) -> float:
    return ssim(decode_gray(a), decode_gray(b))


def ssim_files(a: Path, b: Path) -> float:
    return ssim_png(a.read_bytes(), b.read_bytes())
