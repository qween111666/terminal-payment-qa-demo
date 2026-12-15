"""One offline checkout terminal. No payment or device API is called."""

from dataclasses import asdict, dataclass
import json
from typing import NamedTuple


class Observation(NamedTuple):
    display: str
    receipts: int
    connected: bool
    requests: int


@dataclass
class Journal:
    """Synthetic durable record. A transaction ID denotes one payment attempt."""

    display: str = "idle"
    transaction: str | None = None
    requests: int = 0
    receipts: int = 0


class Terminal:
    def __init__(self, journal=None, connected=True):
        self.journal = journal if journal is not None else Journal()
        self.connected = connected

    @property
    def display(self):
        return self.journal.display

    @property
    def transaction(self):
        return self.journal.transaction

    @property
    def unresolved(self):
        return self.display in {"pending", "checking"}

    def step_result(self):
        return Observation(self.display, self.journal.receipts, self.connected,
                           self.journal.requests)

    def restart(self):
        """Simulate a new process with a serialized journal and the same network."""
        record = Journal(**json.loads(json.dumps(asdict(self.journal))))
        recovered = type(self)(record, self.connected)
        if recovered.unresolved:
            recovered.journal.display = "checking"
        return recovered

    def can_start(self):
        return self.connected and not self.unresolved

    def can_apply_reply(self, event, key):
        return self.connected and self.unresolved and key == self.transaction

    def step(self, event, key=None):
        if event in {"start", "approve", "decline"} and not key:
            raise ValueError(f"{event} requires a transaction ID")
        if event == "start":
            if self.can_start():
                self.journal.transaction = key
                self.journal.display = "pending"
                self.journal.requests += 1
        elif event == "disconnect":
            self.connected = False
            if self.unresolved:
                self.journal.display = "checking"
        elif event == "reconnect":
            self.connected = True
        elif event == "timeout":
            if self.unresolved and key in (None, self.transaction):
                self.journal.display = "checking"
        elif event in {"approve", "decline"}:
            if self.can_apply_reply(event, key):
                self.journal.display = "approved" if event == "approve" else "declined"
                if event == "approve":
                    self.journal.receipts += 1
        else:
            raise ValueError(f"Unknown event: {event!r}")
        return self.step_result()
