"""
Pure-Python OOXML (.docx) Capstone Report Builder
===================================================
Builds a clean, formatted Microsoft Word (.docx) report for Vansh Negi
(Roll No. 2501730158) containing all 5 assignment phases, embedded figures,
terminal screenshots, benchmark tables, viva Q&A, and source-code appendices.

Run:  python3 build_docx_report.py
"""

from __future__ import annotations

import json
import os
import zipfile
from xml.sax.saxutils import escape

from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "outputs")
DOCX_PATH = os.path.join(BASE_DIR, "DAA_Capstone_Report_Vansh_Negi.docx")

# Page layout constants (A4-ish usable width ~ 6.5 inches = 5,943,600 EMU)
MAX_IMG_WIDTH_EMU = 5850000
EMU_PER_PX = 9525  # 96 DPI -> 914400 / 96


class DocxBuilder:
    def __init__(self) -> None:
        self.body_parts: list[str] = []
        self.images: list[tuple[str, str, str]] = []  # (rid, archive_name, disk_path)
        self._img_counter = 0

    def add_heading(self, text: str, level: int = 1) -> None:
        styles = {
            0: ("28", "1E293B", "240", "120", True),
            1: ("28", "0F766E", "280", "100", True),
            2: ("24", "1E293B", "200", "80", True),
            3: ("21", "334155", "160", "60", True),
        }
        sz, color, before, after, bold = styles.get(level, styles[2])
        b_xml = "<w:b/>" if bold else ""
        border = (
            '<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="CBD5E1"/></w:pBdr>'
            if level == 1
            else ""
        )
        self.body_parts.append(
            f'<w:p><w:pPr><w:spacing w:before="{before}" w:after="{after}"/>'
            f'<w:keepNext/>{border}</w:pPr>'
            f'<w:r><w:rPr>{b_xml}<w:color w:val="{color}"/><w:sz w:val="{sz}"/>'
            f'<w:szCs w:val="{sz}"/></w:rPr><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_title_block(self) -> None:
        lines = [
            ("K.R. Mangalam University, Gurugram, Haryana", "26", "334155", True),
            ("Capstone Assignment Report — Design & Analysis of Algorithms", "22", "64748B", False),
            ("MINI-COURIER PLANNER", "40", "0F766E", True),
            ("Merge Sort  •  0/1 Knapsack DP  •  Dijkstra  •  TSP Approximation (2-opt + Or-opt)", "20", "475569", False),
        ]
        for txt, sz, col, is_b in lines:
            b_xml = "<w:b/>" if is_b else ""
            self.body_parts.append(
                f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="80" w:after="80"/></w:pPr>'
                f'<w:r><w:rPr>{b_xml}<w:color w:val="{col}"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(txt)}</w:t></w:r></w:p>'
            )

    def add_paragraph(self, text: str, bold_prefix: str = "", space_after: int = 100) -> None:
        runs = ""
        if bold_prefix:
            runs += (
                f'<w:r><w:rPr><w:b/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(bold_prefix)}</w:t></w:r>'
            )
        runs += (
            f'<w:r><w:rPr><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'
        )
        self.body_parts.append(
            f'<w:p><w:pPr><w:spacing w:before="40" w:after="{space_after}" w:line="276" w:lineRule="auto"/></w:pPr>{runs}</w:p>'
        )

    def add_bullet(self, bold_lead: str, text: str) -> None:
        runs = ""
        if bold_lead:
            runs += (
                f'<w:r><w:rPr><w:b/><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
                f'<w:t xml:space="preserve">•  {escape(bold_lead)}</w:t></w:r>'
            )
            body = text
        else:
            body = f"•  {text}"
        runs += (
            f'<w:r><w:rPr><w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(body)}</w:t></w:r>'
        )
        self.body_parts.append(
            f'<w:p><w:pPr><w:ind w:left="360"/><w:spacing w:before="30" w:after="60" w:line="264" w:lineRule="auto"/></w:pPr>{runs}</w:p>'
        )

    def add_code_block(self, code_text: str) -> None:
        paras = []
        for line in code_text.rstrip("\n").splitlines():
            safe = escape(line if line else " ")
            paras.append(
                f'<w:p><w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>'
                f'<w:spacing w:before="0" w:after="0" w:line="220" w:lineRule="auto"/>'
                f'<w:ind w:left="140" w:right="140"/></w:pPr>'
                f'<w:r><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
                f'<w:sz w:val="16"/><w:szCs w:val="16"/><w:color w:val="0F172A"/></w:rPr>'
                f'<w:t xml:space="preserve">{safe}</w:t></w:r></w:p>'
            )
        self.body_parts.extend(paras)

    def add_table(self, headers: list[str], rows: list[list[str]], col_widths: list[int] | None = None) -> None:
        num_cols = len(headers)
        total_w = 9360  # 6.5 inches in dxa (twips)
        if col_widths is None:
            col_widths = [total_w // num_cols] * num_cols

        grid_cols = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
        tbl_pr = (
            '<w:tblPr>'
            f'<w:tblW w:w="{sum(col_widths)}" w:type="dxa"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="94A3B8"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
            '</w:tblBorders>'
            '<w:tblCellMar>'
            '<w:top w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
            '<w:bottom w:w="70" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
            '</w:tblCellMar>'
            '</w:tblPr>'
        )

        def make_row(cells: list[str], is_header: bool, shade: str = "") -> str:
            tcs = []
            for idx, val in enumerate(cells):
                shd_xml = f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>' if shade else ""
                b_xml = "<w:b/>" if is_header else ""
                col_xml = '<w:color w:val="FFFFFF"/>' if is_header else '<w:color w:val="0F172A"/>'
                sz = "19" if not is_header else "19"
                tcs.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{col_widths[idx]}" w:type="dxa"/>{shd_xml}</w:tcPr>'
                    f'<w:p><w:pPr><w:spacing w:before="20" w:after="20"/></w:pPr>'
                    f'<w:r><w:rPr>{b_xml}{col_xml}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
                    f'<w:t xml:space="preserve">{escape(str(val))}</w:t></w:r></w:p></w:tc>'
                )
            hdr_prop = "<w:tblHeader/>" if is_header else ""
            return f"<w:tr><w:trPr>{hdr_prop}<w:cantSplit/></w:trPr>{''.join(tcs)}</w:tr>"

        row_xml = [make_row(headers, True, "0F766E")]
        for r_idx, r in enumerate(rows):
            row_xml.append(make_row(r, False, "F8FAFC" if r_idx % 2 == 1 else ""))

        self.body_parts.append(
            f'<w:tbl>{tbl_pr}<w:tblGrid>{grid_cols}</w:tblGrid>{"".join(row_xml)}</w:tbl>'
            '<w:p><w:pPr><w:spacing w:before="0" w:after="80"/></w:pPr></w:p>'
        )

    def add_image(self, filename: str, caption: str, max_width_in: float = 6.2) -> None:
        disk_path = os.path.join(OUT_DIR, filename)
        with Image.open(disk_path) as im:
            px_w, px_h = im.size
        max_emu = int(max_width_in * 914400)
        cx = px_w * EMU_PER_PX
        cy = px_h * EMU_PER_PX
        if cx > max_emu:
            scale = max_emu / cx
            cx = int(cx * scale)
            cy = int(cy * scale)

        self._img_counter += 1
        rid = f"rIdImg{self._img_counter}"
        arc_name = f"media/image{self._img_counter}.png"
        self.images.append((rid, arc_name, disk_path))

        doc_id = self._img_counter
        drawing = (
            f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="100" w:after="40"/><w:keepNext/></w:pPr>'
            f'<w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{doc_id}" name="Picture {doc_id}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{doc_id}" name="{escape(filename)}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
        )
        cap_xml = (
            f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="20" w:after="140"/></w:pPr>'
            f'<w:r><w:rPr><w:i/><w:color w:val="475569"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(caption)}</w:t></w:r></w:p>'
        )
        self.body_parts.append(drawing + cap_xml)

    def add_page_break(self) -> None:
        self.body_parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def save(self, out_path: str) -> None:
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '</Types>'
        )

        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '</Relationships>'
        )

        img_rels = "".join(
            f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{arc}"/>'
            for rid, arc, _ in self.images
        )
        doc_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            f'{img_rels}'
            '</Relationships>'
        )

        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            '<w:docDefaults><w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>'
            '<w:sz w:val="21"/><w:szCs w:val="21"/>'
            '</w:rPr></w:rPrDefault></w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
            '</w:styles>'
        )

        sect_pr = (
            '<w:sectPr>'
            '<w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="720" w:footer="720"/>'
            '</w:sectPr>'
        )

        document_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
            'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
            f'<w:body>{"".join(self.body_parts)}{sect_pr}</w:body>'
            '</w:document>'
        )

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("word/_rels/document.xml.rels", doc_rels)
            zf.writestr("word/styles.xml", styles_xml)
            zf.writestr("word/document.xml", document_xml)
            for _, arc, disk_path in self.images:
                zf.write(disk_path, f"word/{arc}")


