#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
document_ingester.py
====================
Document ingestion module for DeepScout (DeckStudio-Den research sub-skill).

Parses user-provided documents (PDF, DOCX, XLSX) and extracts structured data
points tagged as [USER-DOC] authority sources for downstream evidence chains.

All parsing is pure stdlib -- no external dependencies.

CLI
---
  python document_ingester.py ingest  report.pdf  [--json] [-o out.json]
  python document_ingester.py extract report.docx [--json] [-o points.json]
  python document_ingester.py batch   a.pdf b.xlsx c.docx [--json] [-o batch.json]

Pure stdlib -- no external dependencies.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Dict, List, Optional, Tuple

__version__ = "1.0.0"

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SUPPORTED_FORMATS = {".pdf", ".docx", ".xlsx"}
AUTHORITY_TAG = "[USER-DOC]"  # Equivalent to primary source in quality control

# ---------------------------------------------------------------------------
# Data-point extraction patterns  (Chinese + English)
# ---------------------------------------------------------------------------

# Statistics -----------------------------------------------------------------
_STAT_PATTERNS: List[Tuple[str, str]] = [
    # Percentage: "35%", "35.2 %", "百分之十二"
    (r"(\d[\d,.]*\s*%)", "percent"),
    (r"(百分之[\d.]+)", "percent"),
    # Currency / magnitude: "$12 million", "35亿元", "120万", "EUR 4.5bn"
    (r"([\$€£¥]\s*\d[\d,.]*(?:\s*(?:million|billion|trillion|[MBK])\b)?)", "currency"),
    (r"(\d[\d,.]*\s*(?:亿|万|千|百|万亿元|亿元|万元|元|人民币|美元|欧元|日元|英镑))", "currency"),
    (r"((?:USD|EUR|CNY|JPY|GBP)\s*\d[\d,.]*(?:\s*(?:million|billion|trillion))?)", "currency"),
    # Growth / decline: "增长12%", "下降3.5个百分点", "同比增长25%"
    (r"((?:同比|环比|累计|同比)?(?:增长|下降|上升|降低|提高|减少|增速|增幅|降幅)\s*[\d.]+\s*%?)", "growth"),
    (r"((?:grew|grown|growth|decline|decrease|increase|rose|fallen|dropped)\s+(?:by\s+)?[\d.]+\s*%?)", "growth"),
    # General numeric with context: "达到120", "突破5000万", "约350亿"
    (r"((?:达到|超过|突破|约|近|高达|低至|接近|逾)\s*\d[\d,.]*(?:\s*(?:亿|万|%|个|家|人|年|月|日|次|件|台|套))?)", "magnitude"),
    (r"((?:reached|exceeded|surpassed|over|nearly|approximately|about)\s*\d[\d,.]*)", "magnitude"),
    # Ratio / multiple: "占比35%", "是...的3倍"
    (r"(占比\s*\d[\d,.]*\s*%?)", "ratio"),
    (r"(\d[\d,.]*\s*倍)", "ratio"),
]

# Comparisons ----------------------------------------------------------------
_COMPARISON_PATTERNS: List[str] = [
    r"(.{2,15}(?:比|较|更|超过|低于|高于|大于|小于|不及|不到).{2,20})",
    r"(.{2,15}(?:vs\.?|versus|compared (?:to|with)|outperform|underperform).{2,20})",
    r"(.{2,15}(?:高出|低出|多出|少于|优于|劣于|领先于|落后于).{2,20})",
]

# Rankings -------------------------------------------------------------------
_RANKING_PATTERNS: List[str] = [
    r"(第[一二三四五六七八九十\d]+(?:名|位|大|强|高|快|多))",
    r"(排名\s*(?:第\s*)?[\d一二三四五六七八九十]+)",
    r"([Tt]op\s*\d+)",
    r"(CR\d+)",
    r"(市占率\s*[\d.]+\s*%)",
    r"(市场份额\s*[\d.]+\s*%)",
    r"(market\s+share\s*[\d.]+\s*%)",
    r"((?:largest|biggest|smallest|fastest|leading)\s+(?:player|company|firm|vendor|provider))",
]

# Dates ----------------------------------------------------------------------
_DATE_PATTERNS: List[str] = [
    r"(\d{4}\s*[年/.\\-]\s*(?:\d{1,2}\s*[月/.\\-]\s*)?(?:\d{1,2}[日号]?)?)",
    r"(\d{4}\s*[Qq][1-4])",
    r"((?:FY| fiscal year)\s*\d{4})",
    r"((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4})",
    r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[.]?\s+\d{4})",
    r"((?:20[0-3]\d|19\d{2})年(?:度)?)",
]

# Named entities (simple heuristics) -----------------------------------------
_ENTITY_PATTERNS: List[str] = [
    # Chinese company names ending with common suffixes
    r"([\u4e00-\u9fff]{2,15}(?:集团|公司|科技|股份|有限|控股|投资|银行|证券|保险|基金))",
    # English company suffixes (capitalised word sequences)
    r"([A-Z][A-Za-z\s&,.''-]{1,40}(?:Inc|Corp|Ltd|LLC|Co|Group|Holdings|Bank|Capital)\.?)",
    # Well-known orgs
    r"((?:IDC|Gartner|McKinsey|BCG|Bain|Deloitte|PwC|EY|KPMG|Statista|Forrester|CB\s*Insights|Frost\s*&\s*Sullivan))",
    # Chinese institution names
    r"([\u4e00-\u9fff]{2,12}(?:研究院|研究所|协会|学会|中心|委员会|部|局|署|院))",
]

