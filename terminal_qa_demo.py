"""Replay synthetic checkout events. Python 3.10+, no runtime dependencies."""

import argparse
from pathlib import Path

from checks import challenge_summary, evaluate, verdict
from faults import FAULTS
from reports import write_reports
from scenarios import SCENARIOS
from terminal import Terminal


def main(argv=None):
    models = {f.implementation.__name__: f.implementation for f in FAULTS}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-regressions", action="store_true",
                        help="Show the witness for each deliberate failure.")
    parser.add_argument("--report-dir", type=Path, help="Write index.html and junit.xml")
    parser.add_argument("--inject", choices=models, help="Run a faulty candidate as a negative control.")
    options = parser.parse_args(argv)
    candidate = models[options.inject] if options.inject else Terminal
    checks, detections = evaluate(candidate)
    failed = [check for check in checks if not check.matches]
    print(f"{candidate.__name__}: {len(SCENARIOS)} scenarios, {len(checks)} checkpoints, "
          f"{len(failed)} mismatches")
    for check in failed:
        print(f"{check.scenario.priority} {check.id} {check.step.event}: "
              f"expected {tuple(check.step.expected)}, observed {tuple(check.actual)}")
    for result in detections:
        if options.check_regressions or not result.witness:
            status = "DETECTED" if result.witness else "MISSED"
            print(f"{status} {result.fault.implementation.__name__} at {result.fault.witness}")
    old, new = challenge_summary(detections)
    print(f"Additional six faults: original {old}/6, expanded {new}/6")
    print(f"{sum(bool(r.witness) for r in detections)}/{len(detections)} "
          "deliberate faults detected at the expected checkpoints")
    if options.report_dir:
        write_reports(options.report_dir, checks, detections, candidate.__name__)
    decision = verdict(checks, detections)
    print(f"Demo gate: {decision}")
    return int(decision != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
