"""Audio mix (narration + music with ducking) and mux into the video (technical design §3.6)."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from framedown.encode.ffmpeg import run_ffmpeg
from framedown.media.video import input_args
from framedown.spec.errors import FormatError
from framedown.spec.models import Clip, Diagnostic, Music
from framedown.tts.base import SAMPLE_RATE

FORMAT = f"aresample={SAMPLE_RATE},aformat=sample_fmts=fltp:channel_layouts=mono"
DUCK = "sidechaincompress=threshold=0.02:ratio=8:attack=20:release=300"


def _samples(seconds: float) -> int:
    return round(seconds * SAMPLE_RATE)


def mix_graph(clips: Sequence[Clip], music: Music | None, duration: float) -> str:
    """ffmpeg ``-filter_complex`` graph: inputs are the clips in order, then the looped music."""
    total = _samples(duration)
    end = f"apad=whole_len={total},atrim=end_sample={total}"
    parts: list[str] = []
    for i, clip in enumerate(clips):
        gain = f",volume={clip.volume:g}" if clip.volume != 1 else ""
        parts.append(f"[{i}:a]{FORMAT}{gain},adelay=delays={_samples(clip.start)}S:all=1[n{i}]")
    narration = ""
    if clips:
        labels = "".join(f"[n{i}]" for i in range(len(clips)))
        parts.append(f"{labels}amix=inputs={len(clips)}:normalize=0:duration=longest,{end}[narr]")
        narration = "[narr]"
    if music is None:
        parts.append(f"{narration}anull[out]" if clips else f"anullsrc=r={SAMPLE_RATE}:cl=mono,{end}[out]")
        return ";".join(parts)
    fade = min(music.fade_out, duration)
    parts.append(
        f"[{len(clips)}:a]{FORMAT},atrim=end_sample={total},{end},volume={music.volume:g},"
        f"afade=t=out:st={duration - fade:.6f}:d={fade:.6f}[mus]"
    )
    if not clips:
        parts.append("[mus]anull[out]")
        return ";".join(parts)
    parts.append("[narr]asplit=2[voice][key]")
    parts.append(f"[mus][key]{DUCK}[ducked]")
    parts.append(f"[voice][ducked]amix=inputs=2:normalize=0:duration=first,{end}[out]")
    return ";".join(parts)


def mix_audio(
    clips: Sequence[Clip],
    *,
    duration: float,
    output: Path,
    music: Music | None = None,
    music_path: Path | None = None,
) -> Path:
    """Write the full soundtrack as a 48 kHz mono PCM16 WAV of exactly ``duration`` seconds."""
    args: list[str] = []
    for clip in clips:
        if clip.kind == "video-audio":  # a clip's sound: seek to its offset, keep its duration
            args += ["-ss", f"{clip.offset:.6f}", "-t", f"{clip.duration:.6f}", *input_args(Path(clip.src))]
        else:
            args += ["-protocol_whitelist", "file", "-i", clip.src]
    if music is not None:
        if music_path is None:
            raise ValueError("music_path is required with music")
        args += ["-stream_loop", "-1", "-protocol_whitelist", "file", "-i", str(music_path)]
    args += ["-filter_complex", mix_graph(clips, music, duration), "-map", "[out]"]
    args += ["-c:a", "pcm_s16le", "-ar", str(SAMPLE_RATE), "-ac", "1", str(output)]
    run_ffmpeg(args)
    return output


def audio_codec_args(output: Path) -> list[str]:
    if output.suffix.lower() == ".webm":
        return ["-c:a", "libopus", "-b:a", "128k", "-ar", str(SAMPLE_RATE)]
    return ["-c:a", "aac", "-b:a", "192k", "-ar", str(SAMPLE_RATE)]


def mux_audio(video: Path, audio: Path, output: Path, *, duration: float) -> Path:
    """Copy the video stream and add one encoded audio stream trimmed to ``duration``."""
    args = ["-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy"]
    args += audio_codec_args(output)
    if output.suffix.lower() in {".mp4", ".mov"}:
        args += ["-movflags", "+faststart"]
    args += ["-t", f"{duration:.6f}", str(output)]
    try:
        run_ffmpeg(args)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return output


ISO639_2 = {
    "ar": "ara", "ca": "cat", "cs": "ces", "da": "dan", "de": "deu", "el": "ell", "en": "eng",
    "es": "spa", "eu": "eus", "fi": "fin", "fr": "fra", "gl": "glg", "he": "heb", "hi": "hin",
    "hu": "hun", "id": "ind", "it": "ita", "ja": "jpn", "ko": "kor", "nl": "nld", "no": "nor",
    "pl": "pol", "pt": "por", "ro": "ron", "ru": "rus", "sv": "swe", "th": "tha", "tr": "tur",
    "uk": "ukr", "vi": "vie", "zh": "zho",
}  # fmt: skip
TRACK_SUBTITLES = {".mp4": "mov_text", ".mov": "mov_text", ".mkv": "srt"}


def iso639_2(lang: str) -> str:
    """ISO 639-2 code for stream metadata (``und`` when unknown)."""
    return ISO639_2.get(lang.split("-", 1)[0].lower(), "und")


@dataclass(frozen=True)
class Track:
    lang: str
    audio: Path
    subtitles: Path | None


def mux_tracks(video: Path, tracks: Sequence[Track], output: Path, *, duration: float) -> Path:
    """One video stream plus, per language, an audio and (if any) a subtitle stream (REQ-ENC-005)."""
    ext = output.suffix.lower()
    if ext not in TRACK_SUBTITLES:
        raise FormatError(
            [
                Diagnostic(
                    code="FD-E013",
                    severity="error",
                    message=f"mode tracks writes .mp4 or .mkv, not {ext or output.name!r}",
                )
            ]
        )
    args = ["-i", str(video)]
    for track in tracks:
        args += ["-i", str(track.audio)]
    subtitled = [t for t in tracks if t.subtitles is not None]
    for track in subtitled:
        args += ["-i", str(track.subtitles)]
    args += ["-map", "0:v:0"]
    args += [arg for i in range(len(tracks)) for arg in ("-map", f"{i + 1}:a:0")]
    args += [arg for j in range(len(subtitled)) for arg in ("-map", f"{len(tracks) + 1 + j}:0")]
    args += ["-c:v", "copy", *audio_codec_args(output), "-c:s", TRACK_SUBTITLES[ext]]
    for i, track in enumerate(tracks):
        args += [f"-metadata:s:a:{i}", f"language={iso639_2(track.lang)}"]
        args += [f"-disposition:a:{i}", "default" if i == 0 else "0"]
    for j, track in enumerate(subtitled):
        args += [f"-metadata:s:s:{j}", f"language={iso639_2(track.lang)}"]
    if ext in {".mp4", ".mov"}:
        args += ["-movflags", "+faststart"]
    args += ["-t", f"{duration:.6f}", str(output)]
    try:
        run_ffmpeg(args)
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    return output
