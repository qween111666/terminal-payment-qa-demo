"""Standalone HTML for reviewers and JUnit XML for build systems."""

from html import escape
from itertools import groupby
from xml.etree import ElementTree as ET

from checks import challenge_summary, verdict


def describe(obs):
    network = "연결" if obs.connected else "단절"
    return f"{obs.display} · 요청 {obs.requests} · 영수증 {obs.receipts} · {network}"


def difference(check):
    return f"expected {describe(check.step.expected)}, observed {describe(check.actual)}"


def junit(checks, detections):
    suite = ET.Element("testsuite", name="terminal")
    for check in checks:
        case = ET.SubElement(suite, "testcase", classname=check.scenario.id,
                             name=f"{check.id} {check.step.event}")
        if not check.matches:
            ET.SubElement(case, "failure", message=difference(check))
    for result in detections:
        case = ET.SubElement(suite, "testcase", classname="faults",
                             name=result.fault.implementation.__name__)
        if not result.witness:
            ET.SubElement(case, "failure", message=f"Missed {result.fault.witness}")
    suite.set("tests", str(len(suite)))
    suite.set("failures", str(len(suite.findall("testcase/failure"))))
    return ET.tostring(suite, encoding="unicode")


def row(*cells, failed=False):
    style = ' class="bad"' if failed else ""
    return f"<tr{style}>" + "".join(f"<td>{escape(str(v))}</td>" for v in cells) + "</tr>"


def html_report(checks, detections, model):
    decision = verdict(checks, detections)
    old, new = challenge_summary(detections)
    traces = []
    for scenario, group in groupby(checks, key=lambda c: c.scenario):
        points = list(group)
        failed = any(not c.matches for c in points)
        rows = "".join(row(c.id, f"{c.step.event} {c.step.key or ''}",
                           describe(c.step.expected), describe(c.actual),
                           failed=not c.matches) for c in points)
        expanded = " open" if failed or scenario.id == "T13" else ""
        traces.append(f"""
        <details{expanded}><summary>{scenario.priority} · {scenario.id} &nbsp;
        {escape(scenario.title)} · {'FAIL' if failed else 'PASS'}</summary>
        <table><tr><th>지점</th><th>이벤트</th><th>기대</th><th>관측</th></tr>
        {rows}</table></details>""")
    faults = []
    for result in detections:
        witness = result.witness
        faults.append(row(result.fault.title,
                          "검출" if result.caught_by_original else "미검출",
                          result.fault.witness,
                          difference(witness) if witness else "미검출",
                          failed=not witness))
    return f"""<!doctype html>
<html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>결제 단말기 QA | {decision}</title>
<style>
body{{max-width:1050px;margin:40px auto;padding:0 18px;font:16px/1.7 system-ui;
color:#172b46;word-break:keep-all}}h1,h2{{line-height:1.3}}h2{{margin-top:36px}}
strong{{color:#1856bf}}.bad{{background:#fff0ed;color:#981e17}}
summary{{padding:9px 0;cursor:pointer;font-weight:600}}
details{{border-top:1px solid #d8e1ed;overflow:auto}}
table{{width:100%;text-align:left;border-collapse:collapse;font-size:14px}}
th,td{{padding:9px;border-bottom:1px solid #dde4ed}}th{{background:#edf4ff}}
@media(max-width:700px){{body{{font-size:14px}}table{{font-size:12px}}td,th{{padding:5px}}}}
</style>
<main><strong>가상 단말기 · {escape(model)}</strong>
<h1>결제 상태 검증 &nbsp; {decision}</h1>
<p>{len(traces)}개 시나리오 · {len(checks)}개 확인 지점 · 불일치 {sum(not c.matches for c in checks)}건
 · 지정 지점에서 검출한 오류 {sum(bool(r.witness) for r in detections)}/{len(detections)}</p>
<p>가상 모델의 판정입니다. P0 거래 무결성 위반은 BLOCK, P1 흐름 오류 또는 지정 결함 미검출은 HOLD입니다.
기준 모델 검사와 고의 오류 모델의 검출력 검사는 따로 실행합니다.</p>
<h2>같은 추가 오류 6종으로 비교한 결과</h2>
<p>기존 T01–T09에서 {old}/6, 전체 시나리오에서 {new}/6을 검출했습니다.
아래 표에서는 고의로 바꾼 모델이 기대값과 달라야 검출에 성공합니다.</p>
<table><tr><th>주입한 오류</th><th>기존 9개</th><th>지정 지점</th><th>기대와 관측 차이</th></tr>
{''.join(faults)}</table><h2>단계별 실행 기록</h2>
<p>시나리오를 펼쳐 단계별 기대값과 관측값을 비교하세요.</p>{''.join(traces)}</main></html>"""


def write_reports(directory, checks, detections, model):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "junit.xml").write_text(junit(checks, detections), encoding="utf-8")
    (directory / "index.html").write_text(html_report(checks, detections, model),
                                         encoding="utf-8")
