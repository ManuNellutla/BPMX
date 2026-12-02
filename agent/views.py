"""
Generated workspace views.

The four wireframes in `designs/wireframes/` are the product's UI contract. This
module renders the same app shell from real extraction data: top bar, process
rail, toolbar, content surface and inspector. Content is populated from the CPM
and the validation report; nothing is hand-authored and nothing is interactive.

Static HTML, inline SVG, no JavaScript, no network calls.
"""

from __future__ import annotations

import html
import math
from pathlib import Path

import render

CONF_HIGH = 0.85
CONF_MID = 0.70

CATEGORY_LABEL = {
    "startEvent": "start event",
    "endEvent": "end event",
    "intermediateCatchEvent": "catch event",
    "intermediateThrowEvent": "throw event",
    "exclusiveGateway": "exclusive gateway",
    "parallelGateway": "parallel gateway",
    "inclusiveGateway": "inclusive gateway",
    "eventBasedGateway": "event-based gateway",
    "userTask": "user task",
    "manualTask": "manual task",
    "serviceTask": "service task",
    "scriptTask": "script task",
    "businessRuleTask": "business rule task",
    "sendTask": "send task",
    "receiveTask": "receive task",
    "callActivity": "call activity",
    "subProcess": "subprocess",
    "task": "task",
}

NAV_ITEMS = (
    ("index.html", "Overview"),
    ("canvas.html", "Canvas"),
    ("evidence.html", "Evidence"),
    ("portfolio.html", "Value"),
    ("review.html", "Review"),
)

VERDICT_DOT = {
    "business_process": "#0e7c7b",
    "partial_process": "#a96a12",
    "not_a_process": "#8e3540",
}

EXTRA_CSS = """
  body.wf { font-size: 13px; }
  .atlas-sheetblock { margin-bottom: 20px; }
  .atlas-sheethead { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
  .atlas-sheethead .n { font-size: 13.5px; font-weight: 650; color: var(--blue-900); }
  .atlas-sheetmeta { font-family: var(--font-mono); font-size: 9.5px; color: var(--muted-2); }
  .atlas-sheetlinks { margin-left: auto; font-family: var(--font-mono); font-size: 9.5px; }
  .atlas-sheetlinks a { color: var(--blue-700); text-decoration: none; margin-left: 9px; }
  .atlas-sheetlinks a:hover { text-decoration: underline; }
  .atlas-sheetfoot { margin-top: 7px; font-size: 11.5px; color: var(--muted); display: flex; gap: 16px; flex-wrap: wrap; }
  .atlas-sheetfoot .k { font-family: var(--font-mono); font-size: 9px; text-transform: uppercase; letter-spacing: .8px; color: var(--muted-2); margin-right: 4px; }
  .atlas-sheet { overflow: auto; }
  .atlas-sheet svg { width: auto; height: auto; max-width: none; }
  .atlas-cols { display: grid; grid-template-columns: minmax(0,1.6fr) minmax(0,1fr); gap: 12px; margin-bottom: 12px; }
  @media (max-width: 1100px) { .atlas-cols { grid-template-columns: 1fr; } }
  .atlas-stack { display: flex; flex-direction: column; gap: 12px; }
  .atlas-node { margin-bottom: 10px; }
  .atlas-node .wf-panel-head { font-size: 10.5px; letter-spacing: 0; text-transform: none; color: var(--ink); }
  .atlas-node .wf-panel-head .nm { font-weight: 650; font-size: 12.5px; color: var(--blue-900); letter-spacing: 0; text-transform: none; }
  .atlas-node .wf-panel-head .right { font-family: var(--font-mono); font-size: 9px; color: var(--muted-2); }
  .atlas-empty { background: #fbfdff; border: 1px dashed var(--blue-200); border-radius: 6px; padding: 14px 16px; font-size: 12px; color: var(--muted); }
  .atlas-sub { font-size: 11.5px; color: var(--muted); }
  .atlas-links a { color: var(--blue-700); text-decoration: none; }
  .atlas-links a:hover { text-decoration: underline; }
  .atlas-num { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
  .atlas-warn { color: var(--amber-700); }
  .atlas-risk { color: var(--rose-700); }
  .atlas-ok { color: var(--teal-700); }
  .wf-ev q { overflow-wrap: anywhere; }
  .atlas-tablewrap { overflow-x: auto; }
  .atlas-sheet { max-width: 100%; }
"""


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #

def esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


def slug_of(entry: dict) -> str:
    folder = entry.get("folder") or ""
    return Path(folder).name if folder else "process"


def model_of(entry: dict, models: dict) -> dict:
    key = entry.get("id") or entry.get("name")
    return models.get(key) or {}


def _verdict_badge(verdict: str) -> str:
    pill, label = render.KIND_PILL.get(verdict, ("pill--later", str(verdict or "").replace("_", " ")))
    css = "wf-status wf-status--ok" if verdict == "business_process" else (
        "wf-status wf-status--draft" if verdict == "partial_process" else "wf-status")
    return f'<span class="{css}">{esc(label)}</span>'


def _nodes(process: dict) -> list[dict]:
    return [n for n in process.get("nodes", []) if isinstance(n, dict) and n.get("id")]


def _evidence_count(process: dict) -> int:
    return sum(len(n.get("evidence") or []) for n in _nodes(process))


def _quantified(entry: dict, process: dict) -> bool:
    outcome = ((process.get("value") or {}).get("outcome") or {})
    return bool(outcome)


def _review_count(entries: list[dict]) -> int:
    count = 0
    for entry in entries:
        audit = entry.get("audit") or {}
        if (entry.get("verdict") != "business_process" or entry.get("findings")
                or audit.get("unresolved")):
            count += 1
    return count


def _sources(entries: list[dict], models: dict) -> list[tuple[str, int]]:
    seen: dict[str, int] = {}
    for entry in entries:
        for node in _nodes(model_of(entry, models)):
            for evidence in node.get("evidence") or []:
                path = (evidence.get("locator") or {}).get("path") or (evidence.get("locator") or {}).get("file")
                if path:
                    seen[path] = seen.get(path, 0) + 1
    return sorted(seen.items(), key=lambda kv: (-kv[1], kv[0]))


def _coverage_meter(matched: int, checked: int) -> str:
    pct = round(matched / checked * 100) if checked else 100
    return (
        f'<div class="wf-meter"><i style="width:{pct}%"></i></div>'
        f'<div class="wf-meter-row"><span>{matched}/{checked} quotes verified</span><span>{pct}%</span></div>'
    )


def _kv(pairs: list[tuple[str, str]]) -> str:
    rows = "".join(f"<dt>{esc(key)}</dt><dd>{value}</dd>" for key, value in pairs)
    return f'<dl class="wf-kv">{rows}</dl>'


def _ins_head(kicker: str, title: str, sub: str) -> str:
    return (f'<div class="wf-ins-head"><div class="type">{esc(kicker)}</div>'
            f'<h3>{esc(title)}</h3><div class="eid">{esc(sub)}</div></div>')


def _ins_sec(title: str, inner: str) -> str:
    return f'<div class="wf-sec"><h4>{esc(title)}</h4>{inner}</div>'


# --------------------------------------------------------------------------- #
# shell
# --------------------------------------------------------------------------- #

def _top(project: dict, run: dict, active: str, section: str) -> str:
    buttons = "".join(
        f'<a class="wf-btn wf-btn--sm{" wf-btn--primary" if href == active else ""}" '
        f'href="{href}">{label}</a>'
        for href, label in NAV_ITEMS
    )
    return f"""<div class="wf-top">
  <div class="wf-brand"><span class="wf-mark">PA</span> Process Atlas</div>
  <div class="wf-top-project">{esc(project.get("name", ""))} / <b>{esc(section)}</b></div>
  <div class="wf-top-right">
    <span class="wf-ribbon">Generated</span>
    <span class="wf-status">{esc(run.get("provider", ""))}</span>
    {buttons}
  </div>
</div>"""