# Compile everything once at module level ------------------------------------
_COMPILED_STAT: List[Tuple[re.Pattern, str]] = [
    (re.compile(p, re.IGNORECASE), label) for p, label in _STAT_PATTERNS
]
_COMPILED_COMPARISON: List[re.Pattern] = [
    re.compile(p, re.IGNORECASE) for p in _COMPARISON_PATTERNS
]
_COMPILED_RANKING: List[re.Pattern] = [
    re.compile(p, re.IGNORECASE) for p in _RANKING_PATTERNS
]
_COMPILED_DATE: List[re.Pattern] = [
    re.compile(p) for p in _DATE_PATTERNS
]
_COMPILED_ENTITY: List[re.Pattern] = [
    re.compile(p) for p in _ENTITY_PATTERNS
]

# Number extraction helper
_NUMBER_RE = re.compile(r"[\d,]+(?:\.\d+)?")


# ============================================================================
#  PDF TEXT EXTRACTION  (minimal, pure stdlib)
# ============================================================================

def _extract_pdf_text(raw: bytes) -> Tuple[str, int]:
    """Extract text from a raw PDF byte stream.

    Strategy:
        1.  Locate text objects between BT (Begin Text) and ET (End Text).
        2.  Within each text object, extract operands of Tj, TJ, ', " operators.
        3.  Attempt to decode parenthesised strings (PDF literal strings).
        4.  Count pages by looking for /Type /Page entries.

    Returns (full_text, page_count).
    """
    text_parts: List[str] = []
    page_count = 0

    # --- Page count ---------------------------------------------------------
    # Match /Type /Page (but not /Type /Pages)
    page_pattern = re.compile(rb"/Type\s*/Page\b(?!s)")
    page_count = len(page_pattern.findall(raw))
    if page_count == 0:
        # Fallback: look for /Count <number> under /Pages
        count_match = re.search(rb"/Pages.*?/Count\s+(\d+)", raw, re.DOTALL)
        if count_match:
            page_count = int(count_match.group(1))
        else:
            page_count = 1

    # --- Text extraction from BT...ET blocks --------------------------------
    bt_et_re = re.compile(rb"BT(.*?)ET", re.DOTALL)

    for block_match in bt_et_re.finditer(raw):
        block = block_match.group(1)
        # Tj operator: (string) Tj
        tj_re = re.compile(rb"\(([^)]*)\)\s*Tj")
        for m in tj_re.finditer(block):
            text_parts.append(_decode_pdf_string(m.group(1)))

        # TJ operator: [(string) num (string) ...] TJ
        tj_array_re = re.compile(rb"\[(.*?)\]\s*TJ", re.DOTALL)
        for m in tj_array_re.finditer(block):
            array_content = m.group(1)
            str_re = re.compile(rb"\(([^)]*)\)")
            for sm in str_re.finditer(array_content):
                text_parts.append(_decode_pdf_string(sm.group(1)))

        # ' operator: (string) '
        quote_re = re.compile(rb"\(([^)]*)\)\s*'")
        for m in quote_re.finditer(block):
            text_parts.append(_decode_pdf_string(m.group(1)))
            text_parts.append("\n")

    full_text = " ".join(text_parts)
    # Collapse multiple spaces, clean up
    full_text = re.sub(r" {2,}", " ", full_text).strip()
    return full_text, page_count


def _decode_pdf_string(raw_bytes: bytes) -> str:
    """Attempt to decode a PDF literal string.

    PDF strings can use octal escapes (\\0nn), hex escapes (\\xNN),
    and standard C escapes.  We do a best-effort decode.
    """
    try:
        text = raw_bytes.decode("utf-8", errors="replace")
    except Exception:
        text = raw_bytes.decode("latin-1", errors="replace")

    # Process common escape sequences
    text = text.replace("\\n", "\n").replace("\\r", "\r").replace("\\t", "\t")
    text = text.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")

    # Octal escapes: \0nn or \nnn
    def _octal_replace(m: re.Match) -> str:
        try:
            return chr(int(m.group(1), 8))
        except (ValueError, OverflowError):
            return m.group(0)

    text = re.sub(r"\\(\d{1,3})", _octal_replace, text)
    return text


def _extract_pdf_metadata(raw: bytes) -> Dict[str, str]:
    """Extract basic metadata from PDF Info dictionary."""
    meta: Dict[str, str] = {"title": "", "author": "", "created": ""}

    title_m = re.search(rb"/Title\s*\(([^)]+)\)", raw)
    if title_m:
        meta["title"] = _decode_pdf_string(title_m.group(1))

    author_m = re.search(rb"/Author\s*\(([^)]+)\)", raw)
    if author_m:
        meta["author"] = _decode_pdf_string(author_m.group(1))

    created_m = re.search(rb"/CreationDate\s*\(([^)]+)\)", raw)
    if created_m:
        meta["created"] = created_m.group(1).decode("latin-1", errors="replace")

    return meta


