#!/usr/bin/env python3
"""Read index.html back and verify every value matches data.json.

Shares no code with build.py. Uses only the Python standard library.
"""

from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "data.json"
HTML_PATH = HERE / "index.html"

MISSING = "\u2013"
LINUXHW_FOLDER_URL = "https://github.com/linuxhw/ACPI/tree/master/Notebook/Lenovo"

TOTAL_LABEL_TO_KEY = {
    "All dumps": "all",
    "Fan Method": "fan_method",
    "Fan Test": "fan_test",
    "Full Speed": "full_speed",
    "Fan Method and Fan Test": "fan_method_and_fan_test",
    "Fan Method and Full Speed": "fan_method_and_full_speed",
    "Fan Test and Full Speed": "fan_test_and_full_speed",
    "All three": "all_three",
    "Fan Method and Full Speed, without Fan Test": "fan_method_and_full_speed_without_fan_test",
    "None of the three": "none_of_the_three",
}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.counts = {}
        self.main_rows = []
        self.sections = {}  # id -> dict
        self.all_ids = []
        self.external_refs = []
        self.forbidden_tags = []
        self.tables_seen = 0
        self.tables_with_scope = 0
        self.labels_for = set()
        self.inputs = []
        self.style_text = []

        self._in_style = False
        self._in_table_kind = None  # counts, main, speeds, temps, limits
        self._current_table_has_scope = False
        self._in_section_id = None
        self._in_thead = False
        self._in_tbody = False
        self._in_tr = False
        self._current_cells = []
        self._current_cell_text = []
        self._current_cell_hrefs = []
        self._current_tr_attrs = {}
        self._in_fw_table = None  # dict
        self._in_h4 = False
        self._h4_text = []
        self._in_dl_meta = False
        self._in_dt = False
        self._in_dd = False
        self._cur_dt = []
        self._cur_dd = []
        self._cur_dd_hrefs = []
        self._in_cd00 = False
        self._cd00_text = []
        self._in_p = False
        self._p_class = ""
        self._p_text = []
        self._in_label = False
        self._section_depth = 0
        self._div_depth_in_fw = 0
        self._cur_table_obj = None

    def _attrs_dict(self, attrs):
        return {k: (v if v is not None else "") for k, v in attrs}

    def handle_starttag(self, tag, attrs):
        a = self._attrs_dict(attrs)
        if "id" in a:
            self.all_ids.append(a["id"])

        if tag in ("svg", "img", "iframe", "object", "embed", "canvas"):
            self.forbidden_tags.append(tag)

        if tag == "link" and "href" in a:
            self.external_refs.append(("link", a["href"]))
        if tag == "script" and "src" in a:
            self.external_refs.append(("script", a["src"]))

        if tag == "style":
            self._in_style = True

        if tag == "label" and "for" in a:
            self.labels_for.add(a["for"])
        if tag == "input":
            self.inputs.append((a.get("id", ""), a.get("type", "")))

        if tag == "section":
            cls = a.get("class", "").split()
            if "dump-detail" in cls:
                sid = a.get("id", "")
                self._in_section_id = sid
                self._section_depth = 1
                self.sections[sid] = {
                    "meta": {},
                    "meta_hrefs": {},
                    "tables": [],
                    "no_tables_msg": False,
                }
            elif self._in_section_id is not None:
                self._section_depth += 1

        if tag == "div" and self._in_section_id is not None:
            cls = a.get("class", "").split()
            if "fw-table" in cls:
                self._in_fw_table = {
                    "header": "",
                    "table_num": int(a["data-table"]),
                    "speeds": [],
                    "temps": [],
                    "limits": [],
                    "limits_none": False,
                    "cd00": None,
                }
                self._div_depth_in_fw = 1
            elif self._in_fw_table is not None:
                self._div_depth_in_fw += 1

        if tag == "h4" and self._in_fw_table is not None:
            self._in_h4 = True
            self._h4_text = []

        if tag == "dl" and self._in_section_id is not None and "meta" in a.get("class", "").split():
            self._in_dl_meta = True
        if tag == "dt" and self._in_dl_meta:
            self._in_dt = True
            self._cur_dt = []
        if tag == "dd" and self._in_dl_meta:
            self._in_dd = True
            self._cur_dd = []
            self._cur_dd_hrefs = []

        if tag == "p" and self._in_section_id is not None:
            self._in_p = True
            self._p_class = a.get("class", "")
            self._p_text = []
            if "cd00-line" in self._p_class.split():
                self._in_cd00 = True
                self._cd00_text = []

        if tag == "table":
            self.tables_seen += 1
            self._current_table_has_scope = False
            tid = a.get("id", "")
            cls = a.get("class", "").split()
            if tid == "counts-table":
                self._in_table_kind = "counts"
            elif tid == "main-table":
                self._in_table_kind = "main"
            elif "speeds-table" in cls:
                self._in_table_kind = "speeds"
            elif "temps-table" in cls:
                self._in_table_kind = "temps"
            elif "limits-table" in cls:
                self._in_table_kind = "limits"
            else:
                self._in_table_kind = "other"

        if tag == "thead" and self._in_table_kind is not None:
            self._in_thead = True
        if tag == "tbody" and self._in_table_kind is not None:
            self._in_tbody = True
        if tag == "tr" and self._in_table_kind is not None:
            self._in_tr = True
            self._current_cells = []
            self._current_tr_attrs = a
        if tag in ("th", "td") and self._in_tr:
            if tag == "th" and a.get("scope") in ("col", "row"):
                self._current_table_has_scope = True
            self._current_cell_text = []
            self._current_cell_hrefs = []

        if tag == "a" and "href" in a:
            if self._in_tr and self._current_cells is not None:
                self._current_cell_hrefs.append(a["href"])
            if self._in_dd:
                self._cur_dd_hrefs.append(a["href"])

    def handle_endtag(self, tag):
        if tag == "style":
            self._in_style = False

        if tag in ("th", "td") and self._in_tr:
            text = re.sub(r"\s+", " ", "".join(self._current_cell_text)).strip()
            self._current_cells.append((text, list(self._current_cell_hrefs)))
            self._current_cell_text = []
            self._current_cell_hrefs = []

        if tag == "tr" and self._in_tr:
            if self._in_tbody and self._current_cells:
                self._record_row(self._current_tr_attrs, self._current_cells)
            self._in_tr = False

        if tag == "thead":
            self._in_thead = False
        if tag == "tbody":
            self._in_tbody = False
        if tag == "table" and self._in_table_kind is not None:
            if self._current_table_has_scope:
                self.tables_with_scope += 1
            self._in_table_kind = None

        if tag == "h4" and self._in_h4:
            self._in_fw_table["header"] = re.sub(r"\s+", " ", "".join(self._h4_text)).strip()
            self._in_h4 = False

        if tag == "dt" and self._in_dt:
            self._in_dt = False
        if tag == "dd" and self._in_dd:
            k = re.sub(r"\s+", " ", "".join(self._cur_dt)).strip()
            v = re.sub(r"\s+", " ", "".join(self._cur_dd)).strip()
            sec = self.sections[self._in_section_id]
            sec["meta"][k] = v
            sec["meta_hrefs"][k] = list(self._cur_dd_hrefs)
            self._in_dd = False
        if tag == "dl" and self._in_dl_meta:
            self._in_dl_meta = False

        if tag == "p" and self._in_p:
            txt = re.sub(r"\s+", " ", "".join(self._p_text)).strip()
            if self._in_fw_table is not None:
                if txt == "Fan Test limits: none":
                    self._in_fw_table["limits_none"] = True
                if self._in_cd00:
                    self._in_fw_table["cd00"] = re.sub(r"\s+", " ", "".join(self._cd00_text)).strip()
                    self._in_cd00 = False
            elif txt == "No valid custom mode table in this dump.":
                self.sections[self._in_section_id]["no_tables_msg"] = True
            self._in_p = False

        if tag == "div" and self._in_fw_table is not None:
            self._div_depth_in_fw -= 1
            if self._div_depth_in_fw == 0:
                self.sections[self._in_section_id]["tables"].append(self._in_fw_table)
                self._in_fw_table = None

        if tag == "section" and self._in_section_id is not None:
            self._section_depth -= 1
            if self._section_depth == 0:
                self._in_section_id = None

    def handle_data(self, data):
        if self._in_style:
            self.style_text.append(data)
        if self._in_tr:
            self._current_cell_text.append(data)
        if self._in_h4:
            self._h4_text.append(data)
        if self._in_dt:
            self._cur_dt.append(data)
        if self._in_dd:
            self._cur_dd.append(data)
        if self._in_p:
            self._p_text.append(data)
        if self._in_cd00:
            self._cd00_text.append(data)

    def _record_row(self, tr_attrs, cells):
        kind = self._in_table_kind
        if kind == "counts":
            label = cells[0][0]
            dumps_n = int(cells[1][0])
            fams_n = int(cells[2][0])
            key = tr_attrs.get("data-total-key", TOTAL_LABEL_TO_KEY.get(label))
            self.counts[key] = (label, dumps_n, fams_n)
        elif kind == "main":
            self.main_rows.append(
                {
                    "anchor": tr_attrs.get("data-anchor", ""),
                    "bios": cells[0][0],
                    "bios_hrefs": cells[0][1],
                    "machine": cells[1][0],
                    "type": cells[2][0],
                    "fan_method": cells[3][0],
                    "fan_test": cells[4][0],
                    "full_speed": cells[5][0],
                    "fans": cells[6][0],
                    "tables": int(cells[7][0]),
                    "source": cells[8][0],
                    "source_hrefs": cells[8][1],
                }
            )
        elif kind == "speeds":
            m = re.fullmatch(r"fan (\d+)", cells[0][0])
            assert m, f"Unexpected speed row header: {cells[0][0]!r}"
            vals = [int(c[0]) for c in cells[1:]]
            self._in_fw_table["speeds"].append({"fan": int(m.group(1)), "rpm": vals})
        elif kind == "temps":
            m = re.fullmatch(r"fan (\d+), sensor (\d+)", cells[0][0])
            assert m, f"Unexpected temp row header: {cells[0][0]!r}"
            vals = [int(c[0]) for c in cells[1:]]
            self._in_fw_table["temps"].append(
                {"fan": int(m.group(1)), "sensor": int(m.group(2)), "values": vals}
            )
        elif kind == "limits":
            m = re.fullmatch(r"fan (\d+)", cells[0][0])
            assert m, f"Unexpected limits row header: {cells[0][0]!r}"
            self._in_fw_table["limits"].append(
                {"fan": int(m.group(1)), "min_rpm": int(cells[1][0]), "max_rpm": int(cells[2][0])}
            )


