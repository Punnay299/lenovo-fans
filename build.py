#!/usr/bin/env python3
"""Build index.html from data.json using only the Python standard library."""

from collections import Counter
import html
import json
from pathlib import Path
import re
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "data.json"
OUT_PATH = HERE / "index.html"

MISSING = "\u2013"  # en dash

TOTAL_LABELS = [
    ("all", "All dumps"),
    ("fan_method", "Fan Method"),
    ("fan_test", "Fan Test"),
    ("full_speed", "Full Speed"),
    ("fan_method_and_fan_test", "Fan Method and Fan Test"),
    ("fan_method_and_full_speed", "Fan Method and Full Speed"),
    ("fan_test_and_full_speed", "Fan Test and Full Speed"),
    ("all_three", "All three"),
    (
        "fan_method_and_full_speed_without_fan_test",
        "Fan Method and Full Speed, without Fan Test",
    ),
    ("none_of_the_three", "None of the three"),
]

LINUXHW_FOLDER_URL = "https://github.com/linuxhw/ACPI/tree/master/Notebook/Lenovo"

CSS = """\
:root {
  color-scheme: light dark;
  --bg: #ffffff;
  --fg: #000000;
  --line: #888888;
  --line-light: #cccccc;
  --th-bg: #eeeeee;
  --row-alt: #f7f7f7;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #111111;
    --fg: #eeeeee;
    --line: #666666;
    --line-light: #333333;
    --th-bg: #222222;
    --row-alt: #181818;
  }
}

* {
  box-sizing: border-box;
}

html, body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--fg);
  font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-size: 14px;
  line-height: 1.45;
}

main {
  max-width: 74rem;
  margin: 0 auto;
  padding: 1.5rem 1rem 3rem;
}

h1 {
  font-size: 1.6rem;
  line-height: 1.2;
  margin: 0 0 0.75rem;
  border-bottom: 1px solid var(--fg);
  padding-bottom: 0.35rem;
}

h2 {
  font-size: 1.2rem;
  line-height: 1.25;
  margin: 2rem 0 0.6rem;
  border-bottom: 1px solid var(--line);
  padding-bottom: 0.2rem;
}

h3 {
  font-size: 1.02rem;
  line-height: 1.3;
  margin: 0 0 0.45rem;
}

h4 {
  font-size: 0.92rem;
  margin: 0.85rem 0 0.25rem;
}

p {
  margin: 0.5rem 0;
  max-width: 72ch;
}

a {
  color: var(--fg);
  text-decoration: underline;
  text-underline-offset: 2px;
}

code, .mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.92em;
}

.notice {
  border-left: 3px solid var(--fg);
  padding: 0.25rem 0 0.25rem 0.75rem;
  margin: 0.85rem 0 1.25rem;
  max-width: 72ch;
}

.note {
  font-size: 0.92em;
  margin: 0.4rem 0;
}

.controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.6rem 1.1rem;
  margin: 0.75rem 0;
  padding: 0.5rem 0.6rem;
  border: 1px solid var(--line);
  background: var(--row-alt);
}

.controls[hidden] {
  display: none;
}

.control-text {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.controls input[type="search"] {
  background: var(--bg);
  color: var(--fg);
  border: 1px solid var(--line);
  padding: 0.25rem 0.45rem;
  font: inherit;
  width: 15rem;
  max-width: 100%;
}

.control-check {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  white-space: nowrap;
}

.controls input[type="checkbox"] {
  margin: 0;
}

.filter-status {
  margin-left: auto;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 0.9em;
}

.table-wrap {
  overflow-x: auto;
  max-width: 100%;
  margin: 0.35rem 0 0.65rem;
}

table {
  border-collapse: separate;
  border-spacing: 0;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
  width: auto;
  font-size: 0.92em;
}

caption {
  caption-side: top;
  text-align: left;
  font-weight: 600;
  font-size: 0.92em;
  padding: 0 0 0.2rem;
}

th, td {
  border-right: 1px solid var(--line-light);
  border-bottom: 1px solid var(--line-light);
  padding: 0.22rem 0.45rem;
  text-align: left;
  vertical-align: top;
}

tr > :last-child {
  border-right-color: var(--line);
}

tbody tr:last-child > *,
tfoot tr:last-child > * {
  border-bottom-color: var(--line);
}

thead th {
  background: var(--th-bg);
  border-bottom: 1px solid var(--line);
  font-weight: 600;
  white-space: nowrap;
}

tbody th[scope="row"] {
  font-weight: 600;
  white-space: nowrap;
}

tbody tr:nth-child(even) td,
tbody tr:nth-child(even) th[scope="row"] {
  background: var(--row-alt);
}

.num {
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-variant-numeric: tabular-nums;
  text-align: right;
  white-space: nowrap;
}

.nowrap {
  white-space: nowrap;
}

.main-table {
  width: 100%;
}

.main-table td.source-cell {
  white-space: nowrap;
}

.main-table .sort-btn {
  all: unset;
  display: inline-block;
  width: 100%;
  cursor: pointer;
  font: inherit;
  font-weight: 600;
  text-align: inherit;
}

.main-table .sort-btn:focus-visible {
  outline: 2px solid var(--fg);
  outline-offset: 1px;
}

.main-table th.num .sort-btn {
  text-align: right;
}

@media (min-width: 58rem) {
  .main-table-wrap {
    overflow-x: visible;
  }

  .main-table {
    border-top: none;
  }

  .main-table thead th {
    position: sticky;
    top: 0;
    z-index: 2;
    border-top: 1px solid var(--line);
  }
}

@media (max-width: 57.99rem) {
  .main-table td.machine-cell {
    white-space: nowrap;
  }
}

#counts-table tbody th[scope="row"] {
  white-space: normal;
}

#counts-table thead th.num {
  white-space: normal;
}

.dump-detail {
  padding: 1rem 0 1.15rem;
  border-bottom: 1px solid var(--line);
}

.dump-detail:last-child {
  border-bottom: none;
}

.detail-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.3rem 1rem;
  margin-bottom: 0.45rem;
}

.detail-head h3 {
  margin: 0;
}

.detail-links {
  font-size: 0.88em;
  white-space: nowrap;
}

.meta {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 0.12rem 0.9rem;
  margin: 0 0 0.6rem;
  font-size: 0.92em;
}

.meta dt {
  font-weight: 600;
}

.meta dd {
  margin: 0;
  overflow-wrap: anywhere;
}

.meta-line {
  font-size: 0.92em;
  margin: 0.3rem 0 0.45rem;
}

.glossary {
  margin: 0.5rem 0;
  max-width: 74ch;
}

.glossary dt {
  font-weight: 600;
  margin-top: 0.55rem;
}

.glossary dd {
  margin: 0.1rem 0 0 1.25rem;
}

footer {
  margin-top: 2rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--line);
  font-size: 0.92em;
}

.files-list {
  margin: 0.4rem 0;
  padding-left: 1.25rem;
}

.files-list li {
  margin: 0.25rem 0;
}

.no-matches {
  font-style: italic;
  margin: 0.5rem 0;
}

@media (max-width: 34rem) {
  .meta {
    grid-template-columns: 1fr;
    gap: 0;
  }

  .meta dd {
    margin: 0 0 0.3rem 0.75rem;
  }

  .filter-status {
    margin-left: 0;
    width: 100%;
  }
}
"""

