"""Text-to-speech engines (`framedown.tts` entry points)."""

from framedown.tts.base import SAMPLE_RATE, Speech, TTSEngine, Voice
from framedown.tts.registry import get_engine, select_engine

__all__ = ["SAMPLE_RATE", "Speech", "TTSEngine", "Voice", "get_engine", "select_engine"]
