"""Benchmark video codecs at a common bitrate and compare with FFmpeg VMAF."""

import argparse
import csv
import json
import math
import os
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass
from html import escape
from pathlib import Path


PRACTICE_DIR = Path(__file__).resolve().parent
DEFAULT_SOURCE = (
    PRACTICE_DIR.parent
    / "Seminar2"
    / "data"
    / "bbb_sunflower_1080p_30fps_normal.mp4"
)
DEFAULT_REPORT_DIR = PRACTICE_DIR / "reports" / "codec-wars"
FRAME_RATE = 30


@dataclass(frozen=True)
class Codec:
    name: str
    encoder: str
    extension: str
    speed_setting: str
    options: tuple[str, ...]


CODECS = (
    Codec("VP8", "libvpx", "webm", "cpu-used 4", ("-deadline", "good", "-cpu-used", "4")),
    Codec("VP9", "libvpx-vp9", "webm", "cpu-used 4", ("-deadline", "good", "-cpu-used", "4")),
    Codec("H.265", "libx265", "mp4", "preset fast", ("-preset", "fast")),
    Codec("AV1", "libaom-av1", "mkv", "cpu-used 8", ("-cpu-used", "8")),
)


@dataclass(frozen=True)
class Result:
    codec: str
    encoder: str
    speed_setting: str
    target_video_kbps: int
    encoding_seconds: float
    file_size_bytes: int
    duration_seconds: float
    actual_file_kbps: float
    vmaf_mean: float


def build_encode_command(
    source: Path,
    output: Path,
    codec: Codec,
    *,
    duration_seconds: float,
    target_kbps: int,
    pass_number: int,
    pass_logfile: Path,
    ffmpeg: str = "ffmpeg",
) -> list[str]:
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(source),
        "-t",
        str(duration_seconds),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"setpts=PTS-STARTPTS,fps={FRAME_RATE},setpts=PTS-STARTPTS",
        "-c:v",
        codec.encoder,
        "-b:v",
        f"{target_kbps}k",
        *codec.options,
        "-pix_fmt",
        "yuv420p",
        "-passlogfile",
        str(pass_logfile),
        "-pass",
        str(pass_number),
    ]
    if pass_number == 1:
        command.extend(["-f", "null", os.devnull])
    else:
        command.append(str(output))
    return command


def read_vmaf_mean(log_path: Path) -> float:
    metrics = json.loads(log_path.read_text(encoding="utf-8"))
    mean = float(metrics["pooled_metrics"]["vmaf"]["mean"])
    if not math.isfinite(mean) or not 0 <= mean <= 100:
        raise ValueError(f"Invalid VMAF mean in {log_path}: {mean}")
    return mean


def build_vmaf_filter(duration_seconds: float, log_path: Path) -> str:
    return (
        f"[0:v]setpts=PTS-STARTPTS,fps={FRAME_RATE},"
        "setpts=PTS-STARTPTS[dist];"
        f"[1:v]trim=start=0:duration={duration_seconds},"
        f"setpts=PTS-STARTPTS,fps={FRAME_RATE},setpts=PTS-STARTPTS[ref];"
        "[dist][ref]libvmaf=model=version=vmaf_v0.6.1:"
        f"log_fmt=json:log_path={log_path.name}:n_threads=4:shortest=1"
    )


def measure_vmaf(
    distorted_path: Path,
    reference_path: Path,
    log_path: Path,
    *,
    duration_seconds: float,
    ffmpeg: str = "ffmpeg",
    timeout_seconds: int = 600,
) -> float:
    command = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(distorted_path),
        "-i",
        str(reference_path),
        "-filter_complex",
        build_vmaf_filter(duration_seconds, log_path),
        "-an",
        "-f",
        "null",
        "-",
    ]
    subprocess.run(
        command,
        cwd=log_path.parent,
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout_seconds,
    )
    return read_vmaf_mean(log_path)


def probe_duration(path: Path, *, ffprobe: str = "ffprobe") -> float:
    result = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    duration = float(json.loads(result.stdout)["format"]["duration"])
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError(f"Invalid video duration for {path}: {duration}")
    return duration


def benchmark_codec(
    source: Path,
    codec: Codec,
    *,
    duration_seconds: float,
    target_kbps: int,
    work_dir: Path,
    ffmpeg: str = "ffmpeg",
    ffprobe: str = "ffprobe",
) -> Result:
    output = work_dir / f"{codec.name.lower().replace('.', '')}.{codec.extension}"
    pass_logfile = work_dir / f"{codec.name.lower().replace('.', '')}_pass"
    start = time.perf_counter()
    for pass_number in (1, 2):
        command = build_encode_command(
            source,
            output,
            codec,
            duration_seconds=duration_seconds,
            target_kbps=target_kbps,
            pass_number=pass_number,
            pass_logfile=pass_logfile,
            ffmpeg=ffmpeg,
        )
        subprocess.run(
            command,
            check=True,
            capture_output=True,
            text=True,
            timeout=1800,
        )
    encoding_seconds = time.perf_counter() - start

    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"{codec.name} encoder produced no output")

    output_duration = probe_duration(output, ffprobe=ffprobe)
    size_bytes = output.stat().st_size
    vmaf_mean = measure_vmaf(
        output,
        source,
        work_dir / f"{codec.name.lower().replace('.', '')}_vmaf.json",
        duration_seconds=duration_seconds,
        ffmpeg=ffmpeg,
    )
    return Result(
        codec=codec.name,
        encoder=codec.encoder,
        speed_setting=codec.speed_setting,
        target_video_kbps=target_kbps,
        encoding_seconds=encoding_seconds,
        file_size_bytes=size_bytes,
        duration_seconds=output_duration,
        actual_file_kbps=size_bytes * 8 / output_duration / 1000,
        vmaf_mean=vmaf_mean,
    )