JS = """\
(function () {
  "use strict";

  var controls = document.getElementById("filter-controls");
  var textInput = document.getElementById("filter-text");
  var cbMethod = document.getElementById("filter-fan-method");
  var cbTest = document.getElementById("filter-fan-test");
  var cbFull = document.getElementById("filter-full-speed");
  var status = document.getElementById("filter-status");
  var noMatches = document.getElementById("no-matches");
  var table = document.getElementById("main-table");
  if (!controls || !table) {
    return;
  }

  var tbody = table.tBodies[0];
  var headers = Array.prototype.slice.call(table.tHead.rows[0].cells);
  var rows = Array.prototype.slice.call(tbody.rows);
  var total = rows.length;
  var sortCol = -1;
  var sortDir = 0; // 1 = asc, -1 = desc

  var rowData = rows.map(function (tr, idx) {
    var cells = Array.prototype.slice.call(tr.cells).map(function (c) {
      return c.textContent.replace(/\\s+/g, " ").trim();
    });
    return {
      tr: tr,
      idx: idx,
      cells: cells,
      search: cells.join(" ").toLowerCase(),
      hasMethod: tr.getAttribute("data-fan-method") === "yes",
      hasTest: tr.getAttribute("data-fan-test") === "yes",
      hasFull: tr.getAttribute("data-full-speed") === "yes"
    };
  });

  var headerLabels = headers.map(function (th) {
    return th.textContent.trim();
  });

  headers.forEach(function (th, colIdx) {
    th.setAttribute("aria-sort", "none");
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sort-btn";
    btn.textContent = headerLabels[colIdx];
    btn.addEventListener("click", function () {
      sortBy(colIdx);
    });
    th.textContent = "";
    th.appendChild(btn);
  });

  function updateHeaderIndicators() {
    headers.forEach(function (th, idx) {
      var btn = th.firstChild;
      if (idx === sortCol) {
        th.setAttribute("aria-sort", sortDir === 1 ? "ascending" : "descending");
        btn.textContent = headerLabels[idx] + (sortDir === 1 ? " \\u2191" : " \\u2193");
      } else {
        th.setAttribute("aria-sort", "none");
        btn.textContent = headerLabels[idx];
      }
    });
  }

  function sortBy(colIdx) {
    if (sortCol === colIdx) {
      sortDir = sortDir === 1 ? -1 : 1;
    } else {
      sortCol = colIdx;
      sortDir = 1;
    }
    var isNumeric = headers[colIdx].getAttribute("data-sort") === "num";
    var sorted = rowData.slice().sort(function (a, b) {
      var av = a.cells[colIdx];
      var bv = b.cells[colIdx];
      var aMissing = av === "\\u2013" || av === "";
      var bMissing = bv === "\\u2013" || bv === "";
      if (aMissing && bMissing) {
        return a.idx - b.idx;
      }
      if (aMissing) {
        return 1;
      }
      if (bMissing) {
        return -1;
      }
      var cmp = 0;
      if (isNumeric) {
        cmp = Number(av) - Number(bv);
      } else {
        cmp = av.toLowerCase().localeCompare(bv.toLowerCase());
      }
      if (cmp !== 0) {
        return cmp * sortDir;
      }
      return a.idx - b.idx;
    });
    var frag = document.createDocumentFragment();
    sorted.forEach(function (item) {
      frag.appendChild(item.tr);
    });
    tbody.appendChild(frag);
    updateHeaderIndicators();
  }

  function applyFilter() {
    var q = textInput.value.trim().toLowerCase();
    var reqMethod = cbMethod.checked;
    var reqTest = cbTest.checked;
    var reqFull = cbFull.checked;
    var shown = 0;

    rowData.forEach(function (item) {
      var match = true;
      if (reqMethod && !item.hasMethod) {
        match = false;
      }
      if (reqTest && !item.hasTest) {
        match = false;
      }
      if (reqFull && !item.hasFull) {
        match = false;
      }
      if (match && q && item.search.indexOf(q) === -1) {
        match = false;
      }
      item.tr.hidden = !match;
      if (match) {
        shown += 1;
      }
    });

    status.textContent = shown + " of " + total + " dumps";
    if (noMatches) {
      noMatches.hidden = shown !== 0;
    }
  }

  controls.hidden = false;
  textInput.addEventListener("input", applyFilter);
  cbMethod.addEventListener("change", applyFilter);
  cbTest.addEventListener("change", applyFilter);
  cbFull.addEventListener("change", applyFilter);
  applyFilter();
})();
"""