def build_report() -> None:
    with open(os.path.join(OUT_DIR, "benchmark_metrics.json"), encoding="utf-8") as f:
        metrics = json.load(f)

    doc = DocxBuilder()

    # --- Cover / Metadata Header ---
    doc.add_title_block()
    doc.add_table(
        ["Field", "Details"],
        [
            ["Course Title & Code", "Design & Analysis of Algorithms (ETCCDA302)"],
            ["Programme & Semester", "B.Tech CSE & Specializations"],
            ["Faculty Name", "Dr. Shweta Agarwal"],
            ["Assessment Type", "Coding-based Capstone (CO1, CO2, CO3, CO4; Bloom's L5)"],
            ["Maximum Marks", "100 (scaled down to 10 marks)"],
            ["Language / Tools", "Python 3.13 (Standard Library for algorithms; matplotlib + Pillow for charts)"],
            ["Student Name", "Vansh Negi"],
            ["Roll No.", "2501730158"],
        ],
        col_widths=[3000, 6360],
    )

    doc.add_heading("Table of Contents", level=1)
    for item in [
        "1. Overview",
        "2. Phase 1: Courier Problem Design and Planning",
        "3. Phase 2: Package Prioritization and Box Filling",
        "4. Phase 3: Route Maker and Graph Processing",
        "5. Phase 4: Performance Testing and Optimization",
        "6. Phase 5: Final Report, Interactive Web UI & Viva Readiness",
        "Appendix A: Source Code — planner/models.py & planner/sorting.py",
        "Appendix B: Source Code — planner/knapsack.py",
        "Appendix C: Source Code — planner/routing.py",
        "Appendix D: Source Code — planner/engine.py & main.py",
        "Appendix E: Source Code — tests.py & benchmarks.py",
        "Appendix F: Source Code — app.py & frontend/ (HTML, CSS, JS)",
    ]:
        doc.add_paragraph(item, space_after=40)

    doc.add_page_break()

    # --- 1. Overview ---
    doc.add_heading("1. Overview", level=1)
    doc.add_paragraph(
        "This report presents the Mini-Courier Planner, a modular Python prototype developed for the "
        "Design & Analysis of Algorithms (ETCCDA302) Capstone Assignment. Given an incoming list of customer "
        "parcels and a city road network, the application generates (a) an urgency-ranked parcel manifest, "
        "(b) a capacity-constrained optimal loading plan for one or more vehicle trips, and (c) an optimized "
        "delivery route with per-stop ETA verification."
    )
    doc.add_bullet("Sorting (Merge Sort): ", "Ranks parcels stably by delivery deadline, priority, and EXPRESS service tier.")
    doc.add_bullet("Dynamic Programming (0/1 Knapsack): ", "Selects the highest-utility parcel subset fitting vehicle capacity W.")
    doc.add_bullet("Graph Algorithms (Dijkstra): ", "Computes shortest road distances between the central hub and every delivery stop.")
    doc.add_bullet("Approximation & Local Search (NN-TSP + 2-opt + Or-opt): ", "Builds and refines a closed delivery tour, verified on small inputs with Held-Karp exact DP.")

    doc.add_paragraph(
        "The prototype was validated with 14 automated unit tests (all passing) and profiled on 15, 250, and 1,200 parcels "
        "across 12, 120, and 350 road hubs. It also includes a dynamic HTML/CSS/JS web dashboard served by a lightweight "
        "Python HTTP backend (app.py). On the 1,200-parcel stress test, naive O(k^3) 2-opt refinement dominated runtime "
        "(506.40 ms); replacing it with O(1) edge-delta 2-opt and Or-opt reduced routing refinement to 16.26 ms (a 31.1x speedup) "
        "and brought the entire pipeline down to 126.3 ms."
    )

    # --- 2. Phase 1 ---
    doc.add_heading("2. Phase 1: Courier Problem Design and Planning", level=1)
    doc.add_heading("2.1 Problem Statement", level=2)
    doc.add_paragraph(
        "A regional courier hub (HUB) dispatches delivery vans across a city road network. Each van has a maximum "
        "weight limit W in kilograms, and each parcel carries a weight, customer priority, deadline, and service tier. "
        "The planner must pick the best subset of parcels for the trip, find true shortest road paths between chosen stops, "
        "order the stops into a compact round trip starting and ending at HUB, check whether every parcel arrives on time, "
        "and queue remaining parcels for subsequent trips."
    )

    doc.add_heading("2.2 Data Design & Road Network Format", level=2)
    doc.add_table(
        ["Attribute", "Type", "Role in Pipeline"],
        [
            ["parcel_id", "string", "Unique identifier, e.g. CR101"],
            ["destination", "string", "Target hub code in the road network (e.g., SOH, GCR, DLF)"],
            ["weight_kg", "int", "Weight consumed against the vehicle's capacity limit W"],
            ["priority", "int (1..5)", "Customer priority rating (5 = highest urgency)"],
            ["deadline_hr", "float", "Delivery SLA window in hours from dispatch"],
            ["service_tier", "string", "EXPRESS (+10 bonus) or STANDARD (+0)"],
            ["utility (derived)", "int", "priority * 15 + max(0, round((16 - deadline_hr) * 2)) + tier_bonus"],
        ],
        col_widths=[1900, 1400, 6060],
    )

    doc.add_paragraph(
        "Roads are stored in CSV format (source, target, distance_km) and loaded into an undirected adjacency list "
        "RoadNetwork ({node: [(neighbor, km), ...]}). Because road graphs are sparse (|E| ~ 2.5 |V|), an adjacency list "
        "uses O(V + E) space and allows Dijkstra's min-heap to iterate only over real outgoing roads."
    )
    doc.add_table(
        ["Dataset", "Parcels (n)", "Hubs (V)", "Roads (E)", "Capacity (W)", "Purpose"],
        [
            ["small", "15", "12", "20", "45 kg", "Gurugram hub network for hand-tracing & viva"],
            ["medium", "250", "120", "300", "140 kg", "Connected random network (seed = 2026)"],
            ["large", "1,200", "350", "875", "420 kg", "Stress test for runtime & bottleneck analysis"],
        ],
        col_widths=[1200, 1300, 1200, 1200, 1400, 3060],
    )

    doc.add_heading("2.3 Algorithm Selection & System Flow", level=2)
    doc.add_table(
        ["Sub-Problem", "Selected Algorithm", "Why Chosen Over Alternatives", "Time / Space"],
        [
            ["Rank parcels", "Merge Sort", "Guaranteed O(n log n) worst case and stable on equal keys (unlike Quick Sort or Heap Sort).", "O(n log n) / O(n)"],
            ["Select trip load", "0/1 Knapsack (2D DP)", "Indivisible parcels cause greedy rules to miss optimal combinations; 2D DP supports traceback.", "O(nW) / O(nW)"],
            ["Hub distances", "Dijkstra (min-heap)", "Non-negative road lengths; computes shortest paths from HUB and each chosen stop.", "O((V+E) log V) / O(V)"],
            ["Initial route", "Nearest-Neighbour TSP", "Exact TSP is NP-hard; NN constructs a valid tour quickly in quadratic time.", "O(k^2) / O(k)"],
            ["Route cleanup", "2-opt (Delta) + Or-opt", "Eliminates crossing legs in O(1) per check and relocates misplaced stops.", "O(k^2) / pass"],
        ],
        col_widths=[1500, 2100, 4160, 1600],
    )
    doc.add_image("fig_architecture.png", "Figure 1: End-to-end architecture connecting sorting, DP, Dijkstra, and TSP refinement.", max_width_in=6.3)

    doc.add_heading("2.4 Assumptions & Defensive Guards", level=2)
    doc.add_bullet("Single vehicle per trip: ", "Each trip leaves HUB, visits selected stops, and returns to HUB. Multi-trip mode (--all-trips) schedules leftover parcels iteratively.")
    doc.add_bullet("Operational SLA timing: ", "Travel speed is 40 km/h with 5 minutes (0.0833 h) service time at each stop.")
    doc.add_bullet("Edge-case filtering: ", "Before Knapsack DP runs, disconnected destinations (dist == INF) and overweight parcels (> W) are safely separated so INF distances never enter the TSP matrix.")

    # --- 3. Phase 2 ---
    doc.add_heading("3. Phase 2: Package Prioritization and Box Filling", level=1)
    doc.add_heading("3.1 Parcel Prioritization via Merge Sort", level=2)
    doc.add_paragraph(
        "Merge Sort ranks parcels using the composite key (deadline_hr, -priority, tier_rank) so earlier deadlines come first, "
        "ties on deadline favor higher priority, and EXPRESS parcels precede STANDARD ones. When two parcels tie completely "
        "(such as CR104 and CR106, or CR105 and CR110), Merge Sort's <= comparison keeps their original arrival order."
    )
    doc.add_table(
        ["Rank", "Parcel", "Hub", "Wt (kg)", "Prio", "Deadline (h)", "Tier", "Utility"],
        [
            ["1", "CR101", "CYB", "14", "5", "3.0", "EXPRESS", "111"],
            ["2", "CR103", "SOH", "6", "5", "3.5", "EXPRESS", "110"],
            ["3", "CR104", "GCR", "9", "4", "4.0", "EXPRESS", "94"],
            ["4", "CR106", "DLF", "5", "4", "4.0", "EXPRESS", "94"],
            ["5", "CR102", "HUD", "11", "4", "4.0", "STANDARD", "84"],
            ["6", "CR111", "MGR", "10", "5", "5.0", "EXPRESS", "107"],
            ["7", "CR109", "UDY", "7", "4", "5.5", "STANDARD", "81"],
            ["8", "CR105", "PAL", "13", "3", "6.5", "STANDARD", "64"],
            ["9", "CR110", "S14", "8", "3", "6.5", "STANDARD", "64"],
            ["10", "CR107", "BDP", "16", "3", "7.5", "STANDARD", "62"],
            ["11", "CR113", "IMT", "9", "4", "8.0", "STANDARD", "76"],
            ["12", "CR108", "IMT", "12", "2", "9.0", "STANDARD", "44"],
            ["13", "CR115", "PAL", "5", "2", "10.0", "STANDARD", "42"],
            ["14", "CR112", "BDP", "4", "2", "11.0", "STANDARD", "40"],
            ["15", "CR114", "GCR", "6", "1", "12.5", "STANDARD", "22"],
        ],
        col_widths=[750, 1100, 900, 1100, 900, 1500, 1400, 1710],
    )
    doc.add_image("screen_1_manifest_sort.png", "Screenshot 1: Incoming manifest and Merge Sort output with 4-sort consistency check.", max_width_in=6.1)

    doc.add_heading("3.2 Optimal Box Filling via 0/1 Knapsack DP", level=2)
    doc.add_paragraph(
        "With vehicle capacity W = 45 kg, let dp[i][w] be the maximum utility achievable from the first i parcels within weight w:\n"
        "  dp[i][w] = dp[i-1][w]   if weight_i > w\n"
        "  dp[i][w] = max(dp[i-1][w], dp[i-1][w - weight_i] + utility_i)   otherwise\n"
        "Walking backwards from dp[15][45] = 550 recovers the exact subset whenever dp[i][w] != dp[i-1][w]."
    )
    doc.add_image("screen_2_knapsack.png", "Screenshot 2: 0/1 Knapsack DP table snapshot (capacity step 5 kg) and greedy comparison.", max_width_in=6.1)

    doc.add_table(
        ["Parcel", "Destination", "Weight (kg)", "Utility", "Packing Role"],
        [
            ["CR103", "SOH", "6", "110", "High utility density (18.33/kg), 3.5h EXPRESS"],
            ["CR104", "GCR", "9", "94", "4.0h EXPRESS"],
            ["CR106", "DLF", "5", "94", "Highest density (18.80/kg), 4.0h EXPRESS"],
            ["CR111", "MGR", "10", "107", "Priority 5 EXPRESS"],
            ["CR109", "UDY", "7", "81", "Mid-weight high-priority stop"],
            ["CR110", "S14", "8", "64", "Fills remaining 8 kg to hit 45/45 kg"],
            ["Total", "6 stops", "45 / 45 kg", "550", "Optimal subset (9 parcels deferred to Trips #2-#4)"],
        ],
        col_widths=[1100, 1300, 1400, 1100, 4460],
    )
    doc.add_paragraph(
        "DP vs. Greedy: Notably, DP skips CR101 (14 kg, utility 111) even though it has the earliest deadline. "
        "Locking 14 kg into CR101 leaves insufficient room for complementary parcels. Thus DP achieves 550 utility, "
        "beating Greedy (Utility/Weight) at 526 (+24) and Greedy (Earliest Deadline) at 493 (+57)."
    )

    # --- 4. Phase 3 ---
    doc.add_heading("4. Phase 3: Route Maker and Graph Processing", level=1)
    doc.add_heading("4.1 Dijkstra Shortest-Path Matrix", level=2)
    doc.add_paragraph(
        "Binary-heap Dijkstra runs from HUB and from each of the 6 chosen stops (DLF, GCR, MGR, S14, SOH, UDY) "
        "to build the 7x7 all-pairs shortest-path matrix (km) below:"
    )
    doc.add_table(
        ["From \\ To", "HUB", "DLF", "GCR", "MGR", "S14", "SOH", "UDY"],
        [
            ["HUB", "0.0", "11.5", "9.0", "8.0", "3.5", "4.0", "9.5"],
            ["DLF", "11.5", "0.0", "4.5", "3.5", "8.0", "13.0", "6.0"],
            ["GCR", "9.0", "4.5", "0.0", "8.0", "12.5", "9.5", "10.5"],
            ["MGR", "8.0", "3.5", "8.0", "0.0", "4.5", "9.5", "6.5"],
            ["S14", "3.5", "8.0", "12.5", "4.5", "0.0", "7.5", "6.0"],
            ["SOH", "4.0", "13.0", "9.5", "9.5", "7.5", "0.0", "13.5"],
            ["UDY", "9.5", "6.0", "10.5", "6.5", "6.0", "13.5", "0.0"],
        ],
        col_widths=[1200] + [1165] * 7,
    )
    doc.add_paragraph(
        "Paths without direct roads automatically route through transit hubs—for example, HUB -> GCR uses HUD "
        "(HUB -> HUD -> GCR = 9.0 km) and HUB -> DLF uses S14 and MGR (HUB -> S14 -> MGR -> DLF = 11.5 km)."
    )

    doc.add_heading("4.2 Nearest-Neighbour TSP & Local-Search Refinement", level=2)
    doc.add_paragraph(
        "Starting at HUB, Nearest-Neighbour greedily visits the closest unvisited stop: "
        "HUB -> S14 (3.5) -> MGR (4.5) -> DLF (3.5) -> GCR (4.5) -> SOH (9.5) -> UDY (13.5) -> HUB (9.5), "
        "totaling 48.5 km. Because the greedy choices leave UDY isolated at the end, the tour makes a 13.5 km cross-city jump."
    )
    doc.add_paragraph(
        "Applying 2-opt (plus Or-opt) reverses the suboptimal loop to produce HUB -> SOH -> GCR -> DLF -> MGR -> UDY -> S14 -> HUB "
        "at 37.5 km — saving 11.0 km (22.7%). Exact Held-Karp bitmask DP confirms 37.5 km is the global optimum (ratio = 1.000)."
    )
    doc.add_image("fig_route_map.png", "Figure 2: Sample Gurugram hub network showing Trip #1's optimal 37.5 km road route.", max_width_in=5.8)

    doc.add_heading("4.3 Expanded Road Path, SLA Check & Multi-Trip Dispatch", level=2)
    doc.add_paragraph(
        "Expanding every leg via Dijkstra's predecessor links yields the 9-hop physical road path: "
        "HUB -> SOH -> HUD -> GCR -> DLF -> MGR -> CYB -> UDY -> S14 -> HUB (37.5 km, 1.44 hr total trip time)."
    )
    doc.add_table(
        ["Parcel", "Stop", "ETA (hr)", "Deadline (hr)", "Slack (hr)", "Status"],
        [
            ["CR103", "SOH", "0.10", "3.5", "+3.40", "ON TIME"],
            ["CR104", "GCR", "0.42", "4.0", "+3.58", "ON TIME"],
            ["CR106", "DLF", "0.62", "4.0", "+3.38", "ON TIME"],
            ["CR111", "MGR", "0.79", "5.0", "+4.21", "ON TIME"],
            ["CR109", "UDY", "1.03", "5.5", "+4.47", "ON TIME"],
            ["CR110", "S14", "1.27", "6.5", "+5.23", "ON TIME"],
        ],
        col_widths=[1400, 1200, 1500, 1700, 1700, 1860],
    )
    doc.add_paragraph(
        "In multi-trip mode (--all-trips), the remaining 9 parcels are dispatched cleanly across Trip #2 (5 parcels, 59.5 km), "
        "Trip #3 (3 parcels, 53.5 km), and Trip #4 (1 parcel, 18.0 km), with zero missed deadlines across the entire manifest."
    )
    doc.add_image("screen_3_routing_sla.png", "Screenshot 3: Dijkstra matrix, NN vs 2-opt/Held-Karp, SLA table, and multi-trip schedule.", max_width_in=6.1)

    # --- 5. Phase 4 ---
    doc.add_heading("5. Phase 4: Performance Testing and Optimization", level=1)
    doc.add_heading("5.1 Automated Verification Suite (tests.py)", level=2)
    doc.add_table(
        ["Test IDs", "Verification Scope", "Result"],
        [
            ["T01–T04", "Merge, 3-Way Quick, Heap & Insertion Sort match sorted(); stability on ties; empty/single lists", "PASS (4/4)"],
            ["T05–T07", "2D DP matches exhaustive 2^n brute force (15 trials), Top-Down Memo DP & 1D DP; cap=0 & overweight", "PASS (3/3)"],
            ["T08–T10", "Dijkstra & Early-Exit Dijkstra match Floyd-Warshall (O(V^3)); negative edge weight rejected", "PASS (3/3)"],
            ["T11–T14", "Held-Karp exact TSP bounds Or-opt <= 2-opt <= NN; multi-trip completeness; island guard; live Web API test", "PASS (4/4)"],
        ],
        col_widths=[1200, 6760, 1400],
    )
    doc.add_image("screen_4_tests.png", "Screenshot 4: Output of unittest suite showing all 14 tests passing in 0.257 s.", max_width_in=6.1)

    doc.add_heading("5.2 Component Benchmarks & Algorithmic Observations", level=2)
    s_data = metrics["sorting"]
    doc.add_table(
        ["Sorting Algorithm", "n=100", "n=500", "n=1,000", "n=2,500", "n=5,000"],
        [
            [name] + [f"{v:.3f}" for v in vals]
            for name, vals in s_data["series_ms"].items()
        ],
        col_widths=[2500] + [1372] * 5,
    )
    doc.add_image("chart_sorting.png", "Figure 3: Sorting runtime vs parcel count n (log scale).", max_width_in=5.8)
    doc.add_paragraph(
        "Insertion Sort grows quadratically to 1,417.66 ms at n=5,000. Notably, 3-Way Quick Sort (7.90 ms) runs faster "
        "than Merge Sort (24.04 ms) and Heap Sort (42.25 ms) because courier deadlines contain many duplicate values, "
        "which Dutch-National-Flag 3-way partitioning collapses in a single pass. Merge Sort is retained for guaranteed O(n log n) stability."
    )

    k_data = metrics["knapsack"]
    doc.add_table(
        ["Knapsack Variant (W=220)", "n=50", "n=150", "n=300", "n=600", "n=900"],
        [
            [name] + [f"{v:.3f}" for v in vals]
            for name, vals in k_data["series_ms"].items()
        ],
        col_widths=[2500] + [1372] * 5,
    )
    doc.add_image("chart_knapsack.png", "Figure 4: Knapsack runtime scaling (left) and exact DP vs Greedy utility across capacities (right).", max_width_in=6.3)
    doc.add_paragraph(
        "Bottom-up 2D DP scales linearly in n (0.964 ms to 16.252 ms). Top-Down Memoized DP is ~12x slower (198.99 ms at n=900) "
        "due to Python recursion overhead and tuple dictionary lookups. 1D DP cuts memory to O(W) and runs ~31% faster, "
        "while 2D DP remains essential for recovering the selected parcel list."
    )

    doc.add_image("chart_dijkstra_tsp.png", "Figure 5: Dijkstra scaling, TSP heuristic runtimes (log scale), and route length reduction.", max_width_in=6.4)
    doc.add_paragraph(
        "Two key routing findings emerged from profiling:\n"
        "1. Target-Aware Early-Exit Dijkstra vs Full Dijkstra: On 2,000 hubs with k=20 uniformly random targets, Early-Exit "
        "took 3.031 ms vs 2.710 ms for Full Dijkstra. When stops are scattered city-wide, the farthest stop lies near the outer "
        "boundary so ~95%+ of nodes settle anyway, making per-pop set tracking slightly slower than a plain scan.\n"
        "2. O(1) Delta 2-opt + Or-opt: At k=100 stops, naive O(k^3) 2-opt takes 298.41 ms vs 6.389 ms for O(1)-delta 2-opt (46.7x faster). "
        "Adding Or-opt 1-node relocation costs ~2.4 ms more while cutting route length further on k=50, k=75 (-28.4 km), and k=100."
    )

    doc.add_heading("5.3 End-to-End Pipeline Comparison & Optimizations", level=2)
    pipe_rows = []
    for r in metrics["pipeline"]:
        pipe_rows.append([
            r["dataset"], str(r["parcels"]), str(r["hubs"]), f"{r['chosen']}/{r['stops']}",
            f"{r['sort_ms']:.3f}", f"{r['knapsack_ms']:.3f}", f"{r['dijkstra_full_ms']:.3f}",
            f"{r['nn_tsp_ms']:.3f}", f"{r['two_opt_naive_ms']:.3f}", f"{r['refined_opt_ms']:.3f}",
            f"{r['nn_km']:.1f} -> {r['refined_km']:.1f}",
        ])
    doc.add_table(
        ["Set", "n", "V", "Pick/Stop", "Sort", "Knap", "Dijk", "NN", "2opt-N", "FastOpt", "NN -> Opt km"],
        pipe_rows,
        col_widths=[750, 550, 550, 950, 750, 750, 750, 700, 950, 950, 1710],
    )
    doc.add_image("chart_pipeline_breakdown.png", "Figure 6: End-to-end optimized pipeline runtime breakdown across small, medium, and large datasets.", max_width_in=5.8)
    doc.add_image("screen_5_benchmarks.png", "Screenshot 5: Raw terminal benchmark output generated by benchmarks.py.", max_width_in=6.1)

    doc.add_paragraph(
        "Future Optimizations: (1) Integrate delivery deadlines directly inside route search (Time-Window VRP) instead of "
        "checking SLAs post-hoc; (2) use A* with geographic coordinates for point-to-point queries on massive road maps; "
        "and (3) parallelize multi-source Dijkstra across multiple vehicle fleets."
    )

    # --- 6. Phase 5 ---
    doc.add_heading("6. Phase 5: Final Report, Interactive Web UI & Viva Readiness", level=1)
    doc.add_heading("6.1 Dynamic HTML / CSS / JS Web Frontend (app.py + frontend/)", level=2)
    doc.add_paragraph(
        "To make the planner interactive for live demonstrations and custom testing, a zero-dependency Python HTTP server "
        "(app.py) serves a dynamic dashboard built with semantic HTML5, responsive CSS Grid (styles.css), and vanilla "
        "JavaScript (app.js). Users can switch datasets, drag the vehicle capacity slider, toggle Or-opt or Nearest-Neighbour "
        "route overlays, add or remove parcels live, inspect the 0/1 Knapsack DP table heatmap, and hover over hubs on the "
        "interactive SVG Gurugram road network to inspect arrival ETAs."
    )
    doc.add_image("screen_6_frontend_ui.png", "Screenshot 6: Live interactive HTML/CSS/JS frontend connected to the Python backend.", max_width_in=6.3)

    doc.add_heading("6.2 Project Structure & Execution Steps", level=2)
    doc.add_table(
        ["File / Folder", "Purpose"],
        [
            ["app.py & frontend/", "Python HTTP JSON API + dynamic HTML/CSS/JS dashboard with SVG route map"],
            ["main.py", "CLI entry point for single-trip & multi-trip planning + JSON export"],
            ["planner/models.py", "Parcel, RoadNetwork, TripSummary dataclasses and CSV I/O"],
            ["planner/sorting.py", "Merge Sort, 3-Way Quick Sort, Heap Sort, Insertion Sort"],
            ["planner/knapsack.py", "2D DP with traceback, Top-Down Memo DP, 1D DP, Greedy baselines"],
            ["planner/routing.py", "Dijkstra, Early-Exit Dijkstra, Floyd-Warshall, NN-TSP, 2-opt, Or-opt, Held-Karp"],
            ["planner/engine.py", "End-to-end single-trip and multi-trip dispatch engine"],
            ["tests.py & benchmarks.py", "14 unit tests + dataset generator & step-by-step profiler"],
            ["visuals.py", "Generates architecture diagram, route map, charts, and terminal screenshots"],
            ["data/ & outputs/", "Small/medium/large CSV datasets, JSON outputs, PNG figures, and run logs"],
        ],
        col_widths=[2800, 6560],
    )
    doc.add_code_block(
        "cd daa_courier_capstone\n"
        "python3 app.py                  # Launch interactive Web UI at http://127.0.0.1:8000\n"
        "python3 main.py --all-trips     # Sample Gurugram dispatch + multi-trip schedule\n"
        "python3 tests.py                # Verify 14/14 correctness tests\n"
        "python3 benchmarks.py           # Run scaling benchmarks & export metrics JSON\n"
        "python3 visuals.py              # Regenerate figures, charts & terminal captures"
    )

    doc.add_heading("6.3 Viva Questions & Answers", level=2)
    doc.add_table(
        ["Viva Question", "Concise Answer"],
        [
            ["Why choose Merge Sort over 3-Way Quick Sort?", "Merge Sort is stable (preserves arrival order on tied deadlines) and guarantees O(n log n) worst-case time."],
            ["Why did DP skip CR101 (3.0h deadline)?", "CR101 is 14 kg; skipping it allows packing smaller high-density parcels to utilize all 45/45 kg for 550 utility vs 526 greedy."],
            ["How does 2D Knapsack traceback work?", "Walk i from n down to 1: if dp[i][w] != dp[i-1][w], parcel i was selected, so subtract weight_i from w."],
            ["Why does Dijkstra fail with negative weights?", "Once a node is popped from the min-heap it is treated as final; a negative edge later could offer a shorter path."],
            ["Why wasn't Early-Exit Dijkstra faster here?", "Random city-wide stops sit near the graph perimeter, so ~95%+ of vertices settle anyway and Python set checks add overhead."],
            ["How does O(1) delta 2-opt work?", "Reversing segment [i..j] alters only 4 edges: delta = D[a][c] + D[b][d] - D[a][b] - D[c][d], evaluated in O(1) time."],
        ],
        col_widths=[3400, 5960],
    )

    doc.add_heading("6.4 Conclusion & Originality Declaration", level=2)
    doc.add_paragraph(
        "The Mini-Courier Planner demonstrates how sorting, dynamic programming, shortest-path graph algorithms, and "
        "TSP local-search approximations work together as a practical courier dispatch pipeline. Every component was "
        "implemented cleanly in Python, verified against exact mathematical oracles, and profiled to expose real "
        "bottlenecks and trade-offs."
    )
    doc.add_paragraph(
        "Originality Declaration: I declare that this capstone assignment has been completed individually. All source code, "
        "datasets, tests, benchmarks, and figures were written and executed for this submission, and I can trace and explain "
        "every algorithm implemented.",
        bold_prefix="",
    )
    doc.add_paragraph("Student Name: Vansh Negi          Roll No.: 2501730158          Signature: ______________________")

    # --- Source Code Appendices ---
    appendices = [
        ("Appendix A: Source Code — planner/models.py & planner/sorting.py", ["planner/models.py", "planner/sorting.py"]),
        ("Appendix B: Source Code — planner/knapsack.py", ["planner/knapsack.py"]),
        ("Appendix C: Source Code — planner/routing.py", ["planner/routing.py"]),
        ("Appendix D: Source Code — planner/engine.py & main.py", ["planner/engine.py", "main.py"]),
        ("Appendix E: Source Code — tests.py & benchmarks.py", ["tests.py", "benchmarks.py"]),
        ("Appendix F: Source Code — app.py & frontend/ (HTML, CSS, JS)", ["app.py", "frontend/index.html", "frontend/styles.css", "frontend/app.js"]),
    ]
    for title, rel_paths in appendices:
        doc.add_page_break()
        doc.add_heading(title, level=1)
        for rel in rel_paths:
            doc.add_heading(rel, level=2)
            with open(os.path.join(BASE_DIR, rel), encoding="utf-8") as f:
                doc.add_code_block(f.read())

    doc.save(DOCX_PATH)
    print(f"Created Word report: {DOCX_PATH}")


if __name__ == "__main__":
    build_report()