# ============================================================================
#  DOCX PARSING
# ============================================================================

_DOCX_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _parse_docx(filepath: str) -> Tuple[str, List[Dict[str, str]], List[Dict], Dict[str, str]]:
    """Parse a .docx file.

    Returns (full_text, sections, tables, metadata).
    """
    full_text_parts: List[str] = []
    sections: List[Dict[str, str]] = []
    tables: List[Dict] = []
    metadata: Dict[str, str] = {"title": "", "author": "", "created": ""}

    current_heading: Optional[str] = None
    current_section_text: List[str] = []

    try:
        with zipfile.ZipFile(filepath, "r") as zf:
            # --- Metadata from core.xml ------------------------------------
            if "docProps/core.xml" in zf.namelist():
                try:
                    core_xml = zf.read("docProps/core.xml")
                    core_root = ET.fromstring(core_xml)
                    dc_ns = "{http://purl.org/dc/elements/1.1/}"
                    cp_ns = "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}"

                    title_el = core_root.find(f"{dc_ns}title")
                    if title_el is not None and title_el.text:
                        metadata["title"] = title_el.text

                    author_el = core_root.find(f"{dc_ns}creator")
                    if author_el is not None and author_el.text:
                        metadata["author"] = author_el.text

                    created_el = core_root.find(f"{cp_ns}created")
                    if created_el is not None and created_el.text:
                        metadata["created"] = created_el.text
                except Exception:
                    pass

            # --- Document body -----------------------------------------------
            if "word/document.xml" not in zf.namelist():
                return "", sections, tables, metadata

            doc_xml = zf.read("word/document.xml")
            root = ET.fromstring(doc_xml)

            ns = _DOCX_NS

            # Walk paragraphs
            body = root.find(f"{ns}body")
            if body is None:
                return "", sections, tables, metadata

            for elem in body:
                tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag

                if tag == "p":
                    para_text = _extract_docx_paragraph_text(elem, ns)

                    # Check if paragraph is a heading
                    heading_level = _get_docx_heading_level(elem, ns)
                    if heading_level and para_text.strip():
                        # Save previous section
                        if current_heading is not None or current_section_text:
                            sections.append({
                                "title": current_heading or "",
                                "content": "\n".join(current_section_text),
                            })
                        current_heading = para_text.strip()
                        current_section_text = []
                    elif para_text.strip():
                        current_section_text.append(para_text.strip())
                        full_text_parts.append(para_text.strip())

                elif tag == "tbl":
                    table_data = _extract_docx_table(elem, ns)
                    if table_data:
                        tables.append(table_data)

            # Flush last section
            if current_heading is not None or current_section_text:
                sections.append({
                    "title": current_heading or "",
                    "content": "\n".join(current_section_text),
                })

    except zipfile.BadZipFile:
        raise ValueError(f"Corrupt or invalid DOCX file: {filepath}")

    full_text = "\n".join(full_text_parts)
    return full_text, sections, tables, metadata


def _extract_docx_paragraph_text(para: ET.Element, ns: str) -> str:
    """Extract all text from a <w:p> element."""
    texts: List[str] = []
    for run in para.iter(f"{ns}r"):
        for t in run.iter(f"{ns}t"):
            if t.text:
                texts.append(t.text)
    return "".join(texts)


def _get_docx_heading_level(para: ET.Element, ns: str) -> Optional[int]:
    """Return heading level (1-9) if paragraph is a heading, else None."""
    pPr = para.find(f"{ns}pPr")
    if pPr is not None:
        pStyle = pPr.find(f"{ns}pStyle")
        if pStyle is not None:
            val = pStyle.get(f"{ns}val", "")
            # Heading styles: Heading1, Heading2, ..., or just "1", "2", etc.
            m = re.match(r"(?:[Hh]eading)?(\d)", val)
            if m:
                return int(m.group(1))
    return None


def _extract_docx_table(tbl: ET.Element, ns: str) -> Optional[Dict]:
    """Extract table data from a <w:tbl> element."""
    rows_data: List[List[str]] = []
    for tr in tbl.iter(f"{ns}tr"):
        cells: List[str] = []
        for tc in tr.iter(f"{ns}tc"):
            cell_texts: List[str] = []
            for p in tc.iter(f"{ns}p"):
                cell_texts.append(_extract_docx_paragraph_text(p, ns))
            cells.append(" ".join(cell_texts).strip())
        rows_data.append(cells)

    if not rows_data:
        return None

    headers = rows_data[0] if rows_data else []
    return {
        "sheet": "docx_table",
        "headers": headers,
        "rows": rows_data[1:] if len(rows_data) > 1 else [],
    }


# ============================================================================
#  XLSX PARSING
# ============================================================================

