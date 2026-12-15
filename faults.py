"""Deliberately incorrect terminals used to test the sensitivity of the suite."""

from typing import NamedTuple

from terminal import Terminal


class AcceptWrongTransaction(Terminal):
    def can_apply_reply(self, event, key):
        return self.connected and self.unresolved


class AllowRetryWhileUnresolved(Terminal):
    def can_start(self):
        return self.connected


class EmitDuplicateReceipt(Terminal):
    def can_apply_reply(self, event, key):
        if self.connected and event == "approve" and self.display == "approved":
            return key == self.transaction
        return super().can_apply_reply(event, key)


class StartWhileOffline(Terminal):
    def can_start(self):
        return not self.unresolved


class AcceptReplyWhileOffline(Terminal):
    def can_apply_reply(self, event, key):
        return self.unresolved and key == self.transaction


class PendingRetry(Terminal):
    def can_start(self):
        return self.connected and self.display != "checking"


class DropLateDecline(Terminal):
    def can_apply_reply(self, event, key):
        if event == "decline" and self.display == "checking":
            return False
        return super().can_apply_reply(event, key)


class BlockAfterDecline(Terminal):
    def can_start(self):
        return self.display != "declined" and super().can_start()


class AcceptOldReplyDuringPending(Terminal):
    def can_apply_reply(self, event, key):
        return self.connected and self.unresolved and (
            self.display == "pending" or self.transaction == key
        )


class RepeatTimeoutFails(Terminal):
    def step(self, event, key=None):
        if event == "timeout" and self.display == "checking":
            self.journal.display = "declined"
            return self.step_result()
        return super().step(event, key)


class RejectAllAfterFirst(Terminal):
    def can_start(self):
        return self.journal.requests == 0 and super().can_start()


class LosePendingOnRestart(Terminal):
    def restart(self):
        recovered = super().restart()
        if recovered.unresolved:
            recovered.journal.display = "idle"
            recovered.journal.transaction = None
        return recovered


class ReprintOnRestart(Terminal):
    def restart(self):
        recovered = super().restart()
        if recovered.display == "approved":
            recovered.journal.receipts += 1
        return recovered


class ApplyStaleTimeout(Terminal):
    def step(self, event, key=None):
        return super().step(event, None if event == "timeout" else key)


class ReverseApproval(Terminal):
    def can_apply_reply(self, event, key):
        if self.display == "approved" and event == "decline":
            return True
        return super().can_apply_reply(event, key)


class Fault(NamedTuple):
    title: str
    implementation: type[Terminal]
    witness: str


# Require a difference at a named step, not just a failure anywhere in the suite.
ORIGINAL = (
    Fault("다른 거래의 응답 수락", AcceptWrongTransaction, "T05.3"),
    Fault("미확정 거래 재시도 허용", AllowRetryWhileUnresolved, "T06.5"),
    Fault("영수증 중복 발행", EmitDuplicateReceipt, "T04.3"),
    Fault("단절 중 요청 전송", StartWhileOffline, "T08.2"),
    Fault("단절 중 응답 수락", AcceptReplyWhileOffline, "T09.3"),
)
CHALLENGE = (
    Fault("처리 중 연타 허용", PendingRetry, "T10.2"),
    Fault("늦은 거절 무시", DropLateDecline, "T11.3"),
    Fault("거절 후 신규 거래 차단", BlockAfterDecline, "T12.3"),
    Fault("다음 거래에 이전 승인 적용", AcceptOldReplyDuringPending, "T13.4"),
    Fault("반복 타임아웃을 거절로 확정", RepeatTimeoutFails, "T14.3"),
    Fault("첫 결제 후 모든 요청 차단", RejectAllAfterFirst, "T07.3"),
)
RECOVERY = (
    Fault("재시작 시 미확정 거래 유실", LosePendingOnRestart, "T15.2"),
    Fault("재시작 시 영수증 재발행", ReprintOnRestart, "T16.3"),
    Fault("이전 거래 타이머 적용", ApplyStaleTimeout, "T19.4"),
    Fault("거절로 기존 승인 번복", ReverseApproval, "T20.3"),
)
FAULTS = ORIGINAL + CHALLENGE + RECOVERY
