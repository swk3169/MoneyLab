"""AUTO-18-CONTROLLED-READ-EXPORT X12 and X13: the guard's export form (N7).

In-process classification and the hook process only: nothing here runs moneylab.controlled_read, opens a
session or uses the network. The guard judges the call form only; it does not authenticate any approval."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GUARD_PATH = REPO / ".claude" / "hooks" / "guard.py"

_spec = importlib.util.spec_from_file_location("moneylab_guard_export", GUARD_PATH)
guard = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = guard  # dataclasses look the module up while the class is created
_spec.loader.exec_module(guard)

CR = ".venv/Scripts/python.exe -B -m moneylab.controlled_read"
SID = "0a1b2c3d-0000-4000-8000-00000000abcd"
SHA = "0123456789abcdef" * 4
BSHA = "fedcba9876543210" * 4
REASON = "controlled read export; confirm the CONTROLLED_READ_EXPORT_AUTHORIZATION message first"
CANDIDATES_REASON = "controlled read candidates; confirm the CONTROLLED_READ_CANDIDATES_AUTHORIZATION message first"
DIAGNOSE_REASON = "controlled read diagnose; confirm the CONTROLLED_READ_DIAGNOSE_AUTHORIZATION message first"
RUN_REASON = "controlled read call; confirm the CONTROLLED_READ_AUTHORIZATION message first"
PRECHECK_REASON = "controlled read precheck; confirm the CONTROLLED_READ_PRECHECK_AUTHORIZATION message first"
DENY = ("deny", "controlled-read-form")
PROFILES = ("ECON-FWD-M20-WO/1", "ECON-FWD-M20-PREREG/1", "ECON-FWD-M20-WO/2")
ASSISTANT = f"assistant:{SID}:text:1"


def form(n: str = "44113503", sha: str = SHA, task: str = "ECON-FWD-M20", profile: str = "ECON-FWD-M20-WO/2",
         selector: str = ASSISTANT, bsha: str = BSHA, b: str = "4096", lf: str = "80", attempt: str = "001",
         command: str = "export") -> str:
    return (f"{CR} {command} --task {task} --project-key C--MoneyLab-auto-01 --session {SID} --selector {selector}"
            f" --profile {profile} --expect-prefix-bytes {n} --expect-prefix-sha256 {sha}"
            f" --expect-body-sha256 {bsha} --expect-body-bytes {b} --expect-body-lf {lf} --attempt {attempt}")


def other(command: str, n: str = "44113503", profile: str = "ECON-FWD-M20-WO/2") -> str:
    return (f"{CR} {command} --task ECON-FWD-M20 --project-key C--MoneyLab-auto-01 --session {SID}"
            f" --profile {profile} --expect-prefix-bytes {n} --expect-prefix-sha256 {SHA}")


def decide(cmd: str, tool: str = "Bash"):
    return guard.decide({"tool_name": tool, "tool_input": {"command": cmd}}, REPO)


def classify(cmd: str, tool: str = "Bash") -> tuple[str, str]:
    d = decide(cmd, tool)
    return d.action, d.rule


@pytest.mark.parametrize("cmd", [
    *[form(profile=p) for p in PROFILES], form(n="1"), form(n="67108864"), form(b="1", lf="1"),
    form(b="1048576", lf="1"), form(b="1048576", lf="1048576"), form(b="80", lf="80"), form(task="A" * 64),
    form(task="AUTO-18-CONTROLLED-READ-EXPORT"), form(attempt="999"), form(attempt="010"),
    form(selector="tool_result:toolu_01ABC_xyz:text:2", profile="ECON-FWD-M20-PREREG/1"),
    form(selector=f"assistant:{SID}:text:99"),
])
def test_x12_exact_form_asks_with_the_export_reason(cmd):
    d = decide(cmd)
    assert (d.action, d.rule, d.reason) == ("ask", "controlled-read", REASON)


def test_x12_form_constant():
    assert guard.CONTROLLED_READ_EXPORT_FORM.flags == guard.CONTROLLED_READ_CANDIDATES_FORM.flags
    assert guard.CONTROLLED_READ_EXPORT_FORM.fullmatch(form()) is not None


@pytest.mark.parametrize("cmd", [
    form().replace("--profile ECON-FWD-M20-WO/2 --expect-prefix-bytes 44113503",
                   "--expect-prefix-bytes 44113503 --profile ECON-FWD-M20-WO/2"),  # option order
    form().replace(" --expect-body-bytes 4096 --expect-body-lf 80", " --expect-body-lf 80 --expect-body-bytes 4096"),
    form().replace(f"--selector {ASSISTANT} --profile ECON-FWD-M20-WO/2",
                   f"--profile ECON-FWD-M20-WO/2 --selector {ASSISTANT}"),
    form().replace(" --attempt 001", ""), form().replace(f" --expect-body-sha256 {BSHA}", ""),  # missing
    form().replace(" --expect-body-lf 80", ""), form().replace(f" --selector {ASSISTANT}", ""),
    form() + " --attempt 002", form() + " --expect-body-lf 80",  # duplicate
    form() + " extra", form() + " --output body.txt", form() + " --output C:/x/body.txt",  # extra token, path
    form(selector=f"assistant:{SID}"), form(selector="tool_result:toolu_A"),  # no :text
    form(selector=f"assistant:{SID}:text:100"), form(selector=f"assistant:{SID}:text:0"),
    form(b="1048577"), form(b="0"), form(b="0100"), form(b="10000000"),
    form(b="80", lf="81"), form(lf="0"), form(lf="010"),
    form(n="0"), form(n="67108865"), form(n="012"),
    form(sha=SHA.upper()), form(bsha=BSHA.upper()), form(sha=SHA[:-1]), form(bsha=BSHA + "0"),
    form(attempt="000"), form(attempt="1"),
    form().replace(BSHA, f"\"{BSHA}\""), form().replace("4096", "'4096'"),  # quotes
    form().replace(" --expect-body-lf", "\t--expect-body-lf"),  # tab
    form().replace(" --attempt", "  --attempt"),
    form().replace("--expect-body-bytes ", "--expect-body-bytes="),  # = form
    form() + " ", " " + form(), form() + "\n",  # trailing and leading space
    form() + " ; ls", form() + " && ls", form() + " | cat", form() + " > out.json",
    form().replace(".venv/Scripts/python.exe", "python"),  # other executables
    form().replace(".venv/Scripts/python.exe", "./.venv/Scripts/python.exe"),
    form().replace(".venv/Scripts/python.exe", "C:/MoneyLab-auto-18/.venv/Scripts/python.exe"),
    form().replace("-B -m moneylab", "-B -mmoneylab"), form().replace("-B -m moneylab", "-Bm moneylab"),
    form().replace("moneylab.controlled_read", "moneylab.controlled_read.__main__"),
    form(command="EXPORT"), form(command="Export"), form(command="exportx"),
    form(task="A" * 65), form(profile="ECON-FWD-M20-WO/3"),
])
def test_x12_other_forms_deny(cmd):
    assert classify(cmd) == DENY


@pytest.mark.parametrize("cmd", [form(), form(b="1", lf="1"), form(profile="ECON-FWD-M20-WO/1")])
def test_x12_powershell_is_denied(cmd):
    assert classify(cmd, "PowerShell") == DENY


def test_x12_existing_forms_keep_their_decision_and_reason():
    run = (f"{CR} run --task ECON-FWD-M20 --project-key C--MoneyLab-auto-08 --session {SID}"
           f" --selector {ASSISTANT} --profile ECON-FWD-M20-WO/1 --attempt 001")
    status = f"{CR} status --task ECON-FWD-M20 --attempt 001"
    precheck = f"{CR} precheck --task ECON-FWD-M20 --project-key C--MoneyLab-auto-08 --session {SID} --profile ECON-FWD-M20-WO/2"
    for cmd in (run, status):
        d = decide(cmd)
        assert (d.action, d.rule, d.reason) == ("ask", "controlled-read", RUN_REASON)
    d = decide(precheck)
    assert (d.action, d.rule, d.reason) == ("ask", "controlled-read", PRECHECK_REASON)
    for profile in PROFILES:
        d = decide(other("diagnose", profile=profile))
        assert (d.action, d.rule, d.reason) == ("ask", "controlled-read", DIAGNOSE_REASON)
        d = decide(other("candidates", profile=profile))
        assert (d.action, d.rule, d.reason) == ("ask", "controlled-read", CANDIDATES_REASON)
    assert classify(other("diagnose", n="0")) == DENY
    assert classify(other("candidates", n="67108865")) == DENY
    assert classify(form(command="run")) == DENY
    assert classify(form(command="candidates")) == DENY


@pytest.mark.parametrize("cmd", ["grep -n export src/moneylab/controlled_read/diagnose.py",
                                 ".venv/Scripts/python.exe -m pytest tests/test_controlled_read_export.py -q",
                                 "git diff -- src/moneylab/controlled_read/__main__.py"])
def test_x12_rule_does_not_catch_other_commands(cmd):
    assert classify(cmd) == ("pass", "")


def run_hook(stdin: bytes):
    return subprocess.run([sys.executable, str(GUARD_PATH)], input=stdin, capture_output=True, timeout=30)


@pytest.mark.parametrize("cmd", [form(), form(n="67108864", b="1048576", lf="1048576",
                                              profile="ECON-FWD-M20-PREREG/1",
                                              selector="tool_result:toolu_X:text:1")])
def test_x13_process_ask_outputs_json(cmd):
    r = run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}).encode())
    assert r.returncode == 0
    out = json.loads(r.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse" and out["permissionDecision"] == "ask"
    assert out["permissionDecisionReason"] == "MoneyLab guard [controlled-read]: " + REASON


@pytest.mark.parametrize("cmd", [form(b="1048577"), form(b="80", lf="81"), form() + " extra",
                                 form(command="EXPORT"), form(selector=f"assistant:{SID}")])
def test_x13_process_deny_exit_code_2(cmd):
    r = run_hook(json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}}).encode())
    assert r.returncode == 2 and b"controlled-read-form" in r.stderr and r.stdout == b""


def test_x13_process_powershell_deny():
    r = run_hook(json.dumps({"tool_name": "PowerShell", "tool_input": {"command": form()}}).encode())
    assert r.returncode == 2 and b"controlled-read-form" in r.stderr and r.stdout == b""