def _rail(entries: list[dict], models: dict, active: str) -> str:
    facts = [
        ("index.html", "Overview", "#3485c4", len(entries)),
        ("canvas.html", "Canvas", "#0e7c7b",
         sum(1 for e in entries if _nodes(model_of(e, models)))),
        ("evidence.html", "Evidence", "#7e93a5",
         sum(_evidence_count(model_of(e, models)) for e in entries)),
        ("portfolio.html", "Value", "#a96a12",
         sum(1 for e in entries if _quantified(e, model_of(e, models)))),
        ("review.html", "Review", "#8e3540", _review_count(entries)),
    ]
    workspace = "".join(
        f'<a class="wf-tree{" is-active" if href == active else ""}" href="{href}">'
        f'<span class="dot" style="background:{color}"></span> {label} <small>{count}</small></a>'
        for href, label, color, count in facts
    )

    process_rows = []
    for entry in entries:
        dot = VERDICT_DOT.get(entry.get("verdict"), "#7e93a5")
        count = entry.get("activities", 0)
        process_rows.append(
            f'<a class="wf-tree" href="canvas.html#proc-{esc(slug_of(entry))}">'
            f'<span class="dot" style="background:{dot}"></span> {esc(entry.get("name", ""))} '
            f'<small>{count} act</small></a>'
        )
    process_rows = "".join(process_rows) or '<div class="atlas-sub" style="padding:4px 8px">No processes.</div>'

    source_rows = []
    for path, count in _sources(entries, models)[:8]:
        label = "/".join(Path(path).parts[-2:])
        source_rows.append(
            f'<a class="wf-tree" href="evidence.html" title="{esc(path)}">'
            f'<span class="dot" style="background:#3485c4"></span> '
            f'{esc(label)} <small>{count}</small></a>'
        )
    source_rows = "".join(source_rows) or '<div class="atlas-sub" style="padding:4px 8px">No sources.</div>'

    return f"""<aside class="wf-rail">
  <div class="wf-rail-title">Workspace</div>
  {workspace}
  <div class="wf-rail-title">Processes</div>
  {process_rows}
  <div class="wf-rail-title">Sources</div>
  {source_rows}
  <div class="wf-rail-title">Model</div>
  <a class="wf-tree" href="index.html"><span class="dot" style="background:#7e93a5"></span> CPM 1.0 <small>schema</small></a>
  <a class="wf-tree" href="canvas.html"><span class="dot" style="background:#3485c4"></span> BPMN 2.0 <small>projection</small></a>
</aside>"""


def _shell(project: dict, run: dict, entries: list[dict], models: dict, active: str,
           section: str, toolbar: str, body: str, inspector: str, scroll: bool = True,
           footer: str = "") -> str:
    surface = "wf-scroll" if scroll else "wf-canvas"
    foot = f'<div class="wf-foot">{footer}</div>' if footer else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(project.get("name", "Process Atlas"))} — {esc(section)}</title>
<link rel="stylesheet" href="assets/styles.css">
<link rel="stylesheet" href="assets/view.css">
<style>{EXTRA_CSS}</style>
</head>
<body class="wf">
{_top(project, run, active, section)}
<div class="wf-body">
  {_rail(entries, models, active)}
  <main class="wf-center">
    <div class="wf-toolbar">{toolbar}</div>
    <div class="{surface}">{body}</div>
    {foot}
  </main>
  <aside class="wf-inspector">{inspector}</aside>