def esc(value):
    return html.escape(str(value), quote=True)


def safe_url(url):
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Unsupported source URL: {url!r}")
    return esc(url)


def bios_label(dump):
    if dump["bios_version"] is not None:
        return dump["bios_version"]
    if dump["bios_family"] is not None:
        return f'{dump["bios_family"]} (version not stated)'
    return MISSING


def make_anchors(dumps):
    version_counts = Counter(d["bios_version"] for d in dumps if d["bios_version"])
    anchors = []
    used = set()
    for d in dumps:
        bv = d["bios_version"]
        fam = d["bios_family"]
        mtype = d["machine_type"]
        if bv and version_counts[bv] == 1:
            base = bv
        elif bv:
            base = f"{bv}-{mtype}" if mtype else bv
        elif fam and mtype:
            base = f"{fam}-{mtype}"
        elif fam:
            base = fam
        elif mtype:
            base = mtype
        else:
            base = "dump"
        base = re.sub(r"[^A-Za-z0-9_-]+", "-", base).strip("-") or "dump"
        anchor = base
        suffix = 2
        while anchor in used:
            anchor = f"{base}-{suffix}"
            suffix += 1
        used.add(anchor)
        anchors.append(anchor)
    return anchors


def fan_numbers_text(tables):
    if not tables:
        return MISSING
    sets = []
    for t in tables:
        fans = ", ".join(str(f) for f in sorted(s["fan"] for s in t["speeds"]))
        if fans and fans not in sets:
            sets.append(fans)
    return " | ".join(sets) if sets else MISSING


