#!/usr/bin/env python3

import json
import subprocess
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).parents[1]


def run_script(script_name, arguments, working_directory):
    return subprocess.run(
        [REPO_ROOT / script_name, *arguments],
        cwd=working_directory,
        text=True,
        timeout=10,
        check=False,
    )


def read_script_log(script_name, working_directory):
    return (working_directory / f"{script_name}-stderrout.txt").read_text()


def test_multiplex_validates_only_supported_interval_parameters():
    multiplex = json.loads((REPO_ROOT / "multiplex.json").read_text())
    defaults = {
        default["arg"]: default["vals"]
        for default in multiplex["presets"]["defaults"]
    }

    assert defaults["turbostat-interval"] == ["10"]
    assert multiplex["validations"]["positive_integer"]["args"] == [
        "turbostat-interval",
        "perf-bucket-ms",
    ]


def test_start_accepts_turbostat_interval(tmp_path):
    result = run_script(
        "kerneltools-start", ["--subtools", "", "--turbostat-interval", "5"], tmp_path
    )

    assert result.returncode == 0
    log = read_script_log("kerneltools-start", tmp_path)
    assert "setting turbostat_interval=5" in log
    assert "effective turbostat interval: 5 seconds" in log


def test_stop_ignores_start_only_turbostat_interval(tmp_path):
    (tmp_path / "kerneltools-pids.txt").touch()
    result = run_script(
        "kerneltools-stop", ["--subtools", "", "--turbostat-interval", "5"], tmp_path
    )

    assert result.returncode == 0
    log = read_script_log("kerneltools-stop", tmp_path)
    assert "ignoring --turbostat-interval during stop" in log
    assert "effective turbostat interval" not in log


@pytest.mark.parametrize("script_name", ["kerneltools-start", "kerneltools-stop"])
@pytest.mark.parametrize("arguments", [["--interval=10"], ["--interval", "10"]])
def test_interval_is_not_a_script_option(script_name, arguments, tmp_path):
    result = run_script(script_name, arguments, tmp_path)

    assert result.returncode != 0
    assert "unrecognized option '--interval" in read_script_log(script_name, tmp_path)


@pytest.mark.parametrize("script_name", ["kerneltools-start", "kerneltools-stop"])
def test_missing_turbostat_interval_value_fails(script_name, tmp_path):
    result = run_script(script_name, ["--turbostat-interval"], tmp_path)

    assert result.returncode != 0
    assert "requires an argument" in read_script_log(script_name, tmp_path)


@pytest.mark.parametrize(
    "interval_value",
    [
        "--perf-bucket-ms=5000",
        "",
        "0",
        "00",
        "-1",
        "1.5",
        "abc",
    ],
)
@pytest.mark.parametrize("script_name", ["kerneltools-start", "kerneltools-stop"])
def test_invalid_turbostat_interval_value_fails(
    script_name, interval_value, tmp_path
):
    result = run_script(script_name, ["--turbostat-interval", interval_value], tmp_path)

    assert result.returncode != 0
    assert "--turbostat-interval must be a positive integer" in read_script_log(
        script_name, tmp_path
    )


@pytest.mark.parametrize("script_name", ["kerneltools-start", "kerneltools-stop"])
def test_scripts_accept_rickshaw_shared_parameter_list(script_name, tmp_path):
    if script_name == "kerneltools-stop":
        (tmp_path / "kerneltools-pids.txt").touch()
    arguments = [
        "--subtools",
        "",
        "--record-opts",
        "-e cycles",
        "--turbostat-interval",
        "5",
        "--perf-bucket-ms",
        "4000",
        "--base-freq",
        "enable",
        "--turbo-freq",
        "enable",
        "--core-power",
        "enable",
        "--trace-cmd-record-opts",
        "-e sched",
        "--sysfs-trace-setup",
        "setup-command",
        "--sysfs-trace-cleanup",
        "cleanup-command",
        "--sysfs-trace-collection",
        "system",
        "--perf-gen-local-report",
    ]

    result = run_script(script_name, arguments, tmp_path)

    assert result.returncode == 0
    log = read_script_log(script_name, tmp_path)
    if script_name == "kerneltools-start":
        assert "ignoring --sysfs-trace-cleanup during start" in log
        assert "ignoring --sysfs-trace-collection during start" in log
        assert "ignoring --perf-gen-local-report during start" in log
    else:
        assert "ignoring --record-opts during stop" in log
        assert "ignoring --base-freq during stop" in log
        assert "ignoring --turbo-freq during stop" in log
        assert "ignoring --core-power during stop" in log
        assert "ignoring --turbostat-interval during stop" in log
        assert "ignoring --sysfs-trace-setup during stop" in log
        assert "ignoring --trace-cmd-record-opts during stop" in log