</div>
</body>
</html>
"""


def _toolbar(title: str, meta: str, pills: str = "") -> str:
    return (f'<div class="title">{esc(title)} <span class="atlas-sheetmeta">· {esc(meta)}</span></div>'
            f'{pills}')


def _run_kv(run: dict) -> str:
    return _kv([
        ("Provider", esc(run.get("provider", ""))),
        ("Model", esc(run.get("model", ""))),
        ("Files", f'<span class="atlas-num">{esc(run.get("filesScanned", 0))}</span>'),
        ("Signals", f'<span class="atlas-num">{esc(run.get("signalsFound", 0))}</span>'),
        ("Validator", esc(run.get("validatorVersion", ""))),
        ("Generated", f'<span class="atlas-num">{esc(run.get("generatedAt", ""))}</span>'),
    ])


def _model_ref(project: dict) -> str:
    return (f'<div class="wf-chain"><span>CPM 1.0</span><i>→</i>'
            f'<span>{esc(project.get("id", ""))}</span><i>→</i><span>BPMN</span></div>'
            f'<div class="wf-note">Canonical JSON, deterministic projections. No hand edits.</div>')


def _base_inspector(project: dict, run: dict, entries: list[dict], models: dict) -> str:
    checked = sum(int((e.get("audit") or {}).get("checked", 0)) for e in entries)
    matched = sum(int((e.get("audit") or {}).get("matched", 0)) for e in entries)
    return (
        _ins_head("Project model", project.get("name", ""),
                  f'{project.get("id", "")} · CPM 1.0')
        + _ins_sec("Run", _run_kv(run))
        + _ins_sec("Evidence", _coverage_meter(matched, checked))
        + _ins_sec("Model reference", _model_ref(project))
    )


# --------------------------------------------------------------------------- #
# geometry and diagram
# --------------------------------------------------------------------------- #

def _wrap(text: str, width: int, max_lines: int = 3) -> list[str]:
    words = str(text or "").split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    for word in words:
        while len(word) > width:
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:width])
            word = word[width:]
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: max(0, width - 1)] + "…"
    return lines


def _conf_color(confidence) -> str:
    try:
        value = float(confidence)
    except (TypeError, ValueError):
        return "#8794a5"
    if value >= CONF_HIGH:
        return "#0e7c7b"
    if value >= CONF_MID:
        return "#a96a12"
    return "#8e3540"


def _conf_band(confidence) -> str:
    try:
        value = float(confidence)
    except (TypeError, ValueError):
        return "unknown"
    if value >= CONF_HIGH:
        return "high"
    if value >= CONF_MID:
        return "medium"
    return "low"


def _edge_points(src: dict, dst: dict) -> list[tuple[int, int]]:
    sx, sy = src["x"] + src["w"], src["cy"]
    tx, ty = dst["x"], dst["cy"]
    if abs(sy - ty) < 1:
        return [(sx, sy), (tx, ty)]
    mid = (sx + tx) // 2 if tx > sx else sx + 60
    return [(sx, sy), (mid, sy), (mid, ty), (tx, ty)]


def _node_shape(node: dict, box: dict, uid: str) -> str:
    kind = node.get("type") or "task"
    name = node.get("name") or ""
    confidence = node.get("confidence")
    evidence = node.get("evidence") or []
    cx, cy = box["cx"], box["cy"]
    parts = [f'<a href="evidence.html#node-{esc(node.get("id"))}" class="nshape">']

    if kind.endswith("Event"):
        fill = "#e9f5f4" if kind != "endEvent" else "#ffffff"
        stroke = "#0b6b69" if kind == "endEvent" else "#0e7c7b"
        width = 2.4 if kind == "endEvent" else 1.6
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="15" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
        if kind == "startEvent":
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="#0e7c7b" opacity=".9"/>')
        for i, line in enumerate(_wrap(name, 26, 2)):
            parts.append(
                f'<text x="{cx}" y="{cy + 31 + i * 10}" font-size="8.5" fill="#5d7488" '
                f'text-anchor="middle">{esc(line)}</text>'
            )
        badge_x, badge_y = cx + 13, cy - 13

    elif kind.endswith("Gateway"):
        points = f"{cx},{cy - 22} {cx + 22},{cy} {cx},{cy + 22} {cx - 22},{cy}"
        parts.append(f'<polygon points="{points}" fill="#fdf4e4" stroke="#a96a12" stroke-width="1.5"/>')
        parts.append(
            f'<text x="{cx}" y="{cy + 4.5}" font-size="12" fill="#8a5510" '
            f'text-anchor="middle" font-weight="700">×</text>'
        )
        lines = _wrap(name, 24, 2)
        for i, line in enumerate(lines):
            y = cy - 32 - (len(lines) - 1 - i) * 10
            parts.append(
                f'<text x="{cx}" y="{y}" font-size="8.5" fill="#5d7488" '
                f'text-anchor="middle">{esc(line)}</text>'
            )
        badge_x, badge_y = cx + 18, cy - 18

    else:
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        manual = kind in ("userTask", "manualTask")
        fill = "#fdf4e4" if manual else "#f0f7fc"
        stroke = "#dfb87a" if manual else "#9ac4e4"
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.4"/>'
        )
        lines = _wrap(name, 19, 3)
        top = cy - (len(lines) - 1) * 5.7 + 1
        for i, line in enumerate(lines):
            parts.append(
                f'<text x="{cx}" y="{top + i * 11.4}" font-size="10.2" fill="#0b2b45" '
                f'text-anchor="middle" font-weight="600">{esc(line)}</text>'
            )
        if confidence is not None:
            bar_w = max(6, round((w - 20) * min(max(float(confidence), 0.0), 1.0)))
            parts.append(
                f'<rect x="{x + 10}" y="{y + h - 13}" width="{bar_w}" height="3" '
                f'rx="1.5" fill="{_conf_color(confidence)}" opacity=".9"/>'
            )
        badge_x, badge_y = x + w - 12, y + 12

    if evidence:
        parts.append(
            f'<circle cx="{badge_x}" cy="{badge_y}" r="8.5" fill="#0e7c7b"/>'
            f'<text x="{badge_x}" y="{badge_y + 3}" font-size="8" fill="#fff" '
            f'text-anchor="middle" font-weight="700">{len(evidence)}</text>'
        )
    parts.append("</a>")
    return "".join(parts)


def _svg(process: dict, uid: str) -> str:
    geo = render.layout(process)
    lanes = process.get("lanes") or [{"id": "lane_default", "name": "Default"}]
    nodes = _nodes(process)
    edges = [e for e in process.get("edges", []) if isinstance(e, dict)]
    width = geo["width"]
    height = geo["height"]
    lane_height = 180

    parts = [
        f'<svg viewBox="0 0 {width + 56} {height + 40}" width="{width + 56}" '
        f'height="{height + 40}" role="img" '
        f'aria-label="BPMN diagram of {esc(process.get("name", ""))}" '
        f'font-family="ui-sans-serif, Segoe UI, Inter, sans-serif">',
        "<defs>",
        f'<marker id="arrow-{uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
        f'markerHeight="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#7fa6c4"/></marker>',
        "</defs>",
        f'<rect x="16" y="8" width="{width + 24}" height="{height + 20}" rx="4" '
        f'fill="#ffffff" stroke="#b9cfe2"/>',
        '<g transform="translate(0,14)">',
    ]

    for i, lane in enumerate(lanes):
        y = i * lane_height
        parts.append(
            f'<rect x="40" y="{y}" width="{width}" height="{lane_height}" '
            f'fill="{"#fbfdff" if i % 2 == 0 else "#f7fbfe"}"/>'
        )
        parts.append(
            f'<rect x="44" y="{y}" width="106" height="{lane_height}" '
            f'fill="{"#eef5fb" if i % 2 == 0 else "#f2f8fd"}"/>'
        )
        center = y + lane_height // 2
        parts.append(
            f'<text x="97" y="{center}" transform="rotate(-90 97 {center})" '
            f'font-size="10.5" fill="#17517e" text-anchor="middle" '
            f'font-weight="650">{esc(lane.get("name", ""))}</text>'
        )
        if i:
            parts.append(f'<line x1="44" y1="{y}" x2="{40 + width}" y2="{y}" stroke="#cfe0ee"/>')

    parts.append(f'<line x1="150" y1="0" x2="150" y2="{height}" stroke="#cfe0ee"/>')
    parts.append(f'<line x1="44" y1="0" x2="44" y2="{height}" stroke="#cfe0ee"/>')

    for edge in edges:
        src = geo["nodes"].get(edge.get("from"))
        dst = geo["nodes"].get(edge.get("to"))
        if not src or not dst:
            continue
        points = " ".join(f"{x},{y}" for x, y in _edge_points(src, dst))
        parts.append(
            f'<polyline points="{points}" fill="none" stroke="#7fa6c4" stroke-width="1.3" '
            f'marker-end="url(#arrow-{uid})"/>'
        )
        if edge.get("condition"):
            sx, sy = src["x"] + src["w"], src["cy"]
            parts.append(
                f'<text x="{sx + 8}" y="{sy - 6}" font-size="8.5" fill="#5d7488">'
                f'{esc(edge["condition"])}</text>'
            )

    for node in nodes:
        box = geo["nodes"].get(node["id"])
        if box:
            parts.append(_node_shape(node, box, uid))

    parts += ["</g>", "</svg>"]
    return "".join(parts)


# --------------------------------------------------------------------------- #
# locator helpers
# --------------------------------------------------------------------------- #

def _verified_map(audit: dict) -> dict:
    return {
        (r.get("nodeId"), r.get("path"), r.get("startLine")): r.get("ok")
        for r in audit.get("results", [])
        if isinstance(r, dict)
    }


def _locator(evidence: dict) -> str:
    locator = evidence.get("locator") or {}
    kind = (evidence.get("kind") or "").lower()
    if "path" in locator or "file" in locator:
        path = locator.get("path") or locator.get("file")
        start = locator.get("startLine")
        end = locator.get("endLine")
        if start and end and end != start:
            return f"{path}:{start}–{end}"
        if start:
            return f"{path}:{start}"
        return str(path)
    if "page" in locator:
        page = f"p.{locator['page']}"
        bbox = locator.get("bbox")
        if isinstance(bbox, (list, tuple)) and bbox:
            return f"{page} · bbox {','.join(str(v) for v in bbox)}"
        return page
    if "start" in locator and "end" in locator:
        return f"{locator['start']}–{locator['end']}"
    if "start" in locator:
        return str(locator["start"])
    if "region" in locator:
        return f"region {locator['region']}"
    return kind or "locator"


def _value_summary(value: dict) -> tuple[str, str]:
    outcome = (value or {}).get("outcome") or {}
    if not outcome:
        reason = ((value or {}).get("noQuantifiedOutcome") or {}).get("reason")
        return "—", reason or "No quantified outcome"
    baseline, target = outcome.get("baseline"), outcome.get("target")
    unit = outcome.get("unit") or ""
    if baseline is not None or target is not None:
        movement = f"{baseline} → {target} {unit}".strip()
    else:
        movement = outcome.get("statement") or "—"
    return movement, outcome.get("kpi") or outcome.get("statement") or "—"


def _movement_percent(outcome: dict) -> float | None:
    baseline, target = outcome.get("baseline"), outcome.get("target")
    if isinstance(baseline, (int, float)) and isinstance(target, (int, float)) and baseline:
        return abs(float(target) - float(baseline)) / abs(float(baseline)) * 100
    return None


# --------------------------------------------------------------------------- #
# 1. Overview
# --------------------------------------------------------------------------- #

def overview_page(project: dict, run: dict, entries: list[dict], models: dict) -> str:
    total = len(entries)
    accepted = sum(1 for e in entries if e.get("verdict") == "business_process")
    activities = sum(e.get("activities", 0) for e in entries)
    checked = sum(int((e.get("audit") or {}).get("checked", 0)) for e in entries)
    matched = sum(int((e.get("audit") or {}).get("matched", 0)) for e in entries)

    kpis = f"""<div class="wf-kpis">
  <div class="wf-kpi"><div class="v">{total}</div><div class="k">processes</div></div>
  <div class="wf-kpi"><div class="v">{accepted}</div><div class="k">accepted</div></div>
  <div class="wf-kpi"><div class="v">{matched}/{checked}</div><div class="k">quotes verified</div></div>
  <div class="wf-kpi"><div class="v">{activities}</div><div class="k">activities</div></div>