_XLSX_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def _parse_xlsx(filepath: str) -> Tuple[str, List[Dict[str, str]], List[Dict], Dict[str, str]]:
    """Parse an .xlsx file.

    Returns (full_text, sections, tables, metadata).
    """
    full_text_parts: List[str] = []
    sections: List[Dict[str, str]] = []
    tables: List[Dict] = []
    metadata: Dict[str, str] = {"title": "", "author": "", "created": ""}

    try:
        with zipfile.ZipFile(filepath, "r") as zf:
            # --- Metadata ----------------------------------------------------
            if "docProps/core.xml" in zf.namelist():
                try:
                    core_xml = zf.read("docProps/core.xml")
                    core_root = ET.fromstring(core_xml)
                    dc_ns = "{http://purl.org/dc/elements/1.1/}"
                    cp_ns = "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}"

                    title_el = core_root.find(f"{dc_ns}title")
                    if title_el is not None and title_el.text:
                        metadata["title"] = title_el.text

                    author_el = core_root.find(f"{dc_ns}creator")
                    if author_el is not None and author_el.text:
                        metadata["author"] = author_el.text

                    created_el = core_root.find(f"{cp_ns}created")
                    if created_el is not None and created_el.text:
                        metadata["created"] = created_el.text
                except Exception:
                    pass

            # --- Shared strings table ----------------------------------------
            shared_strings: List[str] = []
            if "xl/sharedStrings.xml" in zf.namelist():
                ss_xml = zf.read("xl/sharedStrings.xml")
                ss_root = ET.fromstring(ss_xml)
                ns = _XLSX_NS
                for si in ss_root.iter(f"{ns}si"):
                    text_parts: List[str] = []
                    for t in si.iter(f"{ns}t"):
                        if t.text:
                            text_parts.append(t.text)
                    shared_strings.append("".join(text_parts))

            # --- Discover sheet names from workbook.xml ----------------------
            sheet_names: List[str] = []
            if "xl/workbook.xml" in zf.namelist():
                try:
                    wb_xml = zf.read("xl/workbook.xml")
                    wb_root = ET.fromstring(wb_xml)
                    wb_ns = _XLSX_NS
                    r_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
                    sheets_el = wb_root.find(f"{wb_ns}sheets")
                    if sheets_el is not None:
                        for sheet_el in sheets_el.iter(f"{wb_ns}sheet"):
                            sheet_names.append(sheet_el.get("name", "Sheet"))
                except Exception:
                    pass

            # --- Read each worksheet -----------------------------------------
            sheet_index = 0
            while True:
                sheet_index += 1
                sheet_path = f"xl/worksheets/sheet{sheet_index}.xml"
                if sheet_path not in zf.namelist():
                    break

                sheet_name = sheet_names[sheet_index - 1] if sheet_index - 1 < len(sheet_names) else f"Sheet{sheet_index}"
                sheet_xml = zf.read(sheet_path)
                sheet_root = ET.fromstring(sheet_xml)
                ns = _XLSX_NS

                rows_data: List[List[str]] = []
                sheet_text: List[str] = []

                sheet_data = sheet_root.find(f"{ns}sheetData")
                if sheet_data is None:
                    continue

                for row_el in sheet_data.iter(f"{ns}row"):
                    row_cells: List[str] = []
                    for cell in row_el.iter(f"{ns}c"):
                        cell_value = _extract_xlsx_cell_value(cell, ns, shared_strings)
                        row_cells.append(cell_value)
                        if cell_value:
                            sheet_text.append(cell_value)
                    rows_data.append(row_cells)

                if rows_data:
                    headers = rows_data[0] if rows_data else []
                    tables.append({
                        "sheet": sheet_name,
                        "headers": headers,
                        "rows": rows_data[1:] if len(rows_data) > 1 else [],
                    })

                    # Build section from sheet content
                    section_content = "\n".join(sheet_text)
                    sections.append({
                        "title": f"Sheet: {sheet_name}",
                        "content": section_content,
                    })
                    full_text_parts.append(section_content)

    except zipfile.BadZipFile:
        raise ValueError(f"Corrupt or invalid XLSX file: {filepath}")

    full_text = "\n".join(full_text_parts)
    return full_text, sections, tables, metadata


def _extract_xlsx_cell_value(cell: ET.Element, ns: str, shared_strings: List[str]) -> str:
    """Extract value from an XLSX <c> cell element."""
    cell_type = cell.get("t", "")
    value_el = cell.find(f"{ns}v")
    inline_el = cell.find(f"{ns}is")  # inline string

    if cell_type == "s" and value_el is not None and value_el.text:
        # Shared string reference
        try:
            idx = int(value_el.text)
            if 0 <= idx < len(shared_strings):
                return shared_strings[idx]
        except (ValueError, IndexError):
            return value_el.text

    elif cell_type == "inlineStr" and inline_el is not None:
        parts: List[str] = []
        for t in inline_el.iter(f"{ns}t"):
            if t.text:
                parts.append(t.text)
        return "".join(parts)

    elif cell_type == "b" and value_el is not None and value_el.text:
        return "TRUE" if value_el.text == "1" else "FALSE"

    elif value_el is not None and value_el.text:
        return value_el.text

    return ""


# ============================================================================
#  DATA POINT EXTRACTION
# ============================================================================

