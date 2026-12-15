"""Bounded differential check, independent of scenario fixtures and fault classes."""

from copy import copy
from itertools import product

from terminal import Terminal


# A and B are distinct payment attempts. Do not reuse an accepted ID.
EVENTS = tuple(product(("start", "approve", "decline"), ("A", "B"))) + (
    ("timeout", None), ("disconnect", None), ("reconnect", None)
)


def explore(depth=6):
    """Visit every non-empty valid prefix. The oracle tracks open IDs, not UI flags."""
    def visit(model, trace, screen, online, active, issued, receipts):
        if len(trace) == depth:
            return 0
        count = 0
        for event, key in EVENTS:
            if event == "start" and key in issued:
                continue
            next_screen, link, token = screen, online, active
            ids, printed = issued, receipts
            if event == "start" and online and active is None:
                token = key
                ids = issued | {key}
                next_screen = "pending"
            if event == "disconnect":
                link = False
            if event == "reconnect":
                link = True
            if event in ("disconnect", "timeout") and active is not None:
                next_screen = "checking"
            if event in ("approve", "decline") and key == active and online:
                token = None
                next_screen = "approved" if event == "approve" else "declined"
                printed += int(event == "approve")

            child = Terminal(copy(model.journal), model.connected)
            actual = child.step(event, key)
            expected = (next_screen, printed, link, len(ids))
            path = trace + ((event, key),)
            if actual != expected:
                raise AssertionError(f"{path}: expected {expected}, observed {actual}")
            count += 1 + visit(child, path, next_screen, link, token, ids, printed)
        return count

    return visit(Terminal(), (), "idle", True, None, frozenset(), 0)


if __name__ == "__main__":
    print(f"Matched event sequences (length 1-6): {explore():,}")