</div>"""

    rows = []
    for entry in entries:
        process = model_of(entry, models)
        links = []
        if entry.get("bpmn"):
            links.append(f'<a href="{esc(entry["bpmn"])}">BPMN</a>')
        if entry.get("cpm"):
            links.append(f'<a href="{esc(entry["cpm"])}">CPM</a>')
        if entry.get("md"):
            links.append(f'<a href="{esc(entry["md"])}">MD</a>')
        audit = entry.get("audit") or {}
        rows.append(
            "<tr>"
            f'<td><a class="atlas-links" href="canvas.html#proc-{esc(slug_of(entry))}">'
            f'<b>{esc(entry.get("name", ""))}</b></a>'
            f'<div class="atlas-sub">{esc(entry.get("domain", ""))}</div></td>'
            f'<td>{_verdict_badge(entry.get("verdict", ""))}</td>'
            f'<td class="atlas-num">{esc(entry.get("score", 0))}</td>'
            f'<td class="atlas-num">{esc(entry.get("activities", 0))}</td>'
            f'<td class="atlas-num">{esc(entry.get("lanes", 0))}</td>'
            f'<td class="atlas-num">{esc(audit.get("matched", 0))}/{esc(audit.get("checked", 0))}</td>'
            f'<td class="atlas-links">{" · ".join(links)}</td>'
            "</tr>"
        )
    process_panel = f"""<div class="wf-panel" style="margin-bottom:12px">
  <div class="wf-panel-head">Extracted processes <span class="right">verdict · score · evidence</span></div>
  <table class="wf-table">
    <thead><tr><th>Process</th><th>Verdict</th><th>Score</th><th>Activities</th><th>Lanes</th><th>Evidence</th><th>Artefacts</th></tr></thead>
    <tbody>{''.join(rows) or '<tr><td colspan="7">No processes extracted.</td></tr>'}</tbody>
  </table>
</div>"""

    value_rows = []
    for entry in entries:
        process = model_of(entry, models)
        movement, metric = _value_summary(process.get("value") or {})
        outcome = ((process.get("value") or {}).get("outcome") or {})
        if outcome:
            value_rows.append(
                "<tr>"
                f'<td>{esc(entry.get("name", ""))}</td>'
                f'<td>{esc(", ".join((process.get("value") or {}).get("lever") or []))}</td>'
                f'<td>{esc(metric)}</td><td class="atlas-num">{esc(movement)}</td>'
                f'<td>{esc(outcome.get("horizon") or "—")}</td>'
                f'<td><span class="wf-badge wf-badge--mod">{esc(outcome.get("basis") or "—")}</span></td>'
                "</tr>"
            )
        else:
            value_rows.append(
                "<tr>"
                f'<td>{esc(entry.get("name", ""))}</td>'
                f'<td>{esc(", ".join((process.get("value") or {}).get("lever") or ["—"]))}</td>'
                f'<td colspan="3" class="atlas-sub">{esc(metric)}</td>'
                '<td><span class="wf-badge wf-badge--del">unquantified</span></td>'
                "</tr>"
            )
    value_panel = f"""<div class="wf-panel" style="margin-bottom:12px">
  <div class="wf-panel-head">Business outcomes <span class="right">metric · movement · basis</span></div>
  <table class="wf-table">
    <thead><tr><th>Process</th><th>Lever</th><th>Metric</th><th>Baseline → target</th><th>Horizon</th><th>Basis</th></tr></thead>
    <tbody>{''.join(value_rows) or '<tr><td colspan="6">No value captured.</td></tr>'}</tbody>
  </table>
</div>"""

    manifest_panel = f"""<div class="wf-panel">
  <div class="wf-panel-head">Run manifest</div>
  <div class="wf-panel-body">
    {_kv([
        ("Repository", f'<span class="atlas-num">{esc(run.get("repo", ""))}</span>'),
        ("Configuration", f'<span class="atlas-num">{esc(run.get("config") or "defaults, auto-discovery")}</span>'),
        ("Provider", esc(f'{run.get("provider", "")} · {run.get("model", "")}')),
        ("Files scanned", f'<span class="atlas-num">{esc(run.get("filesScanned", 0))}</span>'),
        ("Signals", f'<span class="atlas-num">{esc(run.get("signalsFound", 0))}</span>'),
        ("Generated", f'<span class="atlas-num">{esc(run.get("generatedAt", ""))}</span>'),
    ])}
  </div>
</div>"""

    body = kpis + process_panel + value_panel + manifest_panel

    inspector = (
        _base_inspector(project, run, entries, models)
        + _ins_sec("Views", (
            '<div class="atlas-sub" style="line-height:1.9">'
            '<a class="atlas-links" href="canvas.html">Canvas</a> — BPMN lanes and evidence counts<br>'
            '<a class="atlas-links" href="evidence.html">Evidence</a> — locators, quotes, verification<br>'
            '<a class="atlas-links" href="portfolio.html">Value</a> — movement, effort, priority<br>'
            '<a class="atlas-links" href="review.html">Review</a> — queue and version diff'
            '</div>'
        ))
        + _ins_sec("Note", (
            '<div class="wf-note">Static output generated from source. '
            'Every activity carries a code locator and a verbatim quote; '
            'a partial verdict means the sequence is real but the contract is incomplete.</div>'
        ))
    )

    toolbar = _toolbar("Overview", f'{project.get("id", "")} · {run.get("generatedAt", "")}',
                       f'<span class="wf-status wf-status--ok">{accepted}/{total} accepted</span>'
                       f'<span class="wf-status">{esc(run.get("validatorVersion", ""))}</span>')

    return _shell(project, run, entries, models, "index.html", "Overview",
                  toolbar, body, inspector)


# --------------------------------------------------------------------------- #
# 2. BPMN canvas
# --------------------------------------------------------------------------- #

def canvas_page(project: dict, run: dict, entries: list[dict], models: dict) -> str:
    blocks = []
    drawn = 0
    total_nodes = 0
    for entry in entries:
        process = model_of(entry, models)
        if not _nodes(process):
            continue
        drawn += 1
        nodes = _nodes(process)
        total_nodes += len(nodes)
        slug = slug_of(entry)
        activities = [n for n in nodes if (n.get("type") or "").endswith("Task")]
        scope = process.get("scope") or {}
        value = process.get("value") or {}
        movement, metric = _value_summary(value)
        findings = entry.get("findings") or []
        audit = entry.get("audit") or {}
        links = [f'<a href="{esc(entry.get("cpm"))}">CPM</a>']
        if entry.get("bpmn"):
            links.append(f'<a href="{esc(entry["bpmn"])}">BPMN</a>')
        if entry.get("md"):
            links.append(f'<a href="{esc(entry["md"])}">MD</a>')
        links.append(f'<a href="evidence.html#proc-{esc(slug)}">Evidence</a>')
        finding_pill = (
            f'<span class="wf-status wf-status--draft">{len(findings)} finding'
            f'{"s" if len(findings) != 1 else ""}</span>' if findings else ""
        )

        blocks.append(f"""<div class="atlas-sheetblock" id="proc-{esc(slug)}">
  <div class="atlas-sheethead">
    <span class="n">{esc(entry.get("name", ""))}</span>
    {_verdict_badge(entry.get("verdict", ""))}
    <span class="wf-status wf-status--ok">{esc(audit.get("matched", 0))}/{esc(audit.get("checked", 0))} evidence</span>
    {finding_pill}
    <span class="atlas-sheetmeta">{esc(process.get("domain", ""))} · score {esc(entry.get("score", 0))} ·
      {len(activities)} activities · {len(process.get("lanes") or [])} lanes</span>
    <span class="atlas-sheetlinks">{' '.join(links)}</span>
  </div>
  <div class="wf-sheet atlas-sheet">{_svg(process, f"p{drawn}")}</div>
  <div class="atlas-sheetfoot">
    <span><span class="k">trigger</span>{esc(scope.get("trigger") or "—")}</span>
    <span><span class="k">outcome</span>{esc(scope.get("outcome") or "—")}</span>
    <span><span class="k">value</span>{esc(metric)} · {esc(movement)}</span>
  </div>
