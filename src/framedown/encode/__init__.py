"""Encoding with ffmpeg (ADR-003)."""

from framedown.encode.ffmpeg import FrameEncoder, find_ffmpeg, find_ffprobe, run_ffmpeg, video_output_args

__all__ = ["FrameEncoder", "find_ffmpeg", "find_ffprobe", "run_ffmpeg", "video_output_args"]
