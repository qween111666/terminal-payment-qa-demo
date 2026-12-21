# Payment Terminal QA · What if the next customer sees the previous approval?

**English** | [한국어](README.ko.md)

[![Checkout QA](https://github.com/qween111666/terminal-payment-qa-demo/actions/workflows/qa.yml/badge.svg)](https://github.com/qween111666/terminal-payment-qa-demo/actions/workflows/qa.yml)

Customer A's payment is done and customer B's payment is in progress. Then A's approval reply arrives again.
B's screen must stay on **Pending** (processing), and no extra receipt may be printed.

At first, the correct model passed all 9 original scenarios, and all 5 intentionally injected faults were caught.
But when the behavior was broken as in the case above, the tests still passed.
So I injected **the same 6 extra faults** into the original suite and the extended suite and compared the results.

| Extra injected fault | Original 9 | Extended 28 | Difference caught |
|---|---|---|---|
| Allows repeated taps while pending | Missed | T10.2 | Approval requests 1 → 2 |
| Ignores a decline after timeout | Missed | T11.3 | Stays on Checking instead of Declined |
| Blocks new transactions after a decline | Missed | T12.3 | Next approval request missing |
| Accepts A's reply while B is pending | Missed | T13.4 | B shown as approved, receipts 1 → 2 |
| Treats repeated timeouts as a decline | Missed | T14.3 | Unresolved transaction settled as declined |
| Blocks all new requests after the first transaction | T07.3 | T07.3 | Next customer cannot start a payment |
| **Detected** | **1/6** | **6/6** | [Same fault implementations](faults.py) |

## Reproduce in 1 minute

Clone the repository and run from the root. With Python 3.10 or later, the basic run needs no external packages.

~~~sh
python terminal_qa_demo.py --check-regressions --report-dir reports
~~~

Across [28 scenarios](scenarios.py), **116 checkpoints** compare the screen, receipt event count, connection state, and approval request count.
The reference model has 0 mismatches. The fault models (the original 5, the 6 above, and 4 related to recovery and state) are **all 15 caught at their designated checkpoints**.
These numbers apply to this fixed set of faults.

Open `reports/index.html` in a browser to compare expected and observed values right after each event.
`reports/junit.xml` records the 116 step checks and the 15 detection checks.
You can also download each run's report from [GitHub Actions](https://github.com/qween111666/terminal-payment-qa-demo/actions/workflows/qa.yml).

The HTML report and the scenario and fault labels in the code are in Korean. IDs such as T13.4 are the same in both languages.

### Try a faulty release candidate

~~~sh
python terminal_qa_demo.py --inject AcceptOldReplyDuringPending --report-dir negative
~~~

The expected result is **BLOCK, exit code 1**. Check T13 in `negative/index.html`.

| Step | Input | Correct screen | Faulty model screen | Receipts (correct / faulty) |
|---|---|---|---|---|
| 1 | A request | Pending | Pending | 0 / 0 |
| 2 | A approved | Approved | Approved | 1 / 1 |
| 3 | B request | Pending | Pending | 1 / 1 |
| 4 | A approval resent | Pending | **Approved** | **1 / 2** |
| 5 | B declined | Declined | **Approved** | **1 / 2** |

Looking only at the last screen, you would suspect B's decline handling. Step by step, the first difference appears at **the transaction ID check in event 4**.
The original T05 only checked the Checking state after a timeout, so it missed a fault that exists only in the Pending state.

## Transaction states and release criteria

~~~mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Pending: online request
    Pending --> Checking: timeout, disconnect, or restart
    Pending --> Approved: current ID approved
    Pending --> Declined: current ID declined
    Checking --> Checking: retry or reconnect
    Checking --> Approved: original transaction approved online
    Checking --> Declined: original transaction declined online
    Approved --> Pending: new transaction
    Declined --> Pending: new transaction
~~~

- **Transaction integrity (P0)**: if any P0 scenario fails, such as a wrong payment result, a duplicate approval request, or a duplicate receipt, the result is `BLOCK`.
- **Transaction flow (P1)**: if a P1 scenario fails, such as the next transaction being blocked after a decline, or an injected fault is missed at its checkpoint, the result is `HOLD`.
- **Missing checks**: if the result set is incomplete, the result is `INCOMPLETE`. Only `PASS` exits with code 0. These criteria are for this demo.

The [terminal model](terminal.py) handles one transaction at a time. It assumes each payment attempt gets a new ID and new requests are blocked until the original transaction's result is settled.
It ignores replies while offline and settles with the reply resent after the connection recovers. If no reply ever comes, it stays on Checking.
A real service needs its own policies for original-transaction lookup, cancellation, and manual recovery.

A restart is simulated by serializing the in-memory transaction record to JSON and restoring it into a new object.
Real payment networks, POS, Android, printers, save failures during power loss, concurrency, and real time delays are out of scope.

## Automated verification

~~~sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python explore.py
~~~

- [pytest](tests/test_checkout.py) checks scenarios, fault detection, restarts, invalid input, and that exit codes match the reports.
- The [event combination check](explore.py) compares **475,880 event sequences** of length 1 to 6 against separate reference logic. It combines requests, approvals, and declines for two transaction IDs with timeouts, disconnects, and recoveries, and excludes reuse of an ID already accepted. Restarts and per-transaction timers are checked in fixed scenarios.
- The inputs and expected values of the [original 9 scenarios](https://github.com/qween111666/terminal-payment-qa-demo/blob/90b81c50727a4a35b552c386a9ffbc1d37f347cc/terminal_qa_demo.py#L13-L52) are kept as T01 to T09.

## Use of AI

I used Codex to implement the simulated state model, tests, fault injection, and result reports.
Expected values are written separately from the model output, and the same checks are run on both the correct model and models with intentionally changed behavior to compare detection results.
All transaction data is fictional.