</div>""")

    if not blocks:
        body = ('<div class="atlas-empty">No process model was accepted, so there is no canvas to draw. '
                'The <a class="atlas-links" href="review.html">review queue</a> lists what was rejected and why.</div>')
    else:
        body = "".join(blocks)

    footer = (
        '<span><span class="k">evidence</span>teal count per node</span>'
        '<span><span class="k">confidence</span>teal ≥0.85 · amber 0.70–0.85 · rose &lt;0.70</span>'
        '<span><span class="k">heat</span>amber = manual step</span>'
        '<span><span class="k">locator</span>path:line · page+bbox · timecode</span>'
        '<span style="margin-left:auto"><span class="k">source</span>CPM → BPMN DI</span>'
    )

    proc_blocks = []
    for entry in entries:
        process = model_of(entry, models)
        if not _nodes(process):
            continue
        movement, metric = _value_summary(process.get("value") or {})
        scope = process.get("scope") or {}
        links = f'<a class="atlas-links" href="{esc(entry.get("cpm"))}">CPM</a>'
        if entry.get("bpmn"):
            links += f' · <a class="atlas-links" href="{esc(entry["bpmn"])}">BPMN</a>'
        if entry.get("md"):
            links += f' · <a class="atlas-links" href="{esc(entry["md"])}">MD</a>'
        proc_blocks.append(f"""<div style="padding:0 0 10px;margin-bottom:10px;border-bottom:1px solid var(--line-2)">
  <div style="font-weight:650;color:var(--blue-900);font-size:12px">
    <a class="atlas-links" href="#proc-{esc(slug_of(entry))}">{esc(entry.get("name", ""))}</a>
    {_verdict_badge(entry.get("verdict", ""))}</div>
  <div class="atlas-sub" style="margin-top:3px">{esc(entry.get("score", 0))}/100 ·
    {esc(entry.get("activities", 0))} activities · {esc(entry.get("lanes", 0))} lanes</div>
  <div class="atlas-sub">Trigger: {esc(scope.get("trigger") or "—")}</div>
  <div class="atlas-sub">Outcome: {esc(scope.get("outcome") or "—")}</div>
  <div class="atlas-sub">Value: {esc(metric)} · {esc(movement)}</div>
  <div class="wf-note">{links}</div>
</div>""")

    inspector = (
        _ins_head("Project model", project.get("name", ""),
                  f'{project.get("id", "")} · CPM 1.0')
        + _ins_sec("Processes", "".join(proc_blocks) or '<div class="atlas-sub">No models.</div>')
        + _ins_sec("Run", _run_kv(run))
        + _ins_sec("Evidence", _coverage_meter(
            sum(int((e.get("audit") or {}).get("matched", 0)) for e in entries),
            sum(int((e.get("audit") or {}).get("checked", 0)) for e in entries)))
        + _ins_sec("Model reference", _model_ref(project))
    )

    toolbar = _toolbar(
        "BPMN canvas",
        f'{drawn} diagrams · {total_nodes} elements',
        f'<span class="wf-status wf-status--ok">evidence on</span>'
        f'<span class="wf-status">heat: task type</span>'
        f'<span class="wf-status">fit: actual size</span>'
    )

    return _shell(project, run, entries, models, "canvas.html", "Canvas",
                  toolbar, body, inspector, scroll=False, footer=footer)


# --------------------------------------------------------------------------- #
# 3. Evidence and provenance
# --------------------------------------------------------------------------- #

def evidence_page(project: dict, run: dict, entries: list[dict], models: dict) -> str:
    sections = []
    total_quotes = total_verified = 0
    coverage_rows = []
    unresolved_items = []

    for entry in entries:
        process = model_of(entry, models)
        nodes = _nodes(process)
        if not nodes:
            continue
        slug = slug_of(entry)
        audit = entry.get("audit") or {}
        verified = _verified_map(audit)
        lanes = {lane.get("id"): lane.get("name") for lane in process.get("lanes", [])}
        coverage_rows.append(
            f'<div style="margin-bottom:9px"><div class="wf-meter-row">'
            f'<span>{esc(entry.get("name", ""))}</span>'
            f'<span>{esc(audit.get("matched", 0))}/{esc(audit.get("checked", 0))}</span></div>'
            + _coverage_meter(int(audit.get("matched", 0)), int(audit.get("checked", 0)))
            + "</div>"
        )
        for item in audit.get("unresolved") or []:
            unresolved_items.append(
                f'<div class="wf-ev"><div class="wf-ev-top">'
                f'<span class="wf-ev-kind wf-ev-kind--code">CODE</span>'
                f'<span class="wf-ev-loc">{esc(item.get("path"))}:{esc(item.get("startLine"))}</span></div>'
                f'<div class="atlas-sub atlas-risk">{esc(item.get("reason", ""))}</div></div>'
            )

        cards = []
        for node in nodes:
            entries_for_node = node.get("evidence") or []
            blocks = []
            for evidence in entries_for_node:
                locator = evidence.get("locator") or {}
                is_code = "path" in locator or "file" in locator
                verified_here = False
                if is_code:
                    key = (node.get("id"), locator.get("path") or locator.get("file"),
                           locator.get("startLine"))
                    ok = verified.get(key)
                    if ok is True:
                        status = '<span class="wf-badge wf-badge--add">verified</span>'
                        verified_here = True
                    elif ok is False:
                        status = '<span class="wf-badge wf-badge--del">mismatch</span>'
                    else:
                        status = '<span class="wf-badge">not audited</span>'
                    kind_css = "wf-ev-kind wf-ev-kind--code"
                else:
                    status = '<span class="wf-badge">source not read offline</span>'
                    kind_css = "wf-ev-kind wf-ev-kind--time"
                total_quotes += 1
                if verified_here:
                    total_verified += 1
                blocks.append(f"""<div class="wf-ev">
  <div class="wf-ev-top">
    <span class="{kind_css}">{esc(evidence.get("kind") or "source")}</span>
    <span class="wf-ev-loc">{esc(_locator(evidence))}</span>
    {status}
    <span class="wf-ev-conf">{esc(evidence.get("confidence", "—"))}</span>
  </div>
  <q>{esc(evidence.get("quote") or "")}</q>
