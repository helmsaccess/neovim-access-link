"""Run guided cases using the local Hyper-V console and a calibrated guest capture endpoint."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from audit_result import verify_desktop_observations, verify_d1_actions, verify_serial_log, verify_wasapi_transfer
from guided_jobs import AUDIO, DESKTOP, jobs
from hyperv_transport import HypervTransport, check_desktop
from run_c1_audio import verify_recording as verify_completion
from run_external_diagnostic_audio import verify_recording as verify_diagnostics
import run_focus_test as focus
from run_guided_suite import exclusive_guest, read_json, require, verify_case


ENDPOINT = "CABLE Output (VB-Audio Virtual Cable)"


def local_script(workspace, name):
    script = (workspace / name).resolve(strict=True)
    require(script.is_relative_to(workspace) and script.suffix.lower() == ".ps1" and script.is_file(),
            "The Hyper-V helper must be a PowerShell script in the lab workspace")
    return script


def run_desktop_driver(arguments):
    original = sys.argv
    try:
        sys.argv = ["run_focus_test.py", *map(str, arguments)]
        return focus.main()
    finally:
        sys.argv = original


def desktop_case(case, transport, checkout, tools, addon, output, reuse, candidate):
    ids = []

    def drive_run(run_id, media, *, wasapi=False):
        ids.append(run_id)
        return transport.run_media(run_id, media, wasapi=wasapi)

    focus.run_media = drive_run
    for job in jobs(case, addon=addon, checkout=checkout, tools=tools, output=output, reuse=reuse):
        require(job.script == "run_focus_test.py", f"Unexpected Hyper-V desktop driver for {case}")
        require(not run_desktop_driver(job.arguments), f"{case} failed in the Windows guest: {ids}")
        time.sleep(2)

    verify_case(case, ids, focus.ROOT, output, candidate["sha256"])
    logs = [verify_serial_log(focus.ROOT, run_id, candidate) for run_id in ids]
    reports = [read_json(focus.ROOT / f"run-{run_id}.json") for run_id in ids]
    verify_desktop_observations(case, checkout, reports, logs)
    return ids


def audio_options(case, tools, muted):
    references = tools["references"]
    if case.startswith("C"):
        options = {"c1_tools": (tools["node"], tools["pyright"], references), "c1_muted": muted}
        if case in {"C2", "C3"}:
            options["completion_tools"] = (
                "cmp" if case == "C2" else "blink", tools["completionPlugins"], tools["providerGitBin"],
            )
        return options
    lint, git = tools["lint"], tools["providerGitBin"]
    if case == "D1":
        return {"c1_tools": (tools["node"], tools["pyright"], references),
                "d1_tools": (tools["ruff"], lint, git), "d1_muted": muted}
    options = {"external_diagnostics_muted": muted}
    if case == "D3":
        options["clang_tools"] = (tools["clangTidy"], lint, git, references)
    else:
        options["markdown_tools"] = (tools["node"], tools["markdownModules"], lint, git, references)
    return options


def verify_audio_run(case, workspace, run_id, candidate, references, *, muted):
    guest = read_json(workspace / f"run-{run_id}.json")
    require(guest["candidate"] == candidate and guest["ok"] and guest["guestCleanupCompleted"]
            and guest["steps"] and guest["steps"][0].startswith(case.lower() + "_"),
            f"{case}: guest result, cleanup, or package provenance failed in {run_id}")
    log = verify_serial_log(workspace, run_id, candidate)
    require(log.count(f"NAL_SETUP capture endpoint {ENDPOINT}") == 1,
            f"{case}: guest capture did not identify the virtual cable output")
    transfer = guest["wasapiCapture"]
    recording = verify_wasapi_transfer(workspace, run_id, transfer, log)
    with recording.open("rb") as stream:
        require(hashlib.file_digest(stream, "sha256").hexdigest() == transfer["sha256"],
                f"{case}: WAV digest differs from the original {run_id} guest capture")
    if case.startswith("C"):
        sound = verify_completion(recording, references, muted=muted)
    else:
        if case == "D1":
            verify_d1_actions(guest["diagnosticAudio"], log)
        sound = verify_diagnostics(recording, references, run_id, case, muted=muted)
    return guest, dict(sound, guestRun=run_id, muted=muted, captureEndpoint=ENDPOINT,
                       capture=transfer, candidate=candidate)


def verify_audio_pair(case, results):
    positive, control = results
    field = "completionEvidence" if case.startswith("C") else "diagnosticAudio"
    for invariant in ("steps", field, "candidate", "nvda", "terminal"):
        require(positive[invariant] == control[invariant],
                f"{case}: guest observation {invariant} changed in the muted control")


def audio_case(case, transport, checkout, tools, addon, output, reuse, candidate):
    results = []
    runs = []
    for muted in (False, True):
        run_id, media = focus.image(
            addon, None, None, reuse, None, False, checkout, wasapi_tools=tools["wasapi"], virtual_cable=True,
            **audio_options(case, tools, muted),
        )
        require(transport.run_media(run_id, media, wasapi=True), f"{case} failed in the Windows guest: {run_id}")
        guest, proof = verify_audio_run(case, focus.ROOT, run_id, candidate, tools["references"], muted=muted)
        name = f"{case}-{'muted' if muted else 'positive'}.verification.json"
        (output / name).write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
        runs.append(run_id)
        results.append(guest)
        time.sleep(2)
    verify_audio_pair(case, results)
    return runs


def run_cases(args):
    workspace = focus.ROOT
    config_dir = args.config.parent
    config = read_json(args.config)
    hyperv = config["hyperv"]
    tools = {name: (config_dir / path).resolve(strict=True) for name, path in config["tools"].items()}
    worker = local_script(workspace, hyperv["worker"])
    prepare = local_script(workspace, hyperv["prepare"]) if hyperv.get("prepare") else None
    if set(args.cases) & AUDIO:
        require(hyperv["captureEndpoint"] == ENDPOINT, "The Hyper-V audio group requires the calibrated virtual cable output")
    reuse = config["reuseRun"]
    with args.addon.open("rb") as stream:
        candidate = {"name": args.addon.name, "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
    summary = {"started": datetime.now(timezone.utc).isoformat(), "transport": "hyperv",
               "candidate": candidate, "cases": {case: {"status": "pending"} for case in args.cases}}
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    shell = (powershell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File")
    with exclusive_guest(workspace, "hyperv"):
        args.output.mkdir()
        report = args.output / "summary.json"
        print(f"Evidence directory: {args.output}", flush=True)
        if prepare:
            subprocess.run((*shell, prepare), cwd=workspace, check=True, timeout=180)
        with subprocess.Popen((*shell, worker), cwd=workspace, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8", errors="replace") as process:
            try:
                require(json.loads(process.stdout.readline()) == {"ready": True},
                        "The Hyper-V worker did not identify the test guest")
                transport = HypervTransport(process)
                focus.SERIAL = transport.serial
                focus.wait_for_desktop = lambda _: check_desktop(transport.serial)
                check_desktop(transport.serial)
                for case in args.cases:
                    try:
                        run_case = audio_case if case in AUDIO else desktop_case
                        ids = run_case(case, transport, args.checkout, tools, args.addon, args.output, reuse, candidate)
                        summary["cases"][case] = {"status": "passed", "runs": ids}
                    except (KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
                        summary["cases"][case] = {"status": "failed", "error": str(error)}
                        print(f"Failed {case}: {error}", flush=True)
                        if os.environ.get("NAL_TEST_CONTINUE_GUIDED_CASES") != "1":
                            raise
                    finally:
                        report.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            finally:
                process.stdin.close()
                process.wait(timeout=45)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "checkout", "addon", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("cases", choices=sorted(DESKTOP | AUDIO), nargs="+")
    run_cases(parser.parse_args())


if __name__ == "__main__":
    main()
