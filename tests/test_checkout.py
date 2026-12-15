from dataclasses import replace
from xml.etree import ElementTree as ET

import pytest

from checks import challenge_summary, detect, evaluate, replay, verdict
from explore import explore
from faults import FAULTS
from scenarios import SCENARIOS
from terminal import Terminal
from terminal_qa_demo import main


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.id)
def test_scenario(scenario):
    assert scenario.steps
    for check in replay(scenario):
        assert check.actual == check.step.expected, check.id


@pytest.mark.parametrize("fault", FAULTS, ids=lambda fault: fault.implementation.__name__)
def test_fault_at_specified_step(fault):
    assert detect(fault).witness is not None


def test_original_and_new_fault_detection():
    checks, detections = evaluate()
    assert len({c.id for c in checks}) == len(checks) == 116
    assert len({s.id for s in SCENARIOS}) == len(SCENARIOS) == 28
    assert sum(len(s.steps) for s in SCENARIOS[:9]) == 33
    assert len({d.fault.implementation for d in detections}) == 15
    assert challenge_summary(detections) == (1, 6)
    assert verdict(checks, detections) == "PASS"
    assert verdict(checks[:-1], detections) == "INCOMPLETE"
    assert verdict(checks, detections[:-1]) == "INCOMPLETE"
    detections[0] = replace(detections[0], differences=[])
    assert verdict(checks, detections) == "HOLD"


def test_bounded_sequences():
    assert explore() == 475880


def test_recovery_does_not_share_mutable_state():
    original = Terminal()
    original.step("start", "A")
    restored = original.restart()
    restored.step("approve", "A")
    assert original.step_result() == ("pending", 0, True, 1)
    assert restored.step_result() == ("approved", 1, True, 1)


@pytest.mark.parametrize("event", ["start", "approve", "decline", "unknown"])
def test_bad_event_has_no_side_effect(event):
    model = Terminal()
    with pytest.raises(ValueError):
        model.step(event)
    assert model.step_result() == ("idle", 0, True, 0)


@pytest.mark.parametrize("fault,decision,code", [
    (None, "PASS", 0),
    ("BlockAfterDecline", "HOLD", 1),
    ("AcceptOldReplyDuringPending", "BLOCK", 1),
])
def test_cli_and_reports(tmp_path, fault, decision, code):
    args = ["--check-regressions", "--report-dir", str(tmp_path)]
    if fault:
        args.extend(["--inject", fault])
    assert main(args) == code
    suite = ET.parse(tmp_path / "junit.xml").getroot()
    assert len(suite) == int(suite.get("tests")) == 131
    failures = suite.findall("testcase/failure")
    assert len(failures) == int(suite.get("failures"))
    assert bool(failures) == bool(code)
    report = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert f"검증 &nbsp; {decision}" in report
    assert "T13.4" in report
    if decision == "BLOCK":
        assert suite.find("testcase[@name='T13.4 approve']/failure") is not None