</div>""")
            if not blocks:
                blocks.append('<div class="atlas-empty">This element has no evidence entry. '
                              'It is an assertion, not an extraction.</div>')
            confidence = node.get("confidence")
            try:
                width = round(min(max(float(confidence), 0.0), 1.0) * 100)
            except (TypeError, ValueError):
                width = 0
            cards.append(f"""<div class="wf-panel atlas-node" id="node-{esc(node.get("id"))}">
  <div class="wf-panel-head">
    <span class="nm">{esc(node.get("name", ""))}</span>
    <span class="right">{esc(CATEGORY_LABEL.get(node.get("type"), node.get("type") or "task"))}
      · {esc(lanes.get(node.get("laneId"), "—"))} · {esc(node.get("id"))}</span>
  </div>
  <div class="wf-panel-body">
    <div class="wf-meter"><i style="width:{width}%"></i></div>
    <div class="wf-meter-row"><span>confidence {esc(confidence if confidence is not None else "—")} · {esc(_conf_band(confidence))}</span><span>{len(entries_for_node)} citation(s)</span></div>
    <div style="height:9px"></div>
    {''.join(blocks)}
  </div>
</div>""")

        sections.append(f"""<div class="atlas-sheethead" id="proc-{esc(slug)}" style="margin-top:6px">
  <span class="n">{esc(entry.get("name", ""))}</span>
  <span class="wf-status">{len(nodes)} elements</span>
  <span class="wf-status wf-status--ok">{esc(audit.get("matched", 0))}/{esc(audit.get("checked", 0))} verified</span>
  <span class="atlas-sheetlinks"><a href="canvas.html#proc-{esc(slug)}">← Canvas</a></span>
</div>
{''.join(cards)}""")

    body = "".join(sections) or (
        '<div class="atlas-empty">No extracted elements, so no provenance to show.</div>')

    inspector = (
        _base_inspector(project, run, entries, models)
        + _ins_sec("Coverage by process", "".join(coverage_rows) or '<div class="atlas-sub">No models.</div>')
        + _ins_sec("Unresolved", "".join(unresolved_items) or '<div class="atlas-sub">Every code quote resolves at its stated location.</div>')
        + _ins_sec("Method", (
            '<div class="wf-note">The standalone validator cannot read sources, so it reports '
            'verbatim as unverified. The agent opens every code locator, normalises whitespace '
            'and compares the quote to the stated lines. PDF, image and video locators are '
            'recorded but not re-opened in this build.</div>'
        ))
    )

    toolbar = _toolbar(
        "Evidence ledger",
        f'{total_quotes} citations · {total_verified} verified',
        f'<span class="wf-status wf-status--ok">{total_verified}/{total_quotes} verified</span>'
        f'<span class="wf-status">confidence gate 0.70</span>'
    )

    return _shell(project, run, entries, models, "evidence.html", "Evidence",
                  toolbar, body, inspector)


# --------------------------------------------------------------------------- #
# 4. Portfolio and value
# --------------------------------------------------------------------------- #

def portfolio_page(project: dict, run: dict, entries: list[dict], models: dict) -> str:
    quantified = []
    unquantified = []
    all_activities = 0
    checked = matched = 0
    for entry in entries:
        process = model_of(entry, models)
        activities = [n for n in _nodes(process) if (n.get("type") or "").endswith("Task")]
        effort = len(activities) or int(entry.get("activities") or 0)
        all_activities += effort
        audit = entry.get("audit") or {}
        checked += int(audit.get("checked") or 0)
        matched += int(audit.get("matched") or 0)
        outcome = ((process.get("value") or {}).get("outcome") or {}) if process else {}
        movement = _movement_percent(outcome)
        row = {
            "name": entry.get("name", ""),
            "verdict": entry.get("verdict", ""),
            "domain": entry.get("domain", ""),
            "effort": max(effort, 1),
            "movement": movement,
            "outcome": outcome,
            "lever": (process.get("value") or {}).get("lever") if process else [],
        }
        if movement is None:
            unquantified.append(row)
        else:
            row["priority"] = movement / max(effort, 1)
            quantified.append(row)

    quantified.sort(key=lambda r: r["priority"], reverse=True)

    kpis = f"""<div class="wf-kpis">
  <div class="wf-kpi"><div class="v">{len(entries)}</div><div class="k">processes</div></div>
  <div class="wf-kpi"><div class="v">{len(quantified)}</div><div class="k">quantified outcomes</div></div>
  <div class="wf-kpi"><div class="v">{all_activities}</div><div class="k">activities</div></div>
  <div class="wf-kpi"><div class="v">{matched}/{checked}</div><div class="k">quotes verified</div></div>
</div>"""

    filters = f"""<div class="wf-filters">
  <span class="wf-select">Domain: <b>{esc(", ".join(sorted({str(e.get("domain") or "—") for e in entries})) or "—")}</b></span>
  <span class="wf-select">Lever: <b>{esc(", ".join(sorted({str(l) for e in entries for l in (((model_of(e, models).get("value") or {}).get("lever")) or [])})) or "—")}</b></span>
  <span class="wf-select">Basis: <b>{esc(", ".join(sorted({str(((model_of(e, models).get("value") or {}).get("outcome") or {}).get("basis") or "—") for e in entries})) or "—")}</b></span>
  <span class="wf-select">Confidence: <b>≥ 0.70</b></span>
  <span style="margin-left:auto;font-family:var(--font-mono);font-size:9px;color:var(--muted-2)">
    formula priority@1.0 · {len(entries)} processes</span>
</div>"""

    rank_rows = "".join(
        f"<tr><td class='atlas-num'>{i}</td>"
        f"<td><b>{esc(r['name'])}</b><div class='atlas-sub'>{esc(r['domain'])}</div></td>"
        f"<td>{esc(r['outcome'].get('kpi') or '—')}</td>"
        f"<td class='atlas-num'>{esc(_value_summary({'outcome': r['outcome']})[0])}</td>"
        f"<td class='atlas-num'>{r['movement']:.0f}%</td>"
        f"<td class='atlas-num'>{r['effort']}</td>"
        f"<td class='atlas-num'><b>{r['priority']:.1f}</b></td>"
        f"<td>{esc(r['outcome'].get('horizon') or '—')}</td>"
        f"<td><span class='wf-badge wf-badge--mod'>{esc(r['outcome'].get('basis') or '—')}</span></td></tr>"
        for i, r in enumerate(quantified, start=1)
    ) or '<tr><td colspan="9" class="atlas-sub">No process states a baseline and a target.</td></tr>'

    unquantified_rows = "".join(
        f"<tr><td>{esc(r['name'])}</td><td>{esc(r['domain'])}</td>"
        f"<td>{esc(', '.join(r['lever'] or ['—']))}</td>"
        f"<td class='atlas-sub'>{esc(((r['outcome'].get('statement') or 'No quantified outcome')))}</td></tr>"
        for r in unquantified
    ) or '<tr><td colspan="4" class="atlas-sub">Nothing to list — every extracted process is quantified.</td></tr>'

    matrix_panel = f"""<div class="wf-panel">
  <div class="wf-panel-head">Priority matrix
    <span class="right">value vs. effort · bubble = process</span></div>
  <div class="wf-panel-body">{_matrix(quantified)}
    <div class="wf-diff-legend" style="margin-top:8px">
      <span><span style="color:#0e7c7b">●</span> accepted</span>
      <span><span style="color:#a96a12">●</span> partial</span>
      <span>movement = |target − baseline| ÷ baseline</span>
      <span>effort = task count</span>
    </div>
  </div>
</div>"""

    method_panel = f"""<div class="wf-panel">
  <div class="wf-panel-head">Method</div>
  <div class="wf-panel-body">
    <div class="atlas-sub" style="line-height:1.8;margin-bottom:8px">
      Priority = movement ÷ activities. It ranks where to look first; it is not a
      financial model and it never fills a missing number.
    </div>
    {_kv([
        ("Quantified", f'<span class="atlas-num">{len(quantified)}</span>'),
        ("Unquantified", f'<span class="atlas-num">{len(unquantified)}</span>'),
        ("Basis", esc(", ".join(sorted({str(r["outcome"].get("basis") or "—") for r in quantified})) or "—")),
        ("Coverage", f'<span class="atlas-num">{matched}/{checked}</span>'),
    ])}
  </div>