def source_cell_html(dump):
    url = dump["source_url"]
    if url is None:
        return esc(dump["source"])
    label = "public dump (folder)" if url == LINUXHW_FOLDER_URL else esc(dump["source"])
    return f'<a href="{safe_url(url)}" rel="noopener">{label}</a>'


def source_detail_html(dump):
    url = dump["source_url"]
    if url is None:
        return esc(dump["source"])
    suffix = " (folder only)" if url == LINUXHW_FOLDER_URL else ""
    escaped = safe_url(url)
    return f'{esc(dump["source"])}: <a href="{escaped}" rel="noopener">{escaped}</a>{suffix}'


# Speeds that the firmware of one laptop reported while one level was in use: level -> (fan 1, fan 2), in RPM.
MEASURED_BIOS = "R3CN44WW"
MEASURED_TABLE = 1
MEASURED = {2: (1100, 1400), 3: (1600, 1700), 6: (2400, 2700), 7: (3000, 3300)}


def render_measured(dumps, anchors):
    index = [i for i, d in enumerate(dumps) if d["bios_version"] == MEASURED_BIOS]
    if len(index) != 1:
        raise ValueError(f"{MEASURED_BIOS}: {len(index)} dumps")
    dump = dumps[index[0]]
    listed = {s["fan"]: s["rpm"] for s in dump["tables"][MEASURED_TABLE - 1]["speeds"]}
    rows = []
    for level, speeds in MEASURED.items():
        # The text of the section says that they are the listed speeds.
        if speeds != (listed[1][level - 1], listed[2][level - 1]):
            raise ValueError(f"level {level}: measured {speeds}, not the listed speeds")
        cells = "".join(f'<td class="num">{esc(rpm)}</td>' for rpm in speeds)
        rows.append(f'<tr data-level="{level}"><th scope="row">{level}</th>{cells}</tr>')
    name = f'{dump["machine_name"]} {dump["machine_type"]}'
    return (
        f'<p>{esc(name)}, BIOS <a href="#{esc(anchors[index[0]])}">{MEASURED_BIOS}</a>, on 24 and 27 December 2026. '
        "The speeds are the values that the firmware reports, in steps of 100 RPM. "
        "This is one laptop, so it does not show what other models do.</p>\n"
        '<div class="table-wrap">\n'
        '<table id="measured-table">\n'
        '<thead>\n<tr><th scope="col">Level in use</th><th scope="col" class="num">Fan 1 (RPM)</th>'
        '<th scope="col" class="num">Fan 2 (RPM)</th></tr>\n</thead>\n'
        "<tbody>\n" + "\n".join(rows) + "\n</tbody>\n</table>\n</div>\n"
        '<ul class="files-list">\n'
        f"<li>The firmware uses Table {MEASURED_TABLE} of {len(dump['tables'])} on this laptop.</li>\n"
        "<li>At each of these levels, both fans ran at the speeds that this table lists for them. "
        "Fan 2 follows its own row: 100 RPM above fan 1 at level 3, and 300 RPM above it at the other three.</li>\n"
        "<li>With a target of 5400 RPM, the highest Fan Test limit, both fans reached 4600 RPM. The reason is not known.</li>\n"
        "<li>The other levels were not measured.</li>\n"
        "</ul>"
    )


