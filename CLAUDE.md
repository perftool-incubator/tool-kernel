# Kerneltools

## Purpose
Wrapper scripts for Linux kernel profiling tools (perf, turbostat, intel-speed-select, trace-cmd, sysfs-trace). Collects kernel-level performance data during benchmark execution.

## Languages
- Bash: start/stop scripts (`kerneltools-start`, `kerneltools-stop`)
- Python: `boot_to_epoch.py` — time conversion utility for perf time range filtering

## Key Files
| File | Purpose |
|------|---------|
| `kerneltools-start` | Launches configured subtools with parameters for turbostat interval, recording options, frequencies |
| `kerneltools-stop` | Kills collectors, generates perf archives and reports, trace-cmd reports, compresses output with xz |
| `kerneltools-post-process.py` | CDM post-processor for turbostat and perf-record output |
| `boot_to_epoch.py` | Converts between boot time and Unix epoch for perf time filtering |
| `rickshaw.json` | Rickshaw integration: endpoint allow/block lists, file deployment, post-process script |
| `workshop.json` | Engine image build: distro packages and kernel source compilation for perf/turbostat |
| `tool-metadata.json` | Machine-readable description, subtool list, and CDM-indexed status (consumed by `crucible tools list`) |
| `multiplex.json` | Parameter validation rules and `defaults` preset for multiplex (mirrors benchmark `multiplex.json`) |

## Configuration
- `--subtools <list>` — Comma-separated subtools (default: `turbostat`)
- `--turbostat-interval <seconds>` — Turbostat collection interval (default: `10`); does not affect perf bucketing
- `--perf-bucket-ms <ms>` — Width of the perf-record CDM time buckets (default: `3000`)
- `--record-opts`, `--trace-cmd-record-opts` — Extra options for perf/trace-cmd
- `--base-freq`, `--turbo-freq`, `--core-power` — Turbostat frequency/power settings
- `--sysfs-trace-setup`, `--sysfs-trace-cleanup` — Setup/cleanup commands for sysfs-trace
- Run files must use `turbostat-interval`; the former `interval` parameter fails multiplex validation and affects neither perf bucketing nor stop-time processing
- Rickshaw sends every enabled tool parameter to both start and stop; each script accepts the complete shared list and ignores opposite-phase options

## Conventions
- Primary branch is `master`
- Runs as a profiler tool on master/worker/profiler roles, blocked on client/server
- Standard Bash modelines and 4-space indentation
- CDM post-processing via `kerneltools-post-process.py` (turbostat and perf-record metrics)
- Perf CDM metrics use source `perf-record`; supported report events map to
  `cpu-cycles`, `cpu-instructions`, `cpu-branch-instructions`,
  `cpu-branch-misses`, `cpu-cache-references`, and `cpu-cache-misses`.
  Unless the user supplies `-e`/`--event`, perf collects
  `cycles,instructions,branch-instructions,branch-misses,cache-misses`.
  Breakouts include `function`, `cpu`, `cmd`,
  `package`, `die`, `core`, `thread`, and shared-cache domains. The collector
  persists boot time, captures sysfs CPU topology, and records the configured
  CDM bucket width at start (in `kerneltools-boot-time.txt`,
  `kerneltools-cpu-topology.txt`, and `kerneltools-perf-bucket.txt`
  respectively), generates a perf report with a time quantum
  matching the configured CDM bucket width at stop, and the
  controller sums raw periods separately for each supported
  event into `perf-bucket-ms`-wide buckets.
  Unsupported events are skipped. Missing function/CPU/cmd buckets are omitted
  rather than zero-filled.