def _split_sentences(text: str) -> List[str]:
    """Split text into sentence-like segments (Chinese + English aware)."""
    # Split on common sentence terminators, keeping the delimiter attached
    parts = re.split(r'(?<=[。！？.!?\n])', text)
    sentences: List[str] = []
    for p in parts:
        p = p.strip()
        if len(p) > 2:
            sentences.append(p)
    return sentences


def _find_surrounding_context(sentences: List[str], match_text: str, window: int = 1) -> str:
    """Find the sentence containing *match_text* and return it with surrounding context."""
    for i, sent in enumerate(sentences):
        if match_text in sent:
            start = max(0, i - window)
            end = min(len(sentences), i + window + 1)
            return " ".join(sentences[start:end])
    # Fallback: return a truncated version of the full text around the match
    idx = -1
    full = " ".join(sentences)
    idx = full.find(match_text)
    if idx >= 0:
        lo = max(0, idx - 80)
        hi = min(len(full), idx + len(match_text) + 80)
        return full[lo:hi].strip()
    return ""


def _try_extract_number(text: str) -> Optional[Any]:
    """Try to pull a numeric value out of a matched string."""
    # Remove common formatting
    cleaned = text.replace(",", "").replace("，", "").replace(" ", "")
    m = _NUMBER_RE.search(cleaned)
    if m:
        num_str = m.group(0)
        try:
            if "." in num_str:
                return float(num_str)
            return int(num_str)
        except ValueError:
            return None
    return None


def extract_data_points(doc_result: dict) -> List[Dict[str, Any]]:
    """From ingested document, extract structured data points.

    Scans text for: statistics (numbers with units/%), comparisons, rankings,
    dates, named entities.

    Returns list of dicts::

        {
            "text": str,            # the data point as stated
            "type": "statistic"|"comparison"|"ranking"|"date"|"named_entity",
            "value": str|float,     # extracted numeric value if applicable
            "context": str,         # surrounding sentence for context
            "section": str,         # which section it came from
            "authority_tag": "[USER-DOC]"
        }
    """
    data_points: List[Dict[str, Any]] = []
    seen_texts: set = set()  # deduplicate

    def _add(text: str, dp_type: str, value: Any, context: str, section: str) -> None:
        text = text.strip()
        if not text or text in seen_texts:
            return
        # Reject very short matches that are likely noise
        if len(text) < 3:
            return
        seen_texts.add(text)
        data_points.append({
            "text": text,
            "type": dp_type,
            "value": value,
            "context": context,
            "section": section,
            "authority_tag": AUTHORITY_TAG,
        })

    # Iterate over sections
    all_sections = doc_result.get("sections", [])

    # If no sections, use the full text as a single section
    if not all_sections:
        all_text = " ".join(s.get("content", "") for s in doc_result.get("sections", []))
        if not all_text:
            # Try to build from raw text (PDF fallback)
            all_text = doc_result.get("_raw_text", "")
        all_sections = [{"title": "", "content": all_text}]

    for section in all_sections:
        section_title = section.get("title", "")
        content = section.get("content", "")
        if not content:
            continue

        sentences = _split_sentences(content)

        # --- Statistics ---
        for pattern, sub_type in _COMPILED_STAT:
            for m in pattern.finditer(content):
                matched = m.group(0) if m.lastindex is None else m.group(1) if m.lastindex >= 1 else m.group(0)
                value = _try_extract_number(matched)
                ctx = _find_surrounding_context(sentences, matched)
                _add(matched, "statistic", value, ctx, section_title)

        # --- Comparisons ---
        for pattern in _COMPILED_COMPARISON:
            for m in pattern.finditer(content):
                matched = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
                matched = matched.strip()
                ctx = _find_surrounding_context(sentences, matched)
                _add(matched, "comparison", None, ctx, section_title)

        # --- Rankings ---
        for pattern in _COMPILED_RANKING:
            for m in pattern.finditer(content):
                matched = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
                matched = matched.strip()
                value = _try_extract_number(matched)
                ctx = _find_surrounding_context(sentences, matched)
                _add(matched, "ranking", value, ctx, section_title)

        # --- Dates ---
        for pattern in _COMPILED_DATE:
            for m in pattern.finditer(content):
                matched = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
                matched = matched.strip()
                ctx = _find_surrounding_context(sentences, matched)
                _add(matched, "date", None, ctx, section_title)

        # --- Named entities ---
        for pattern in _COMPILED_ENTITY:
            for m in pattern.finditer(content):
                matched = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
                matched = matched.strip()
                ctx = _find_surrounding_context(sentences, matched)
                _add(matched, "named_entity", None, ctx, section_title)

    # Also scan table data for data points
    for table in doc_result.get("tables", []):
        sheet_name = table.get("sheet", "")
        headers = table.get("headers", [])
        for row in table.get("rows", []):
            row_text = " | ".join(str(c) for c in row if c)
            if not row_text.strip():
                continue
            sentences = _split_sentences(row_text)
            for pattern, sub_type in _COMPILED_STAT:
                for m in pattern.finditer(row_text):
                    matched = m.group(0) if m.lastindex is None else m.group(1) if m.lastindex >= 1 else m.group(0)
                    value = _try_extract_number(matched)
                    _add(matched, "statistic", value, row_text, f"Table:{sheet_name}")

    return data_points


