"""Hand-specified traces. Each event has its own expected observation."""

from typing import NamedTuple

from terminal import Observation


class Step(NamedTuple):
    event: str
    key: str | None
    expected: Observation


class Scenario(NamedTuple):
    id: str
    priority: str
    title: str
    steps: tuple[Step, ...]


# Observation fields: display, receipt events, network online, approval requests.
# T01-T09 preserve the original scenarios from commit 90b81c5.
SCENARIOS = (
    Scenario("T01", "P0", "정상 승인", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T02", "P1", "정상 거절", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("decline", "A", Observation("declined", 0, True, 1)),
    )),
    Scenario("T03", "P0", "시간 초과 뒤 늦은 승인", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T04", "P0", "승인 응답 중복", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T05", "P0", "결과 확인 중 다른 거래의 응답", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("approve", "B", Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T06", "P0", "연결 복구 직후 미확정 거래 재시도", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("disconnect", None, Observation("checking", 0, False, 1)),
        Step("start", "B", Observation("checking", 0, False, 1)),
        Step("reconnect", None, Observation("checking", 0, True, 1)),
        Step("start", "B", Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T07", "P1", "승인 후 다음 결제 허용", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("start", "B", Observation("pending", 1, True, 2)),
        Step("decline", "B", Observation("declined", 1, True, 2)),
    )),
    Scenario("T08", "P0", "오프라인에서 신규 결제 차단", (
        Step("disconnect", None, Observation("idle", 0, False, 0)),
        Step("start", "A", Observation("idle", 0, False, 0)),
        Step("reconnect", None, Observation("idle", 0, True, 0)),
        Step("start", "A", Observation("pending", 0, True, 1)),
    )),
    Scenario("T09", "P0", "단절 중 승인 무시 후 재전달", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("disconnect", None, Observation("checking", 0, False, 1)),
        Step("approve", "A", Observation("checking", 0, False, 1)),
        Step("reconnect", None, Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T10", "P0", "결제 버튼 연타", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("start", "B", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T11", "P1", "시간 초과 뒤 늦은 거절", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("decline", "A", Observation("declined", 0, True, 1)),
    )),
    Scenario("T12", "P1", "거절 뒤 새 결제 허용", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("decline", "A", Observation("declined", 0, True, 1)),
        Step("start", "B", Observation("pending", 0, True, 2)),
        Step("approve", "B", Observation("approved", 1, True, 2)),
    )),
    Scenario("T13", "P0", "다음 결제 도중 이전 승인 재전달", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("start", "B", Observation("pending", 1, True, 2)),
        Step("approve", "A", Observation("pending", 1, True, 2)),
        Step("decline", "B", Observation("declined", 1, True, 2)),
    )),
    Scenario("T14", "P0", "반복된 시간 초과에도 확정 보류", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T15", "P0", "처리 중 재시작 후 이중 요청 방지", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("restart", None, Observation("checking", 0, True, 1)),
        Step("start", "B", Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T16", "P0", "승인 후 재시작과 중복 승인", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("restart", None, Observation("approved", 1, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T17", "P1", "거절 후 재시작과 신규 결제", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("decline", "A", Observation("declined", 0, True, 1)),
        Step("restart", None, Observation("declined", 0, True, 1)),
        Step("start", "B", Observation("pending", 0, True, 2)),
        Step("approve", "B", Observation("approved", 1, True, 2)),
    )),
    Scenario("T18", "P0", "오프라인 재시작 후 거절 재전달", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("disconnect", None, Observation("checking", 0, False, 1)),
        Step("restart", None, Observation("checking", 0, False, 1)),
        Step("decline", "A", Observation("checking", 0, False, 1)),
        Step("reconnect", None, Observation("checking", 0, True, 1)),
        Step("decline", "A", Observation("declined", 0, True, 1)),
    )),
    Scenario("T19", "P0", "처리 중 이전 거래 타이머 만료", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("start", "B", Observation("pending", 1, True, 2)),
        Step("timeout", "A", Observation("pending", 1, True, 2)),
        Step("approve", "B", Observation("approved", 2, True, 2)),
    )),
    Scenario("T20", "P0", "승인 뒤 상충하는 거절", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("decline", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T21", "P0", "거절 뒤 상충하는 승인", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("decline", "A", Observation("declined", 0, True, 1)),
        Step("approve", "A", Observation("declined", 0, True, 1)),
    )),
    Scenario("T22", "P0", "끊김 반복 후 재연결", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("disconnect", None, Observation("checking", 0, False, 1)),
        Step("disconnect", None, Observation("checking", 0, False, 1)),
        Step("reconnect", None, Observation("checking", 0, True, 1)),
        Step("reconnect", None, Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T23", "P1", "승인 뒤 연결 단절 및 복구", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("disconnect", None, Observation("approved", 1, False, 1)),
        Step("reconnect", None, Observation("approved", 1, True, 1)),
        Step("start", "B", Observation("pending", 1, True, 2)),
    )),
    Scenario("T24", "P0", "요청 전 응답 도착", (
        Step("approve", "A", Observation("idle", 0, True, 0)),
        Step("decline", "A", Observation("idle", 0, True, 0)),
        Step("start", "A", Observation("pending", 0, True, 1)),
    )),
    Scenario("T25", "P0", "두 거래가 각각 승인되고 마지막 승인 중복", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("start", "B", Observation("pending", 1, True, 2)),
        Step("approve", "B", Observation("approved", 2, True, 2)),
        Step("approve", "B", Observation("approved", 2, True, 2)),
    )),
    Scenario("T26", "P0", "확인 중 재시작 반복 후 다른 거래 거절", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("restart", None, Observation("checking", 0, True, 1)),
        Step("restart", None, Observation("checking", 0, True, 1)),
        Step("decline", "B", Observation("checking", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
    )),
    Scenario("T27", "P1", "응답 유실 후 재접속만으로 거래 확정 금지", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("disconnect", None, Observation("checking", 0, False, 1)),
        Step("reconnect", None, Observation("checking", 0, True, 1)),
        Step("timeout", None, Observation("checking", 0, True, 1)),
        Step("start", "B", Observation("checking", 0, True, 1)),
    )),
    Scenario("T28", "P0", "같은 주문 버튼을 다시 누름", (
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("start", "A", Observation("pending", 0, True, 1)),
        Step("approve", "A", Observation("approved", 1, True, 1)),
        Step("timeout", None, Observation("approved", 1, True, 1)),
    )),
)
