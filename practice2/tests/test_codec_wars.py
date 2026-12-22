import json

from codec_wars import (
    CODECS,
    build_encode_command,
    build_vmaf_filter,
    read_vmaf_mean,
)


def test_benchmark_command_uses_common_video_bitrate_and_no_audio(tmp_path):
    source = tmp_path / "bbb.mp4"
    output = tmp_path / "vp9.webm"

    command = build_encode_command(
        source,
        output,
        CODECS[1],
        duration_seconds=20,
        target_kbps=2000,
        pass_number=2,
        pass_logfile=tmp_path / "vp9_pass",
    )

    assert command[command.index("-b:v") + 1] == "2000k"
    assert command[command.index("-t") + 1] == "20"
    assert "-an" in command
    assert command[command.index("-vf") + 1] == (
        "setpts=PTS-STARTPTS,fps=30,setpts=PTS-STARTPTS"
    )
    assert command[-1] == str(output)
    assert command[command.index("-pass") + 1] == "2"


def test_read_vmaf_mean_extracts_pooled_score(tmp_path):
    log_path = tmp_path / "vmaf.json"
    log_path.write_text(
        json.dumps({"pooled_metrics": {"vmaf": {"mean": 94.25}}}),
        encoding="utf-8",
    )

    assert read_vmaf_mean(log_path) == 94.25


def test_vmaf_filter_normalizes_both_streams_to_same_frame_timeline(tmp_path):
    filter_graph = build_vmaf_filter(20, tmp_path / "vmaf.json")

    assert filter_graph.count("fps=30") == 2
    assert filter_graph.count("setpts=PTS-STARTPTS") == 4
    assert "[dist][ref]libvmaf" in filter_graph