# ============================================================================
#  MAIN ENTRY POINTS
# ============================================================================

def ingest_document(filepath: str) -> Dict[str, Any]:
    """Main entry point.  Auto-detects format from extension.

    Returns::

        {
            "filepath": str,
            "format": "pdf"|"docx"|"xlsx",
            "filename": str,
            "page_or_sheet_count": int,
            "sections": [{"title": str, "content": str}],
            "tables": [{"sheet": str, "headers": [...], "rows": [[...]]}],
            "metadata": {"title": str, "author": str, "created": str},
            "stats": {"total_chars": int, "total_words": int, "tables_found": int}
        }
    """
    ext = os.path.splitext(filepath)[1].lower()
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format '{ext}'. Supported: {', '.join(sorted(SUPPORTED_FORMATS))}"
        )

    filepath = os.path.abspath(filepath)

    if not os.path.isfile(filepath):
        raise FileNotFoundError(f"Document not found: {filepath}")

    filename = os.path.basename(filepath)
    result: Dict[str, Any] = {
        "filepath": filepath,
        "format": ext.lstrip("."),
        "filename": filename,
        "page_or_sheet_count": 0,
        "sections": [],
        "tables": [],
        "metadata": {"title": "", "author": "", "created": ""},
        "stats": {"total_chars": 0, "total_words": 0, "tables_found": 0},
    }

    try:
        if ext == ".pdf":
            with open(filepath, "rb") as f:
                raw = f.read()
            if not raw:
                result["stats"] = {"total_chars": 0, "total_words": 0, "tables_found": 0}
                return result

            text, page_count = _extract_pdf_text(raw)
            metadata = _extract_pdf_metadata(raw)

            # Use filename (without ext) as title fallback
            if not metadata.get("title"):
                metadata["title"] = os.path.splitext(filename)[0]

            result["page_or_sheet_count"] = page_count
            result["metadata"] = metadata
            result["_raw_text"] = text

            # Split text into rough sections (paragraphs)
            paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
            if paragraphs:
                # Group into sections of reasonable size
                section_size = max(1, len(paragraphs) // 10)
                for i in range(0, len(paragraphs), section_size):
                    chunk = paragraphs[i:i + section_size]
                    result["sections"].append({
                        "title": f"Section {i // section_size + 1}",
                        "content": "\n".join(chunk),
                    })
            elif text.strip():
                result["sections"].append({
                    "title": "Full Text",
                    "content": text,
                })

        elif ext == ".docx":
            text, sections, tables, metadata = _parse_docx(filepath)
            if not metadata.get("title"):
                metadata["title"] = os.path.splitext(filename)[0]

            # Count pages approximately (by section breaks or word count heuristic)
            word_count = len(text.split())
            approx_pages = max(1, word_count // 300) if word_count > 0 else 1

            result["page_or_sheet_count"] = approx_pages
            result["sections"] = sections
            result["tables"] = tables
            result["metadata"] = metadata
            result["_raw_text"] = text

        elif ext == ".xlsx":
            text, sections, tables, metadata = _parse_xlsx(filepath)
            if not metadata.get("title"):
                metadata["title"] = os.path.splitext(filename)[0]

            sheet_count = len(tables)
            result["page_or_sheet_count"] = max(sheet_count, 1)
            result["sections"] = sections
            result["tables"] = tables
            result["metadata"] = metadata
            result["_raw_text"] = text

    except (zipfile.BadZipFile, ET.ParseError) as exc:
        result["metadata"]["title"] = os.path.splitext(filename)[0]
        result["_error"] = f"Parse error: {exc}"
        return result
    except Exception as exc:
        result["_error"] = f"Unexpected error during ingestion: {exc}"
        result["metadata"]["title"] = os.path.splitext(filename)[0]
        return result

    # Compute stats
    full_text = result.get("_raw_text", "")
    if not full_text:
        full_text = "\n".join(s.get("content", "") for s in result["sections"])

    total_chars = len(full_text)
    # Word count: split on whitespace for English, count Chinese chars as individual words
    english_words = len(re.findall(r"[A-Za-z]+", full_text))
    chinese_chars = len(re.findall(r"[\u4e00-\u9fff]", full_text))
    total_words = english_words + chinese_chars

    result["stats"] = {
        "total_chars": total_chars,
        "total_words": total_words,
        "tables_found": len(result["tables"]),
    }

    # Remove internal _raw_text from final output (keep for extraction use)
    # Note: _raw_text is kept internally for extract_data_points but stripped in output formatting

    return result


def ingest_batch(filepaths: List[str]) -> Dict[str, Any]:
    """Process multiple documents.

    Returns::

        {
            "documents": [ingest_document results],
            "data_points": [all extracted data points across all docs],
            "summary": {
                "total_documents": int,
                "total_data_points": int,
                "by_type": {"statistic": n, "comparison": n, ...},
                "total_chars": int
            }
        }
    """
    documents: List[Dict[str, Any]] = []
    all_data_points: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []

    for fp in filepaths:
        try:
            doc = ingest_document(fp)
            if "_error" in doc:
                errors.append({"filepath": fp, "error": doc["_error"]})
            documents.append(doc)

            points = extract_data_points(doc)
            # Tag each point with source filename
            for pt in points:
                pt["source_file"] = doc.get("filename", fp)
            all_data_points.extend(points)

        except (FileNotFoundError, ValueError) as exc:
            errors.append({"filepath": fp, "error": str(exc)})
        except Exception as exc:
            errors.append({"filepath": fp, "error": f"Unexpected: {exc}"})

    # Build type counts
    by_type: Dict[str, int] = {}
    for pt in all_data_points:
        t = pt.get("type", "unknown")
        by_type[t] = by_type.get(t, 0) + 1

    total_chars = sum(d.get("stats", {}).get("total_chars", 0) for d in documents)

    summary = {
        "total_documents": len(documents),
        "total_data_points": len(all_data_points),
        "by_type": by_type,
        "total_chars": total_chars,
        "errors": errors if errors else [],
    }

    return {
        "documents": documents,
        "data_points": all_data_points,
        "summary": summary,
    }


# ============================================================================
#  OUTPUT FORMATTING
# ============================================================================

def _clean_for_output(obj: Any) -> Any:
    """Remove internal keys (prefixed with _) for clean JSON/text output."""
    if isinstance(obj, dict):
        return {
            k: _clean_for_output(v)
            for k, v in obj.items()
            if not k.startswith("_")
        }
    elif isinstance(obj, list):
        return [_clean_for_output(item) for item in obj]
    return obj


def _format_ingest_human(doc: Dict[str, Any]) -> str:
    """Format ingest_document result as human-readable text."""
    lines: List[str] = []
    lines.append("=" * 60)
    lines.append(f"  Document Ingestion Report")
    lines.append("=" * 60)
    lines.append(f"  File       : {doc.get('filename', '?')}")
    lines.append(f"  Format     : {doc.get('format', '?').upper()}")
    lines.append(f"  Path       : {doc.get('filepath', '?')}")
    lines.append("")

    meta = doc.get("metadata", {})
    lines.append(f"  Title      : {meta.get('title', '-')}")
    lines.append(f"  Author     : {meta.get('author', '-')}")
    lines.append(f"  Created    : {meta.get('created', '-')}")
    lines.append("")

    fmt = doc.get("format", "")
    if fmt == "pdf":
        lines.append(f"  Pages      : {doc.get('page_or_sheet_count', '?')}")
    elif fmt == "xlsx":
        lines.append(f"  Sheets     : {doc.get('page_or_sheet_count', '?')}")
    else:
        lines.append(f"  Est. Pages : {doc.get('page_or_sheet_count', '?')}")

    stats = doc.get("stats", {})
    lines.append(f"  Characters : {stats.get('total_chars', 0):,}")
    lines.append(f"  Words      : {stats.get('total_words', 0):,}")
    lines.append(f"  Tables     : {stats.get('tables_found', 0)}")
    lines.append("")

    sections = doc.get("sections", [])
    if sections:
        lines.append("-" * 60)
        lines.append(f"  Sections ({len(sections)}):")
        for i, sec in enumerate(sections, 1):
            title = sec.get("title", f"Section {i}")
            content = sec.get("content", "")
            preview = content[:120].replace("\n", " ")
            if len(content) > 120:
                preview += "..."
            lines.append(f"    {i}. {title}")
            lines.append(f"       {preview}")
        lines.append("")

    tables = doc.get("tables", [])
    if tables:
        lines.append("-" * 60)
        lines.append(f"  Tables ({len(tables)}):")
        for i, tbl in enumerate(tables, 1):
            sheet = tbl.get("sheet", "?")
            headers = tbl.get("headers", [])
            nrows = len(tbl.get("rows", []))
            lines.append(f"    {i}. [{sheet}] {len(headers)} cols x {nrows} rows")
            if headers:
                h_preview = ", ".join(str(h) for h in headers[:6])
                if len(headers) > 6:
                    h_preview += f" ... (+{len(headers) - 6})"
                lines.append(f"       Headers: {h_preview}")
        lines.append("")

    if "_error" in doc:
        lines.append(f"  WARNING: {doc['_error']}")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)


def _format_extract_human(points: List[Dict[str, Any]], doc: Dict[str, Any]) -> str:
    """Format extract_data_points result as human-readable text."""
    lines: List[str] = []
    lines.append("=" * 60)
    lines.append(f"  Data Point Extraction Report")
    lines.append(f"  Source: {doc.get('filename', '?')}")
    lines.append("=" * 60)
    lines.append(f"  Total data points found: {len(points)}")
    lines.append("")

    # Group by type
    by_type: Dict[str, List[Dict]] = {}
    for pt in points:
        t = pt.get("type", "unknown")
        by_type.setdefault(t, []).append(pt)

    type_labels = {
        "statistic": "Statistics",
        "comparison": "Comparisons",
        "ranking": "Rankings",
        "date": "Dates",
        "named_entity": "Named Entities",
    }

    for dp_type in ["statistic", "comparison", "ranking", "date", "named_entity"]:
        group = by_type.get(dp_type, [])
        if not group:
            continue
        label = type_labels.get(dp_type, dp_type)
        lines.append(f"  --- {label} ({len(group)}) ---")
        for i, pt in enumerate(group, 1):
            text = pt.get("text", "")
            value = pt.get("value")
            section = pt.get("section", "")
            context = pt.get("context", "")
            lines.append(f"    {i}. {text}")
            if value is not None:
                lines.append(f"       Value: {value}")
            if section:
                lines.append(f"       Section: {section}")
            if context and context != text:
                ctx_preview = context[:100].replace("\n", " ")
                if len(context) > 100:
                    ctx_preview += "..."
                lines.append(f"       Context: {ctx_preview}")
            lines.append(f"       Authority: {AUTHORITY_TAG}")
        lines.append("")

    lines.append("=" * 60)
    return "\n".join(lines)


def _format_batch_human(batch: Dict[str, Any]) -> str:
    """Format batch result as human-readable text."""
    lines: List[str] = []
    summary = batch.get("summary", {})

    lines.append("=" * 60)
    lines.append("  Batch Ingestion Summary")
    lines.append("=" * 60)
    lines.append(f"  Documents processed : {summary.get('total_documents', 0)}")
    lines.append(f"  Total data points   : {summary.get('total_data_points', 0)}")
    lines.append(f"  Total characters    : {summary.get('total_chars', 0):,}")
    lines.append("")

    by_type = summary.get("by_type", {})
    if by_type:
        lines.append("  Data points by type:")
        type_labels = {
            "statistic": "Statistics",
            "comparison": "Comparisons",
            "ranking": "Rankings",
            "date": "Dates",
            "named_entity": "Named Entities",
        }
        for t, count in sorted(by_type.items()):
            label = type_labels.get(t, t)
            lines.append(f"    {label:20s}: {count}")
        lines.append("")

    errors = summary.get("errors", [])
    if errors:
        lines.append("  Errors:")
        for err in errors:
            lines.append(f"    - {err.get('filepath', '?')}: {err.get('error', '?')}")
        lines.append("")

    lines.append("-" * 60)
    lines.append("  Per-document details:")
    lines.append("-" * 60)

    for doc in batch.get("documents", []):
        lines.append("")
        lines.append(f"  {doc.get('filename', '?')}  [{doc.get('format', '?').upper()}]")
        stats = doc.get("stats", {})
        lines.append(f"    Chars: {stats.get('total_chars', 0):,}  |  Words: {stats.get('total_words', 0):,}  |  Tables: {stats.get('tables_found', 0)}")
        if "_error" in doc:
            lines.append(f"    WARNING: {doc['_error']}")

    lines.append("")
    lines.append("=" * 60)
    return "\n".join(lines)


# ============================================================================
#  CLI
# ============================================================================

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="document_ingester",
        description="DeepScout document ingestion -- parse PDF/DOCX/XLSX and extract [USER-DOC] data points.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # ingest sub-command
    p_ingest = subparsers.add_parser("ingest", help="Ingest a single document")
    p_ingest.add_argument("filepath", help="Path to the document file")
    p_ingest.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    p_ingest.add_argument("-o", "--output", help="Write output to file")

    # extract sub-command
    p_extract = subparsers.add_parser("extract", help="Extract data points from a document")
    p_extract.add_argument("filepath", help="Path to the document file")
    p_extract.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    p_extract.add_argument("-o", "--output", help="Write output to file")

    # batch sub-command
    p_batch = subparsers.add_parser("batch", help="Process multiple documents")
    p_batch.add_argument("filepaths", nargs="+", help="Paths to document files")
    p_batch.add_argument("--json", action="store_true", dest="as_json", help="Output as JSON")
    p_batch.add_argument("-o", "--output", help="Write output to file")

    return parser


def _write_output(text: str, output_path: Optional[str]) -> None:
    """Write output text to file or stdout."""
    if output_path:
        output_path = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Output written to: {output_path}", file=sys.stderr)
    else:
        print(text)


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    try:
        if args.command == "ingest":
            doc = ingest_document(args.filepath)
            if args.as_json:
                output = json.dumps(_clean_for_output(doc), ensure_ascii=False, indent=2)
            else:
                output = _format_ingest_human(doc)
            _write_output(output, getattr(args, "output", None))

        elif args.command == "extract":
            doc = ingest_document(args.filepath)
            points = extract_data_points(doc)
            if args.as_json:
                output = json.dumps(_clean_for_output(points), ensure_ascii=False, indent=2)
            else:
                output = _format_extract_human(points, doc)
            _write_output(output, getattr(args, "output", None))

        elif args.command == "batch":
            batch = ingest_batch(args.filepaths)
            if args.as_json:
                output = json.dumps(_clean_for_output(batch), ensure_ascii=False, indent=2)
            else:
                output = _format_batch_human(batch)
            _write_output(output, getattr(args, "output", None))

    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 99

    return 0


if __name__ == "__main__":
    sys.exit(main())