def expected_bios_label(d):
    if d["bios_version"] is not None:
        return d["bios_version"]
    if d["bios_family"] is not None:
        return f'{d["bios_family"]} (version not stated)'
    return MISSING


def expected_fans_text(tables):
    if not tables:
        return MISSING
    sets = []
    for t in tables:
        s = ", ".join(str(f) for f in sorted(r["fan"] for r in t["speeds"]))
        if s and s not in sets:
            sets.append(s)
    return " | ".join(sets) if sets else MISSING


def main():
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    raw_html = HTML_PATH.read_text(encoding="utf-8")

    parser = PageParser()
    parser.feed(raw_html)
    parser.close()

    errors = []
    checks = 0
    numbers_checked = 0

    def same(what, got, want):
        nonlocal checks
        checks += 1
        if got != want:
            errors.append(f"{what}:\n    html: {got!r}\n    json: {want!r}")

    # Basic hygiene checks
    same("forbidden tags", parser.forbidden_tags, [])
    same("external link/script refs", parser.external_refs, [])
    css_blob = "".join(parser.style_text)
    same("no @import in CSS", "@import" in css_blob, False)
    same("no url() in CSS", "url(" in css_blob.lower(), False)
    same("no gradient in CSS", "gradient(" in css_blob.lower(), False)
    same("no box-shadow in CSS", "box-shadow" in css_blob.lower(), False)
    same("no border-radius in CSS", "border-radius" in css_blob.lower(), False)
    same("all tables have th scope", parser.tables_with_scope, parser.tables_seen)
    same("tables exist", parser.tables_seen > 0, True)

    # All IDs unique
    id_dups = sorted({i for i in parser.all_ids if parser.all_ids.count(i) > 1})
    same("duplicate element IDs", id_dups, [])

    # Every input has a label
    unlabeled = [iid for iid, _ in parser.inputs if not iid or iid not in parser.labels_for]
    same("unlabeled inputs", unlabeled, [])

    # Counts table
    same("counts row count", len(parser.counts), len(data["totals"]))
    for key, want in data["totals"].items():
        if key not in parser.counts:
            same(f"counts missing key {key}", None, want)
            continue
        label, got_dumps, got_fams = parser.counts[key]
        same(f"counts label {key}", TOTAL_LABEL_TO_KEY.get(label), key)
        same(f"counts {key} dumps", got_dumps, want["dumps"])
        same(f"counts {key} bios_families", got_fams, want["bios_families"])
        numbers_checked += 2

    # Main table row count and details section count
    dumps = data["dumps"]
    same("main table row count", len(parser.main_rows), len(dumps))
    same("detail sections count", len(parser.sections), len(dumps))

    # Detail section order matches main table anchor order
    main_anchors = [r["anchor"] for r in parser.main_rows]
    section_ids = list(parser.sections.keys())
    same("unique main table anchors", len(set(main_anchors)), len(main_anchors))
    same("main anchors match detail section IDs", main_anchors, section_ids)

    total_tables = 0
    for idx, (d, row) in enumerate(zip(dumps, parser.main_rows)):
        anchor = row["anchor"]
        tag = f"[{idx}] {anchor}"
        same(f"{tag}: BIOS link href", row["bios_hrefs"], [f"#{anchor}"])
        same(f"{tag}: BIOS label", row["bios"], expected_bios_label(d))
        same(f"{tag}: machine", row["machine"], d["machine_name"] if d["machine_name"] is not None else MISSING)
        same(f"{tag}: type", row["type"], d["machine_type"] if d["machine_type"] is not None else MISSING)
        same(f"{tag}: fan_method", row["fan_method"], d["fan_method"])
        same(f"{tag}: fan_test", row["fan_test"], d["fan_test"])
        same(f"{tag}: full_speed", row["full_speed"], d["full_speed"])
        same(f"{tag}: fan numbers", row["fans"], expected_fans_text(d["tables"]))
        same(f"{tag}: table count", row["tables"], len(d["tables"]))
        numbers_checked += 1

        if d["source_url"] is None:
            same(f"{tag}: source text", row["source"], d["source"])
            same(f"{tag}: source hrefs", row["source_hrefs"], [])
        else:
            want_src = "public dump (folder)" if d["source_url"] == LINUXHW_FOLDER_URL else d["source"]
            same(f"{tag}: source text", row["source"], want_src)
            same(f"{tag}: source hrefs", row["source_hrefs"], [d["source_url"]])

        # Verify detail section metadata
        sec = parser.sections.get(anchor)
        if sec is None:
            same(f"{tag}: detail section present", False, True)
            continue
        meta = sec["meta"]
        same(f"{tag}: detail BIOS version", meta.get("BIOS version"), d["bios_version"] if d["bios_version"] is not None else MISSING)
        same(f"{tag}: detail BIOS family", meta.get("BIOS family"), d["bios_family"] if d["bios_family"] is not None else MISSING)
        same(f"{tag}: detail Machine", meta.get("Machine"), d["machine_name"] if d["machine_name"] is not None else MISSING)
        same(f"{tag}: detail Type", meta.get("Type"), d["machine_type"] if d["machine_type"] is not None else MISSING)
        same(f"{tag}: detail Fan Method", meta.get("Fan Method"), f'{d["fan_method"]} ({d["fan_method_reason"]})')
        same(f"{tag}: detail Fan Test", meta.get("Fan Test"), d["fan_test"])
        same(f"{tag}: detail Full Speed", meta.get("Full Speed"), d["full_speed"])
        if d["source_url"] is None:
            same(f"{tag}: detail Source", meta.get("Source"), d["source"])
            same(f"{tag}: detail Source href", sec["meta_hrefs"].get("Source"), [])
        else:
            suffix = " (folder only)" if d["source_url"] == LINUXHW_FOLDER_URL else ""
            same(f"{tag}: detail Source", meta.get("Source"), f'{d["source"]}: {d["source_url"]}{suffix}')
            same(f"{tag}: detail Source href", sec["meta_hrefs"].get("Source"), [d["source_url"]])

        # Verify firmware tables
        want_tables = d["tables"]
        got_tables = sec["tables"]
        same(f"{tag}: detail table count", len(got_tables), len(want_tables))
        if not want_tables:
            same(f"{tag}: no-table notice present", sec["no_tables_msg"], True)

        for gt, wt in zip(got_tables, want_tables):
            total_tables += 1
            ttag = f"{tag} table {wt['table']}"
            same(f"{ttag}: header", gt["header"], f"Table {wt['table']} of {len(want_tables)}")
            same(f"{ttag}: data-table attr", gt["table_num"], wt["table"])
            same(f"{ttag}: speeds", gt["speeds"], wt["speeds"])
            same(f"{ttag}: temperatures", gt["temps"], wt["temperatures"])
            numbers_checked += sum(len(s["rpm"]) for s in gt["speeds"])
            numbers_checked += sum(len(r["values"]) for r in gt["temps"])

            if wt["fan_test_limits"]:
                same(f"{ttag}: fan_test_limits", gt["limits"], wt["fan_test_limits"])
                numbers_checked += 2 * len(gt["limits"])
            else:
                same(f"{ttag}: fan_test_limits empty", gt["limits"], [])
                same(f"{ttag}: fan_test_limits none line", gt["limits_none"], True)

            if wt["capability_data_00_fans"]:
                want_cd00 = "Capability Data 00 fans: " + ", ".join(
                    str(f) for f in wt["capability_data_00_fans"]
                )
            else:
                want_cd00 = "Capability Data 00 fans: none"
            same(f"{ttag}: capability_data_00_fans", gt["cd00"], want_cd00)

    # The measured speeds of one laptop: the page says that they are the listed speeds of Table 1
    block = re.search(r'<table id="measured-table">.*?</table>', raw_html, re.S)
    same("measured table present", block is not None, True)
    rows = re.findall(
        r'<tr data-level="(\d+)"><th scope="row">(\d+)</th><td class="num">(\d+)</td><td class="num">(\d+)</td></tr>',
        block.group(0) if block else "",
    )
    same("measured levels", [r[0] for r in rows], ["2", "3", "6", "7"])
    own = [d for d in dumps if d["bios_version"] == "R3CN44WW"]
    same("measured laptop is listed once", len(own), 1)
    for level, label, fan1, fan2 in rows:
        same(f"measured level {level}: label", label, level)
        for got, fan in ((fan1, 1), (fan2, 2)):
            want = [s["rpm"] for s in own[0]["tables"][0]["speeds"] if s["fan"] == fan][0][int(level) - 1]
            same(f"measured level {level}, fan {fan}", int(got), want)
            numbers_checked += 1

    # Ensure intro date matches data.json
    same("as_of date in page", data["as_of"] in raw_html, True)

    # Ensure required sentences and links appear
    same(
        "warning sentence present",
        "These tables are for reference. Do not write values to the firmware based on this page: wrong values can stop the fans."
        in raw_html,
        True,
    )
    same(
        "MSDM warning present",
        "Do not upload a full acpidump, because its MSDM table can hold your Windows key."
        in raw_html,
        True,
    )
    same(
        "issue link present",
        "https://github.com/Punnay299/lenovo-fans/issues" in raw_html,
        True,
    )
    same(
        "page link present",
        "https://punnay299.github.io/lenovo-fans/" in raw_html,
        True,
    )
    same(
        "linuxhw/ACPI credit count matches data.json",
        sum(1 for d in dumps if d["source_url"] and "linuxhw/ACPI" in d["source_url"]),
        14,
    )
    same(
        "linuxhw/ACPI credit text present",
        "14 dumps come from" in raw_html and "https://github.com/linuxhw/ACPI" in raw_html,
        True,
    )
    same(
        "CC BY 4.0 licence link present",
        "https://creativecommons.org/licenses/by/4.0/" in raw_html and "CC BY 4.0" in raw_html,
        True,
    )
    same(
        "local data file links present",
        'href="data.json"' in raw_html and 'href="fan-tables.txt"' in raw_html,
        True,
    )
    same(
        "GitHub blob links for FIELDS.md, LICENSE and LICENSE-MIT present",
        'href="https://github.com/Punnay299/lenovo-fans/blob/main/FIELDS.md"' in raw_html
        and 'href="https://github.com/Punnay299/lenovo-fans/blob/main/LICENSE"' in raw_html
        and 'href="https://github.com/Punnay299/lenovo-fans/blob/main/LICENSE-MIT"' in raw_html,
        True,
    )
    same(
        "footer copyright text present",
        "© 2026 Punnay Sharma. Free to use and share with credit to Punnay Sharma and a link to"
        in raw_html
        and "Commercial use needs a paid licence:" in raw_html,
        True,
    )

    for err in errors:
        print("MISMATCH:", err)

    print(
        f"{len(dumps)} dumps, {total_tables} tables, {numbers_checked} numbers checked; "
        f"{checks} checks, {len(errors)} differences"
    )
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
