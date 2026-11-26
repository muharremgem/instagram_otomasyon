import json
import shutil
import subprocess
from pathlib import Path


class VideoError(RuntimeError):
    pass


def run_ffmpeg(args: list[str]) -> None:
    if shutil.which("ffmpeg") is None:
        raise VideoError("ffmpeg bulunamadı.")
    completed = subprocess.run(args, capture_output=True, text=True)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "ffmpeg hatası")[-1200:]
        raise VideoError(detail)


def probe(path: Path) -> dict:
    if shutil.which("ffprobe") is None:
        raise VideoError("ffprobe bulunamadı.")
    completed = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,format_name:stream=codec_name,codec_type,width,height,pix_fmt",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise VideoError((completed.stderr or "ffprobe hatası")[-800:])
    return json.loads(completed.stdout or "{}")


def decode_ok(path: Path) -> None:
    completed = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        raise VideoError((completed.stderr or "Video çözülemedi")[-800:])


def assert_reel(path: Path) -> dict:
    decode_ok(path)
    info = probe(path)
    streams = info.get("streams") or []
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio = next((item for item in streams if item.get("codec_type") == "audio"), None)
    duration = float((info.get("format") or {}).get("duration") or 0)
    problems = []
    if video is None or video.get("codec_name") != "h264":
        problems.append("video kodeği h264 değil")
    if video and (video.get("width"), video.get("height")) != (1080, 1920):
        problems.append(f"boyut {video.get('width')}x{video.get('height')}")
    if video and video.get("pix_fmt") != "yuv420p":
        problems.append(f"piksel biçimi {video.get('pix_fmt')}")
    if audio is None or audio.get("codec_name") != "aac":
        problems.append("aac ses yok")
    if not 20 <= duration <= 35:
        problems.append(f"süre {duration:.2f} sn")
    if problems:
        raise VideoError("Reels kontrolü geçmedi: " + ", ".join(problems))
    return {
        "path": str(path),
        "duration": round(duration, 2),
        "width": 1080,
        "height": 1920,
        "video_codec": "h264",
        "audio_codec": "aac",
        "decoded": True,
    }


def _clip_from_image(image: Path, clip: Path, frames: int) -> None:
    video_filter = (
        "scale=1296:2304:force_original_aspect_ratio=increase,crop=1296:2304,"
        "zoompan=z='min(1+0.001*on,1.08)':"
        "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s=1080x1920:fps=30,format=yuv420p"
    )
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loop",
            "1",
            "-i",
            str(image),
            "-vf",
            video_filter,
            "-frames:v",
            str(frames),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "30",
            "-b:v",
            "4500k",
            str(clip),
        ]
    )


def _bed_source(root: Path, duration: float) -> list[str]:
    bed = None
    audio_dir = root / "assets" / "audio"
    for pattern in ("bed.mp3", "bed.m4a", "bed.wav", "bed.aac"):
        candidate = audio_dir / pattern
        if candidate.exists():
            bed = candidate
            break
    if bed is not None:
        return ["-stream_loop", "-1", "-i", str(bed)]
    return [
        "-f",
        "lavfi",
        "-t",
        f"{duration:.3f}",
        "-i",
        "anoisesrc=color=pink:sample_rate=48000:amplitude=0.04",
    ]


def _mux_audio(silent: Path, output: Path, root: Path, duration: float) -> None:
    audio_filter = "lowpass=f=280,volume=0.35,aformat=sample_rates=48000:channel_layouts=stereo"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(silent),
            *_bed_source(root, duration),
            "-filter:a",
            audio_filter,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )


def reel_from_frames(frames: list[Path], output: Path, root: Path, frame_seconds: float) -> dict:
    if len(frames) < 4:
        raise VideoError("Reels için yeterli kare yok.")
    work = output.parent / f".{output.stem}-clips"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    frame_count = max(1, round(frame_seconds * 30))
    clips = []
    for index, frame in enumerate(frames, start=1):
        clip = work / f"clip-{index:02d}.mp4"
        _clip_from_image(frame, clip, frame_count)
        clips.append(clip)
    listing = work / "list.txt"
    listing.write_text(
        "".join(f"file '{clip.resolve()}'\n" for clip in clips),
        encoding="utf-8",
    )
    silent = work / "silent.mp4"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-c",
            "copy",
            str(silent),
        ]
    )
    duration = frame_seconds * len(frames)
    output.parent.mkdir(parents=True, exist_ok=True)
    _mux_audio(silent, output, root, duration)
    return assert_reel(output)


def ff_escape(text: str) -> str:
    return (
        text.replace("\\", r"\\")
        .replace(":", r"\:")
        .replace("'", r"\'")
        .replace("%", r"\%")
        .replace(",", r"\,")
    )


def compose_recording(
    recording: Path,
    captions: list[str],
    output: Path,
    root: Path,
    frame_seconds: float,
) -> dict:
    if not recording.exists():
        raise VideoError(f"Kayıt yok: {recording}")
    font = (root / "assets" / "fonts" / "Livvic-Bold.ttf").resolve()
    total = frame_seconds * len(captions)
    if not 20 <= total <= 35:
        raise VideoError(f"Kayıt şablonu süresi aralık dışında: {total:.2f}")
    filters = [
        f"[0:v]scale=920:1180:force_original_aspect_ratio=increase,crop=920:1180,fps=30,format=yuv420p[vid]",
        f"color=c=0x1a1b1e:s=1080x1920:d={total:.3f}:r=30[bg]",
        "[bg][vid]overlay=80:340:shortest=1[base]",
    ]
    current = "base"
    for index, caption in enumerate(captions):
        start = index * frame_seconds
        end = (index + 1) * frame_seconds
        nxt = f"t{index}"
        filters.append(
            f"[{current}]drawtext=fontfile='{ff_escape(str(font))}':"
            f"text='{ff_escape(caption)}':fontsize=52:fontcolor=white:"
            f"box=1:boxcolor=0x000000AA:boxborderw=24:"
            f"x=90:y=1560:line_spacing=8:enable='between(t,{start:.2f},{end:.2f})'[{nxt}]"
        )
        current = nxt
    output.parent.mkdir(parents=True, exist_ok=True)
    silent = output.with_name(output.stem + "-silent.mp4")
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(recording),
            "-filter_complex",
            ";".join(filters),
            "-map",
            f"[{current}]",
            "-t",
            f"{total:.3f}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-r",
            "30",
            str(silent),
        ]
    )
    _mux_audio(silent, output, root, total)
    silent.unlink(missing_ok=True)
    return assert_reel(output)


def find_recording(root: Path) -> Path | None:
    folder = root / "assets" / "recordings"
    files = [
        path
        for pattern in ("*.mp4", "*.mov", "*.m4v")
        for path in folder.glob(pattern)
    ]
    if not files:
        return None
    return max(files, key=lambda path: path.stat().st_mtime)
