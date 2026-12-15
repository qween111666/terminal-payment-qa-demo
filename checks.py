"""Replay fixed traces against either the baseline or a fault-injected model."""

from dataclasses import dataclass

from faults import CHALLENGE, FAULTS, Fault
from scenarios import SCENARIOS, Scenario, Step
from terminal import Observation, Terminal


@dataclass(frozen=True)
class Check:
    scenario: Scenario
    index: int
    step: Step
    actual: Observation

    @property
    def id(self):
        return f"{self.scenario.id}.{self.index}"

    @property
    def matches(self):
        return self.step.expected == self.actual


def replay(scenario, terminal_type=Terminal):
    terminal = terminal_type()
    for index, step in enumerate(scenario.steps, 1):
        if step.event == "restart":
            terminal = terminal.restart()
            actual = terminal.step_result()
        else:
            actual = terminal.step(step.event, step.key)
        yield Check(scenario, index, step, actual)


def mismatches(terminal_type, scenarios=SCENARIOS):
    return [check for case in scenarios for check in replay(case, terminal_type)
            if not check.matches]


@dataclass(frozen=True)
class Detection:
    fault: Fault
    differences: list[Check]

    @property
    def witness(self):
        return next((check for check in self.differences
                     if check.id == self.fault.witness), None)

    @property
    def caught_by_original(self):
        return any(check.scenario in SCENARIOS[:9] for check in self.differences)


def detect(fault):
    return Detection(fault, mismatches(fault.implementation))


def verdict(checks, detections):
    expected = {f"{case.id}.{index}" for case in SCENARIOS
                for index in range(1, len(case.steps) + 1)}
    if {c.id for c in checks} != expected or {d.fault for d in detections} != set(FAULTS):
        return "INCOMPLETE"
    if any(not check.matches and check.scenario.priority == "P0" for check in checks):
        return "BLOCK"
    if any(not check.matches for check in checks):
        return "HOLD"
    if any(not result.witness for result in detections):
        return "HOLD"
    return "PASS"


def evaluate(terminal_type=Terminal):
    checks = [check for scenario in SCENARIOS for check in replay(scenario, terminal_type)]
    detections = [detect(fault) for fault in FAULTS]
    return checks, detections


def challenge_summary(detections):
    extra = [result for result in detections if result.fault in CHALLENGE]
    return sum(r.caught_by_original for r in extra), sum(bool(r.witness) for r in extra)