</div>"""

    ranked_panel = f"""<div class="wf-panel" style="margin-bottom:12px">
  <div class="wf-panel-head">Ranked by priority <span class="right">movement ÷ effort</span></div>
  <div class="atlas-tablewrap">
    <table class="wf-table">
      <thead><tr><th>#</th><th>Process</th><th>Metric</th><th>Baseline → target</th><th>Movement</th><th>Effort</th><th>Priority</th><th>Horizon</th><th>Basis</th></tr></thead>
      <tbody>{rank_rows}</tbody>
    </table>
  </div>
</div>"""

    unquantified_panel = f"""<div class="wf-panel">
  <div class="wf-panel-head">Unquantified <span class="right">named, not estimated</span></div>
  <div class="atlas-tablewrap">
    <table class="wf-table">
      <thead><tr><th>Process</th><th>Domain</th><th>Lever</th><th>Stated outcome</th></tr></thead>
      <tbody>{unquantified_rows}</tbody>
    </table>
  </div>
</div>"""

    body = filters + kpis + f'<div class="atlas-cols">{matrix_panel}{method_panel}</div>' + ranked_panel + unquantified_panel

    inspector = (
        _base_inspector(project, run, entries, models)
        + _ins_sec("Assumptions", (
            '<div class="wf-note">Baselines and targets come from the extraction '
            'or the configuration, with the basis recorded per process. Unquantified '
            'processes stay unquantified.</div>'
        ))
        + _ins_sec("Levers", (
            '<div class="atlas-sub">'
            + esc(", ".join(sorted({str(l) for e in entries for l in (((model_of(e, models).get("value") or {}).get("lever")) or [])})) or "—")
            + '</div>'
        ))
    )

    toolbar = _toolbar(
        "Portfolio value",
        f'{len(quantified)} quantified · {len(unquantified)} unquantified',
        f'<span class="wf-status wf-status--ok">{len(quantified)} ranked</span>'
        f'<span class="wf-status">basis: {esc(", ".join(sorted({str(r["outcome"].get("basis") or "—") for r in quantified})) or "—")}</span>'
    )

    return _shell(project, run, entries, models, "portfolio.html", "Value",
                  toolbar, body, inspector)


def _matrix(rows: list[dict]) -> str:
    if not rows:
        return ('<div class="atlas-empty">No process has both a baseline and a target, so no matrix '
                'can be plotted. Configure a value outcome to populate this view.</div>')
    width, height = 560, 300
    left, top, plot_w, plot_h = 76, 24, 452, 224
    x_max = max(5, max(r["effort"] for r in rows))
    y_max = max(20.0, math.ceil(max(r["movement"] for r in rows) / 10.0) * 10)

    def px(effort: float) -> float:
        return left + (effort / x_max) * plot_w

    def py(movement: float) -> float:
        return top + plot_h - (min(movement, y_max) / y_max) * plot_h

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" width="{width}" height="{height}" '
        f'aria-label="Value versus effort matrix" font-family="ui-sans-serif, Segoe UI, Inter, sans-serif">',
        f'<rect x="{left}" y="{top}" width="{plot_w}" height="{plot_h}" fill="#fbfdff" stroke="#e7f0f8"/>',
    ]
    for frac in (0.25, 0.5, 0.75):
        y = top + plot_h * (1 - frac)
        parts.append(
            f'<line x1="{left}" y1="{y:.0f}" x2="{left + plot_w}" y2="{y:.0f}" '
            f'stroke="#eef3f8" stroke-dasharray="3 4"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.0f}" font-size="8.5" fill="#8794a5" '
            f'text-anchor="end">{frac * y_max:.0f}%</text>'
        )
    parts.append(
        f'<line x1="{left + plot_w / 2:.0f}" y1="{top}" x2="{left + plot_w / 2:.0f}" '
        f'y2="{top + plot_h}" stroke="#d5e3f0" stroke-dasharray="3 4"/>'
    )
    parts.append(
        f'<line x1="{left}" y1="{top + plot_h / 2:.0f}" x2="{left + plot_w}" '
        f'y2="{top + plot_h / 2:.0f}" stroke="#d5e3f0" stroke-dasharray="3 4"/>'
    )
    quadrants = (
        (left + 8, top + 16, "PLAN", "start"),
        (left + plot_w - 8, top + 16, "DEFER", "end"),
        (left + 8, top + plot_h - 8, "QUICK WINS", "start"),
        (left + plot_w - 8, top + plot_h - 8, "MONITOR", "end"),
    )
    for x, y, label, anchor in quadrants:
        parts.append(
            f'<text x="{x}" y="{y}" font-size="8" fill="#9ab0c2" text-anchor="{anchor}" '
            f'font-family="ui-monospace, monospace">{label}</text>'
        )
    parts.append(f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#b9cfe2"/>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#b9cfe2"/>')
    parts.append(
        f'<text x="{left + plot_w / 2:.0f}" y="{top + plot_h + 28}" font-size="9" fill="#5d7488" '
        f'text-anchor="middle">manual effort → tasks in the process</text>'
    )
    parts.append(
        f'<text x="14" y="{top + plot_h / 2:.0f}" font-size="9" fill="#5d7488" text-anchor="middle" '
        f'transform="rotate(-90 14 {top + plot_h / 2:.0f})">quantified movement → %</text>'
    )
    for row in rows:
        x, y = px(row["effort"]), py(row["movement"])
        color = "#0e7c7b" if row["verdict"] == "business_process" else "#a96a12"
        parts.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="9" fill="{color}" opacity=".85"/>'
            f'<title>{esc(row["name"])}: {row["movement"]:.0f}% movement, '
            f'{row["effort"]} activities, priority {row["priority"]:.1f}</title>'
        )
        parts.append(
            f'<text x="{x:.0f}" y="{y + 21:.0f}" font-size="8.5" fill="#243b53" '
            f'text-anchor="middle">{esc(row["name"][:22])}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


# --------------------------------------------------------------------------- #
# 5. Review queue and version diff
# --------------------------------------------------------------------------- #

def review_page(project: dict, run: dict, entries: list[dict], models: dict) -> str:
    queue = []
    clean = []
    for entry in entries:
        process = model_of(entry, models)
        audit = entry.get("audit") or {}
        findings = entry.get("findings") or []
        unresolved = audit.get("unresolved") or []
        reasons = []
        if entry.get("verdict") != "business_process":
            reasons.append(f"verdict <b>{esc(entry.get('verdict'))}</b>")
        if findings:
            reasons.append(f"{len(findings)} validator finding(s)")
        if unresolved:
            reasons.append(f"{len(unresolved)} unresolved quote(s)")
        if not process:
            reasons.append("no CPM written")
        item = {"entry": entry, "reasons": reasons, "findings": findings, "unresolved": unresolved}
        (queue if reasons else clean).append(item)

    queue_cards = []
    for item in queue:
        entry = item["entry"]
        findings = "".join(
            f'<li><span class="wf-badge wf-badge--mod">{esc(f.get("code", ""))}</span> '
            f'{esc(f.get("message", ""))} <span class="atlas-sub">→ {esc(f.get("remediation") or "")}</span></li>'
            for f in item["findings"]
        )
        unresolved = "".join(
            f'<li><code>{esc(u.get("path"))}:{esc(u.get("startLine"))}</code> '
            f'<span class="atlas-sub">{esc(u.get("reason", ""))}</span></li>'
            for u in item["unresolved"]
        )
        links = f'<a class="atlas-links" href="{esc(entry.get("report"))}">validation.json</a>'
        if entry.get("extraction"):
            links += f' · <a class="atlas-links" href="{esc(entry["extraction"])}">extraction.json</a>'
        if entry.get("md"):
            links += f' · <a class="atlas-links" href="{esc(entry["md"])}">Markdown</a>'
        finding_block = (
            '<ul style="margin:6px 0 8px;padding-left:18px;line-height:1.8">' + findings + "</ul>"
        ) if findings else ""
        unresolved_block = (
            '<div class="wf-panel-head" style="border:0;padding:6px 0 2px">Unresolved quotes</div>'
            '<ul style="margin:0;padding-left:18px;line-height:1.8">' + unresolved + "</ul>"
        ) if unresolved else ""
        queue_cards.append(f"""<div class="wf-panel" style="margin-bottom:10px">
  <div class="wf-panel-head">{esc(entry.get("name", ""))} {_verdict_badge(entry.get("verdict", ""))}
    <span class="right">{' · '.join(item['reasons'])}</span></div>
  <div class="wf-panel-body">
    {finding_block}{unresolved_block}
    <div class="atlas-sub">{links}</div>
  </div>