def render_counts(totals):
    rows = []
    known = {k for k, _ in TOTAL_LABELS}
    extra = [k for k in totals if k not in known]
    if extra:
        raise ValueError(f"Unexpected keys in totals: {extra}")
    for key, label in TOTAL_LABELS:
        if key not in totals:
            raise ValueError(f"Missing key in totals: {key}")
        entry = totals[key]
        rows.append(
            f'<tr data-total-key="{esc(key)}">'
            f'<th scope="row">{esc(label)}</th>'
            f'<td class="num">{esc(entry["dumps"])}</td>'
            f'<td class="num">{esc(entry["bios_families"])}</td>'
            f"</tr>"
        )
    return (
        '<div class="table-wrap">\n'
        '<table id="counts-table">\n'
        "<thead>\n"
        "<tr>"
        '<th scope="col">Combination</th>'
        '<th scope="col" class="num">Dumps</th>'
        '<th scope="col" class="num">BIOS families</th>'
        "</tr>\n"
        "</thead>\n"
        "<tbody>\n"
        + "\n".join(rows)
        + "\n</tbody>\n"
        "</table>\n"
        "</div>"
    )


def render_main_table(dumps, anchors):
    rows = []
    for d, anchor in zip(dumps, anchors):
        mname = esc(d["machine_name"]) if d["machine_name"] is not None else MISSING
        mtype = esc(d["machine_type"]) if d["machine_type"] is not None else MISSING
        fans = esc(fan_numbers_text(d["tables"]))
        num_tables = len(d["tables"])
        rows.append(
            f'<tr data-anchor="{esc(anchor)}" '
            f'data-fan-method="{esc(d["fan_method"])}" '
            f'data-fan-test="{esc(d["fan_test"])}" '
            f'data-full-speed="{esc(d["full_speed"])}">'
            f'<td class="mono nowrap"><a href="#{esc(anchor)}">{esc(bios_label(d))}</a></td>'
            f'<td class="machine-cell">{mname}</td>'
            f'<td class="mono nowrap">{mtype}</td>'
            f'<td class="nowrap">{esc(d["fan_method"])}</td>'
            f'<td class="nowrap">{esc(d["fan_test"])}</td>'
            f'<td class="nowrap">{esc(d["full_speed"])}</td>'
            f'<td class="mono nowrap">{fans}</td>'
            f'<td class="num">{num_tables}</td>'
            f'<td class="source-cell">{source_cell_html(d)}</td>'
            f"</tr>"
        )
    return (
        '<div class="table-wrap main-table-wrap">\n'
        '<table id="main-table" class="main-table">\n'
        "<thead>\n"
        "<tr>"
        '<th scope="col">BIOS version</th>'
        '<th scope="col">Machine</th>'
        '<th scope="col">Type</th>'
        '<th scope="col">Fan Method</th>'
        '<th scope="col">Fan Test</th>'
        '<th scope="col">Full Speed</th>'
        '<th scope="col">Fan numbers</th>'
        '<th scope="col" class="num" data-sort="num">Tables</th>'
        '<th scope="col">Source</th>'
        "</tr>\n"
        "</thead>\n"
        "<tbody>\n"
        + "\n".join(rows)
        + "\n</tbody>\n"
        "</table>\n"
        "</div>"
    )