def format_size_mib(size_bytes: int) -> float:
    return size_bytes / (1024 * 1024)


def write_results(results: list[Result], report_dir: Path) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "results.json").write_text(
        json.dumps([asdict(result) for result in results], indent=2),
        encoding="utf-8",
    )
    with (report_dir / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(asdict(results[0])))
        writer.writeheader()
        writer.writerows(asdict(result) for result in results)
    write_chart(results, report_dir / "codec_wars_chart.svg")


def write_chart(results: list[Result], path: Path) -> None:
    width, height = 920, 560
    left, right, top, bottom = 90, 790, 70, 445
    max_time = max(result.encoding_seconds for result in results)
    x_max = max(1, math.ceil(max_time / 10) * 10)
    x = lambda seconds: left + seconds / x_max * (right - left)
    y = lambda score: bottom - score / 100 * (bottom - top)
    colors = ("#2563eb", "#16a34a", "#ea580c", "#9333ea")
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<text x="460" y="35" text-anchor="middle" font-family="sans-serif" font-size="21" font-weight="bold">VMAF quality vs encoding time</text>',
    ]
    for score in range(0, 101, 20):
        cy = y(score)
        elements.extend(
            [
                f'<line x1="{left}" y1="{cy:.1f}" x2="{right}" y2="{cy:.1f}" stroke="#d1d5db"/>',
                f'<text x="{left - 12}" y="{cy + 5:.1f}" text-anchor="end" font-family="sans-serif" font-size="13">{score}</text>',
            ]
        )
    tick_step = max(1, math.ceil(x_max / 5))
    for seconds in range(0, x_max + 1, tick_step):
        cx = x(seconds)
        elements.extend(
            [
                f'<line x1="{cx:.1f}" y1="{top}" x2="{cx:.1f}" y2="{bottom}" stroke="#e5e7eb"/>',
                f'<text x="{cx:.1f}" y="{bottom + 22}" text-anchor="middle" font-family="sans-serif" font-size="13">{seconds}</text>',
            ]
        )
    elements.extend(
        [
            f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#111827" stroke-width="2"/>',
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#111827" stroke-width="2"/>',
            f'<text x="{(left + right) / 2}" y="505" text-anchor="middle" font-family="sans-serif" font-size="15">Encode time (seconds; lower is faster)</text>',
            f'<text x="25" y="{(top + bottom) / 2}" transform="rotate(-90 25 {(top + bottom) / 2})" text-anchor="middle" font-family="sans-serif" font-size="15">Mean VMAF (higher is better)</text>',
        ]
    )
    for index, result in enumerate(results):
        cx, cy = x(result.encoding_seconds), y(result.vmaf_mean)
        color = colors[index % len(colors)]
        label = f"{result.codec} · {format_size_mib(result.file_size_bytes):.2f} MiB"
        elements.extend(
            [
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="{color}" stroke="white" stroke-width="2"/>',
                f'<text x="{cx + 12:.1f}" y="{cy - 8:.1f}" font-family="sans-serif" font-size="14" fill="{color}">{escape(label)}</text>',
            ]
        )
    elements.extend(
        [
            f'<text x="460" y="540" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#4b5563">{results[0].duration_seconds:g} s BBB · video-only · {results[0].target_video_kbps:,} kbps target · label shows output size</text>',
            "</svg>",
        ]
    )
    path.write_text("\n".join(elements), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--duration", type=float, default=20.0)
    parser.add_argument("--target-kbps", type=int, default=2000)
    parser.add_argument("--report-dir", type=Path, default=DEFAULT_REPORT_DIR)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--ffprobe", default="ffprobe")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = args.source.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Source video not found: {source}")
    if args.duration <= 0 or args.target_kbps <= 0:
        raise ValueError("Duration and target bitrate must be positive")

    results = []
    with tempfile.TemporaryDirectory(prefix="codec_wars_") as temp_directory:
        work_dir = Path(temp_directory)
        for codec in CODECS:
            print(f"Encoding {codec.name} at {args.target_kbps} kbps...", flush=True)
            results.append(
                benchmark_codec(
                    source,
                    codec,
                    duration_seconds=args.duration,
                    target_kbps=args.target_kbps,
                    work_dir=work_dir,
                    ffmpeg=args.ffmpeg,
                    ffprobe=args.ffprobe,
                )
            )
            result = results[-1]
            print(
                f"  {result.encoding_seconds:.2f} s, "
                f"{format_size_mib(result.file_size_bytes):.2f} MiB, "
                f"VMAF {result.vmaf_mean:.2f}",
                flush=True,
            )

    write_results(results, args.report_dir)
    print(f"Results written to {args.report_dir.resolve()}")


if __name__ == "__main__":
    main()