</div>""")

    if not queue_cards:
        queue_cards.append("""<div class="wf-panel" style="margin-bottom:10px">
  <div class="wf-panel-head">Queue empty</div>
  <div class="wf-panel-body atlas-sub">Every extracted process passed both the identity and the
  compliance gate, and every quote resolved at its stated location.</div>
</div>""")

    diffs = []
    first_run = []
    for entry in entries:
        diff = entry.get("diff") or {}
        if not diff.get("available"):
            if entry.get("cpm"):
                first_run.append(esc(entry.get("name", "")))
            continue
        added = "".join(f'<li><span class="wf-badge wf-badge--add">added</span> {esc(n)}</li>'
                        for n in diff.get("added", []))
        removed = "".join(f'<li><span class="wf-badge wf-badge--del">removed</span> {esc(n)}</li>'
                          for n in diff.get("removed", []))
        renamed = "".join(
            f'<li><span class="wf-badge wf-badge--mod">renamed</span> '
            f'{esc(r.get("from"))} → {esc(r.get("to"))}</li>'
            for r in diff.get("renamed", [])
        )
        changes = "".join(
            f'<li>{esc(c.get("label"))}: <span class="atlas-num">{esc(c.get("from"))} → {esc(c.get("to"))}</span></li>'
            for c in diff.get("scope", [])
        )
        edge_total = int(diff.get("edgeAdded") or 0) + int(diff.get("edgeRemoved") or 0)
        edge_line = (
            f'<li>Sequence flows: <span class="atlas-ok">+{int(diff.get("edgeAdded") or 0)}</span> '
            f'<span class="atlas-risk">−{int(diff.get("edgeRemoved") or 0)}</span></li>'
        ) if edge_total else ""
        verdict = diff.get("verdict") or {}
        verdict_line = (
            f'<span class="wf-badge wf-badge--mod">verdict {esc(verdict.get("from"))} → {esc(verdict.get("to"))}</span>'
            if verdict.get("from") and verdict.get("from") != verdict.get("to") else ""
        )
        none = '<li class="atlas-sub">No node additions or removals.</li>'
        scope_block = (
            '<div class="wf-panel-head" style="border:0;padding:8px 0 2px">Scope</div>'
            '<ul style="margin:0;padding-left:18px;line-height:1.9">' + changes + "</ul>"
        ) if changes else ""
        diffs.append(f"""<div class="wf-panel" style="margin-bottom:10px">
  <div class="wf-panel-head">{esc(entry.get("name", ""))}
    <span class="wf-status">{diff.get("changes", 0)} change(s)</span> {verdict_line}
    <span class="right">baseline {esc(diff.get("baselineAt") or "previous run")}</span></div>
  <div class="wf-panel-body">
    <div class="atlas-sub" style="margin-bottom:6px">nodes {esc(diff.get("nodeCount", {}).get("from"))} →
      {esc(diff.get("nodeCount", {}).get("to"))} · edges {esc(diff.get("edgeCount", {}).get("from"))} →
      {esc(diff.get("edgeCount", {}).get("to"))}</div>
    <ul style="margin:0;padding-left:0;list-style:none;line-height:1.9">
      {added or removed or none}
      {renamed}
      {edge_line}
    </ul>
    {scope_block}
  </div>
</div>""")

    if not diffs:
        diffs.append(f"""<div class="wf-panel">
  <div class="wf-panel-head">No baseline</div>
  <div class="wf-panel-body atlas-sub">This run wrote the first CPM for
  {", ".join(first_run) or "every process"}. A second run against the same sources
  produces a node-level diff here.</div>
</div>""")

    clean_list = "".join(f"<li>{esc(item['entry'].get('name', ''))}</li>" for item in clean)
    body = f"""<div class="wf-panel" style="margin-bottom:12px">
  <div class="wf-panel-head">Review queue <span class="right">{len(queue)} item(s)</span></div>
  <div class="wf-panel-body">{''.join(queue_cards)}</div>
</div>

<div class="wf-panel" style="margin-bottom:12px">
  <div class="wf-panel-head">Clean <span class="right">passed identity, compliance and evidence</span></div>
  <div class="wf-panel-body">
    <ul style="margin:0;padding-left:18px;line-height:1.9">{clean_list or '<li class="atlas-sub">No processes in this bucket.</li>'}</ul>
  </div>
</div>

<div class="wf-panel">
  <div class="wf-panel-head">Version diff <span class="right">current CPM vs. previous run</span></div>
  <div class="wf-panel-body">{''.join(diffs)}</div>
</div>"""

    inspector = (
        _base_inspector(project, run, entries, models)
        + _ins_sec("Queue", _kv([
            ("To review", f'<span class="atlas-num">{len(queue)}</span>'),
            ("Clean", f'<span class="atlas-num">{len(clean)}</span>'),
            ("Findings", f'<span class="atlas-num">{sum(len(i["findings"]) for i in queue)}</span>'),
            ("Unresolved", f'<span class="atlas-num">{sum(len(i["unresolved"]) for i in queue)}</span>'),
        ]))
        + _ins_sec("Review policy", (
            '<div class="wf-note">This surface is read-only. Accept, edit and dispute are '
            'product actions specified in the wireframes; an extraction run can only surface '
            'what needs a decision and what changed. Approvals belong to the review workflow.</div>'
        ))
    )

    toolbar = _toolbar(
        "Review",
        f'{len(queue)} to review · {len(clean)} clean',
        f'<span class="wf-status wf-status--draft">{len(queue)} queued</span>'
        f'<span class="wf-status wf-status--ok">{len(clean)} clean</span>'
        f'<span class="wf-status">{esc(run.get("generatedAt", ""))}</span>'
    )

    return _shell(project, run, entries, models, "review.html", "Review",
                  toolbar, body, inspector)


# --------------------------------------------------------------------------- #
# entry point
# --------------------------------------------------------------------------- #

def write_all(project_dir: Path, manifest: dict, models: dict) -> list[Path]:
    """Write the overview and the four generated views next to each other."""
    project = manifest.get("project", {})
    entries = manifest.get("processes", [])
    pages = {
        "index.html": overview_page(project, manifest, entries, models),
        "canvas.html": canvas_page(project, manifest, entries, models),
        "evidence.html": evidence_page(project, manifest, entries, models),
        "portfolio.html": portfolio_page(project, manifest, entries, models),
        "review.html": review_page(project, manifest, entries, models),
    }
    written = []
    for name, text in pages.items():
        path = project_dir / name
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written