def render_table_detail(table_obj, total_tables):
    tnum = table_obj["table"]
    parts = [f"<h4>Table {tnum} of {total_tables}</h4>"]

    # Speeds table
    speeds = table_obj["speeds"]
    if speeds:
        n_levels = max(len(s["rpm"]) for s in speeds)
        head_cols = "".join(
            f'<th scope="col" class="num">{i}</th>' for i in range(1, n_levels + 1)
        )
        body_rows = []
        for s in speeds:
            cells = "".join(f'<td class="num">{esc(v)}</td>' for v in s["rpm"])
            body_rows.append(f'<tr><th scope="row">fan {esc(s["fan"])}</th>{cells}</tr>')
        parts.append(
            '<div class="table-wrap">\n'
            '<table class="data-table speeds-table">\n'
            "<caption>Speeds by level (RPM)</caption>\n"
            f'<thead><tr><th scope="col">Fan</th>{head_cols}</tr></thead>\n'
            "<tbody>\n" + "\n".join(body_rows) + "\n</tbody>\n"
            "</table>\n"
            "</div>"
        )
    else:
        parts.append('<p class="meta-line">Speeds: none</p>')

    # Temperatures table
    temps = table_obj["temperatures"]
    if temps:
        n_points = max(len(r["values"]) for r in temps)
        head_cols = "".join(
            f'<th scope="col" class="num">{i}</th>' for i in range(1, n_points + 1)
        )
        body_rows = []
        for r in temps:
            cells = "".join(f'<td class="num">{esc(v)}</td>' for v in r["values"])
            body_rows.append(
                f'<tr><th scope="row">fan {esc(r["fan"])}, sensor {esc(r["sensor"])}</th>'
                f"{cells}</tr>"
            )
        parts.append(
            '<div class="table-wrap">\n'
            '<table class="data-table temps-table">\n'
            "<caption>Temperatures by point (as stored)</caption>\n"
            f'<thead><tr><th scope="col">Fan, sensor</th>{head_cols}</tr></thead>\n'
            "<tbody>\n" + "\n".join(body_rows) + "\n</tbody>\n"
            "</table>\n"
            "</div>"
        )
    else:
        parts.append('<p class="meta-line">Temperatures: none</p>')

    # Fan Test limits
    limits = table_obj["fan_test_limits"]
    if limits:
        lim_rows = "\n".join(
            f'<tr><th scope="row">fan {esc(r["fan"])}</th>'
            f'<td class="num">{esc(r["min_rpm"])}</td>'
            f'<td class="num">{esc(r["max_rpm"])}</td></tr>'
            for r in limits
        )
        parts.append(
            '<div class="table-wrap">\n'
            '<table class="data-table limits-table">\n'
            "<caption>Fan Test limits (RPM)</caption>\n"
            '<thead><tr><th scope="col">Fan</th>'
            '<th scope="col" class="num">Min</th>'
            '<th scope="col" class="num">Max</th></tr></thead>\n'
            f"<tbody>\n{lim_rows}\n</tbody>\n"
            "</table>\n"
            "</div>"
        )
    else:
        parts.append('<p class="meta-line">Fan Test limits: none</p>')

    # Capability Data 00 fans
    cd00 = table_obj["capability_data_00_fans"]
    if cd00:
        cd00_text = ", ".join(str(f) for f in cd00)
        parts.append(
            f'<p class="meta-line cd00-line">Capability Data 00 fans: '
            f'<span class="mono">{esc(cd00_text)}</span></p>'
        )
    else:
        parts.append('<p class="meta-line cd00-line">Capability Data 00 fans: none</p>')

    return "\n".join(parts)


def render_details(dumps, anchors):
    sections = []
    for d, anchor in zip(dumps, anchors):
        mname = d["machine_name"] if d["machine_name"] is not None else MISSING
        mtype = d["machine_type"] if d["machine_type"] is not None else MISSING
        bv = d["bios_version"] if d["bios_version"] is not None else MISSING
        fam = d["bios_family"] if d["bios_family"] is not None else MISSING

        if d["bios_version"] is not None:
            heading_parts = [d["bios_version"]]
        elif d["bios_family"] is not None:
            heading_parts = [f'{d["bios_family"]} (version not stated)']
        else:
            heading_parts = []
        machine_heading = f'{mname} ({mtype})' if d["machine_type"] is not None else mname
        heading = " \u2014 ".join(heading_parts + [machine_heading])

        meta_html = (
            '<dl class="meta">\n'
            f'<dt>BIOS version</dt><dd class="mono">{esc(bv)}</dd>\n'
            f'<dt>BIOS family</dt><dd class="mono">{esc(fam)}</dd>\n'
            f"<dt>Machine</dt><dd>{esc(mname)}</dd>\n"
            f'<dt>Type</dt><dd class="mono">{esc(mtype)}</dd>\n'
            f'<dt>Fan Method</dt><dd>{esc(d["fan_method"])} ({esc(d["fan_method_reason"])})</dd>\n'
            f'<dt>Fan Test</dt><dd>{esc(d["fan_test"])}</dd>\n'
            f'<dt>Full Speed</dt><dd>{esc(d["full_speed"])}</dd>\n'
            f"<dt>Source</dt><dd>{source_detail_html(d)}</dd>\n"
            "</dl>"
        )

        tables = d["tables"]
        if tables:
            tables_html = "\n".join(
                f'<div class="fw-table" data-table="{esc(t["table"])}">\n'
                + render_table_detail(t, len(tables))
                + "\n</div>"
                for t in tables
            )
        else:
            tables_html = '<p class="meta-line">No valid custom mode table in this dump.</p>'

        sections.append(
            f'<section class="dump-detail" id="{esc(anchor)}">\n'
            '<div class="detail-head">\n'
            f"<h3>{esc(heading)}</h3>\n"
            f'<span class="detail-links"><a href="#{esc(anchor)}">link</a> '
            '| <a href="#dumps">back to table</a></span>\n'
            "</div>\n"
            f"{meta_html}\n"
            f"{tables_html}\n"
            "</section>"
        )
    return "\n".join(sections)


def build_html(data):
    as_of = esc(data["as_of"])
    thermal_mode = esc(data["thermal_mode"])
    dumps = data["dumps"]
    anchors = make_anchors(dumps)
    total_dumps = len(dumps)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lenovo laptop fan tables</title>
<style>
{CSS}</style>
</head>
<body>
<main>
<header>
<h1>Lenovo laptop fan tables</h1>
<p>Fan tables for the {thermal_mode} thermal mode (0xFF) from ACPI dumps of Lenovo laptops and handhelds, as of {as_of}. Every value in the tables was read from disassembled firmware text by a script, not measured. <a href="#measured">What was measured on one laptop</a> has its own section. This data is not from Lenovo and covers only the dumps that could be found.</p>
<p class="notice">These tables are for reference. Do not write values to the firmware based on this page: wrong values can stop the fans.</p>
</header>

<section id="counts">
<h2>Counts</h2>
<p>These counts are dumps, not models. A dump whose BIOS version is not known counts as a BIOS family of its own.</p>
{render_counts(data["totals"])}
</section>

<section id="measured">
<h2>Measured on one laptop</h2>
{render_measured(dumps, anchors)}
</section>

<section id="dumps">
<h2>Dumps</h2>
<p class="note">Click a BIOS version to jump to its tables below.</p>
<div id="filter-controls" class="controls" hidden>
<span class="control-text"><label for="filter-text">Filter</label><input id="filter-text" type="search" autocomplete="off"></span>
<span class="control-check"><input id="filter-fan-method" type="checkbox"><label for="filter-fan-method">has Fan Method</label></span>
<span class="control-check"><input id="filter-fan-test" type="checkbox"><label for="filter-fan-test">has Fan Test</label></span>
<span class="control-check"><input id="filter-full-speed" type="checkbox"><label for="filter-full-speed">has Full Speed</label></span>
<span id="filter-status" class="filter-status">{total_dumps} of {total_dumps} dumps</span>
</div>
<noscript><p class="note">Filter and sorting require JavaScript. All {total_dumps} dumps and their tables are shown below.</p></noscript>
{render_main_table(dumps, anchors)}
<p id="no-matches" class="no-matches" hidden>No dumps match the current filter.</p>
</section>

<section id="details">
<h2>Details</h2>
{render_details(dumps, anchors)}
</section>

<section id="how-to-read">
<h2>How to read this</h2>
<dl class="glossary">
<dt>Thermal mode</dt>
<dd>The tables are those of the {thermal_mode} mode (0xFF). Other thermal modes are not listed. What the embedded controller does with a table is not visible in ACPI.</dd>
<dt>BIOS version and BIOS family</dt>
<dd>The BIOS version is as stated by the dump or its source. The BIOS family is its first four letters. Dumps of one family can be from different versions or machines.</dd>
<dt>Fan Method</dt>
<dd>"yes" if both are true: (1) the WMI method <code>Fan_Get_Table</code> (method 5 of <code>LENOVO_FAN_METHOD</code>) returns a table of levels, one for each point; (2) the WMI data block <code>LENOVO_FAN_TABLE_DATA</code> has valid rows for the custom mode giving the speed of each level.</dd>
<dt>Fan Test</dt>
<dd>"yes" if <code>LENOVO_FAN_TEST_DATA</code> gives a usable lowest and highest speed (at most 25500 RPM, still a range after rounding inwards to 100 RPM) and <code>LENOVO_CAPABILITY_DATA_00</code> marks the speed of at least one of those fans as valid and settable.</dd>
<dt>Full Speed</dt>
<dd>"yes" if entry <code>0x04020000</code> of <code>LENOVO_CAPABILITY_DATA_00</code>, the full speed switch, is marked valid, readable and writable.</dd>
<dt>Fan numbers</dt>
<dd>The fans present in <code>speeds</code>. When tables in the same dump list different sets of fans, each distinct set is separated by <code>|</code>.</dd>
<dt>Tables (Table N of M)</dt>
<dd>The custom mode tables in the firmware. Often there are several, and the firmware picks one at run time; which one a given machine uses is not visible in the dump. The number N is a running number in the order the script found them and has no meaning in the firmware. Two tables can look the same if they differ only in fields that are not listed.</dd>
<dt>Speeds</dt>
<dd>For each fan, the speed of each level in RPM (<code>FanTable_Data</code>). The first value is level 1. The speeds of a fan do not always rise.</dd>
<dt>Temperatures</dt>
<dd>For each fan and sensor, the temperature of each point (<code>SensorTable_Data</code>), as the firmware stores it. The values look like degrees Celsius. 127 is the highest value seen, often for all the last points. What each sensor measures is not known.</dd>
<dt>How a level, a speed and a point belong together</dt>
<dd>A curve has one level for each point. Point N is reached at the Nth temperature. Its level L stands for the Lth speed of the fan. The levels themselves can be changed at run time and are not in this file.</dd>
<dt>Fan Test limits</dt>
<dd>The lowest and highest speed of each fan in <code>LENOVO_FAN_TEST_DATA</code>, not rounded.</dd>
<dt>Capability Data 00 fans</dt>
<dd>The fans whose speed entry in <code>LENOVO_CAPABILITY_DATA_00</code> is marked valid. This can differ from the fans in <code>speeds</code>.</dd>
<dt>Missing values and empty lists</dt>
<dd>{MISSING} (en dash) means not known (or, in the table, no custom mode tables). <code>none</code> means the firmware has none.</dd>
<dt>How it was read</dt>
<dd>The script finds the WMI blocks by their GUIDs and follows the assignments in the methods that return them. Where the result depends on a variable of the firmware, it follows every case, and each different result is one table.</dd>
<dt>Source links</dt>
<dd>For four dumps from <code>linuxhw/ACPI</code>, the source link points only to the Lenovo folder.</dd>
</dl>
</section>

<section id="add-machine">
<h2>Add a machine</h2>
<p>Open an issue at <a href="https://github.com/Punnay299/lenovo-fans/issues" rel="noopener">github.com/Punnay299/lenovo-fans/issues</a> with the machine name, the BIOS version and the DSDT and SSDT tables.</p>
<p class="notice"><strong>Do not upload a full acpidump, because its MSDM table can hold your Windows key.</strong></p>
</section>

<section id="files">
<h2>Files</h2>
<ul class="files-list">
<li><a href="data.json">data.json</a></li>
<li><a href="fan-tables.txt">fan-tables.txt</a></li>
<li><a href="https://github.com/Punnay299/lenovo-fans/blob/main/FIELDS.md" rel="noopener">FIELDS.md</a></li>
<li><a href="https://github.com/Punnay299/lenovo-fans/blob/main/LICENSE" rel="noopener">LICENSE</a> (CC BY-NC 4.0: this page, <code>data.json</code>, <code>fan-tables.txt</code>, <code>FIELDS.md</code>)</li>
<li><a href="https://github.com/Punnay299/lenovo-fans/blob/main/LICENSE-MIT" rel="noopener">LICENSE-MIT</a> (MIT: <code>build.py</code>, <code>check.py</code>)</li>
</ul>
</section>

<section id="sources">
<h2>Sources</h2>
<p>14 dumps come from <a href="https://github.com/linuxhw/ACPI" rel="noopener">linuxhw/ACPI</a> (<a href="https://creativecommons.org/licenses/by/4.0/" rel="noopener">CC BY 4.0</a>). The other dumps are linked per machine above.</p>
</section>

<footer>
<p>© 2026 Punnay Sharma. Free to use and share with credit to Punnay Sharma and a link to <a href="https://punnay299.github.io/lenovo-fans/" rel="noopener">this page</a>. Commercial use needs a paid licence: <a href="https://github.com/Punnay299/lenovo-fans/issues" rel="noopener">open an issue</a>.</p>
</footer>
</main>
<script>
{JS}</script>
</body>
</html>
"""


def main():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    content = build_html(data)
    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


if __name__ == "__main__":
    main()
