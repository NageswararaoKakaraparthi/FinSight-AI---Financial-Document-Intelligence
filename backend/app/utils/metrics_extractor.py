import re
from typing import Optional

from app.models.schemas import ExtractedMetric
from app.utils.logger import get_logger
from app.utils.pdf_utils import ExtractedPage

logger = get_logger("metrics_extractor")

# Canonical metric definitions: (metric_key, metric_label, regex patterns)
METRIC_PATTERNS: list[tuple[str, str, list[str]]] = [
    (
        "revenue",
        "Total Revenue",
        [
            r"\btotal\s+revenue\b",
            r"\bnet\s+revenue\b",
            r"\brevenue\b",
            r"\bnet\s+sales\b",
            r"\btotal\s+net\s+sales\b",
            r"\boperating\s+revenue\b",
        ],
    ),
    (
        "net_profit",
        "Net Profit / Income",
        [
            r"\bnet\s+profit\b",
            r"\bnet\s+income\b",
            r"\bprofit\s+after\s+tax\b",
            r"\bnet\s+earnings\b",
            r"\bprofit\s+for\s+the\s+year\b",
        ],
    ),
    (
        "total_assets",
        "Total Assets",
        [
            r"\btotal\s+assets\b",
        ],
    ),
    (
        "total_liabilities",
        "Total Liabilities",
        [
            r"\btotal\s+liabilities\b",
        ],
    ),
    (
        "operating_cash_flow",
        "Operating Cash Flow",
        [
            r"\boperating\s+cash\s+flow\b",
            r"\bnet\s+cash\s+(?:provided\s+by|from)\s+operating\s+activities\b",
            r"\bcash\s+flow\s+from\s+operating\s+activities\b",
        ],
    ),
    (
        "investing_cash_flow",
        "Investing Cash Flow",
        [
            r"\binvesting\s+cash\s+flow\b",
            r"\bnet\s+cash\s+(?:used\s+in|provided\s+by|from)\s+investing\s+activities\b",
            r"\bcash\s+flow\s+from\s+investing\s+activities\b",
        ],
    ),
    (
        "financing_cash_flow",
        "Financing Cash Flow",
        [
            r"\bfinancing\s+cash\s+flow\b",
            r"\bnet\s+cash\s+(?:used\s+in|provided\s+by|from)\s+financing\s+activities\b",
            r"\bcash\s+flow\s+from\s+financing\s+activities\b",
        ],
    ),
    (
        "free_cash_flow",
        "Free Cash Flow",
        [
            r"\bfree\s+cash\s+flow\b",
        ],
    ),
]

YEAR_RE = re.compile(r"\b(?:FY\s*)?(20[1-3][0-9])\b", re.IGNORECASE)
# Matches numbers like $142,500.50, (1,240.0), -$450, 48.2B, $1,200M
NUM_RE = re.compile(
    r"(?P<neg>-|\()?\s*\$?\s*(?P<num>\d{1,3}(?:,\d{3})+|\d+)(?P<dec>\.\d+)?\s*(?P<suffix>[BMK]\b|billion|million|thousand)?(?P<close>\))?",
    re.IGNORECASE,
)


def _detect_page_scale(text: str) -> tuple[float, str]:
    """Detect the base scale of numbers on a page, normalized to USD Millions."""
    low = text.lower()
    if "in billions" in low or "($ in billions)" in low or "(in billions" in low:
        return 1000.0, "USD Millions"
    if "in millions" in low or "($ in millions)" in low or "(in millions" in low:
        return 1.0, "USD Millions"
    if "in thousands" in low or "($ in thousands)" in low or "(in thousands" in low:
        return 0.001, "USD Millions"
    return 1.0, "USD Millions"


def _parse_numeric_token(match: re.Match, default_multiplier: float) -> Optional[float]:
    raw_num = match.group("num").replace(",", "")
    dec = match.group("dec") or ""
    try:
        val = float(f"{raw_num}{dec}")
    except ValueError:
        return None

    # Ignore bare 4-digit years like 2024 or 2025 when not paired with currency/decimals/commas
    token_str = match.group(0).strip()
    if (
        1990 <= val <= 2035
        and "." not in token_str
        and "," not in token_str
        and "$" not in token_str
        and not match.group("suffix")
    ):
        return None

    suffix = (match.group("suffix") or "").lower()
    if suffix in ("b", "billion"):
        val *= 1000.0
    elif suffix in ("m", "million"):
        val *= 1.0
    elif suffix in ("k", "thousand"):
        val *= 0.001
    else:
        val *= default_multiplier

    is_negative = bool(match.group("neg") == "-" or (match.group("neg") == "(" and match.group("close") == ")"))
    return -round(val, 2) if is_negative else round(val, 2)


def _find_table_header_years(lines: list[str], line_idx: int) -> list[str]:
    """Look up to 8 lines above a row to identify fiscal year column headers."""
    for offset in range(1, min(9, line_idx + 1)):
        candidate = lines[line_idx - offset]
        years = YEAR_RE.findall(candidate)
        # Filter unique years preserving order
        seen = []
        for y in years:
            if y not in seen:
                seen.append(y)
        if len(seen) >= 1 and len(candidate) < 140:
            # Make sure line looks like a header (contains mostly years/labels, not prose sentences)
            if not candidate.endswith(".") or len(seen) >= 2:
                return seen
    return []


def extract_financial_metrics(
    pages: list[ExtractedPage],
    document_id: str,
    document_name: str,
) -> list[ExtractedMetric]:
    """Extract verifiable financial figures from PDF text with exact page provenance."""
    extracted: dict[tuple[str, str], ExtractedMetric] = {}

    for page in pages:
        scale_mult, unit_label = _detect_page_scale(page.text)
        lines = [ln.strip() for ln in page.text.splitlines() if ln.strip()]

        for idx, line in enumerate(lines):
            low_line = line.lower()
            # Skip obvious prose disclaimers or footnotes
            if low_line.startswith("note ") or low_line.startswith("see note"):
                continue

            for metric_key, metric_label, patterns in METRIC_PATTERNS:
                matched_pat = None
                for pat in patterns:
                    m = re.search(pat, low_line)
                    if m:
                        matched_pat = m
                        break
                if not matched_pat:
                    continue

                # Avoid false positives like "total revenue growth" or "revenue per share"
                after_label = low_line[matched_pat.end():]
                if re.match(r"^\s*(?:growth|margin|percentage|%|per\s+share|ratio|change)\b", after_label):
                    continue
                # Avoid "total assets" matching "return on total assets"
                before_label = low_line[:matched_pat.start()].strip()
                if before_label.endswith(("return on", "percentage of", "% of", "ratio of")):
                    continue

                # Case 1: Year and value explicitly on the same line (e.g. "Total Revenue in 2025: $142,500M")
                inline_years = YEAR_RE.findall(line)
                # Extract numeric matches occurring after the metric label (or anywhere on line)
                search_segment = line[matched_pat.start():]
                num_matches = list(NUM_RE.finditer(search_segment))
                parsed_values: list[float] = []
                for nm in num_matches:
                    parsed = _parse_numeric_token(nm, scale_mult)
                    if parsed is not None:
                        parsed_values.append(parsed)

                if not parsed_values:
                    continue

                header_years = _find_table_header_years(lines, idx)
                years_to_map = inline_years if len(inline_years) == len(parsed_values) else header_years

                if years_to_map and len(years_to_map) >= len(parsed_values):
                    for y, val in zip(years_to_map[: len(parsed_values)], parsed_values):
                        key = (metric_key, y)
                        if key not in extracted:
                            extracted[key] = ExtractedMetric(
                                metric_key=metric_key,
                                metric_label=metric_label,
                                period=y,
                                value=val,
                                unit=unit_label,
                                document_id=document_id,
                                document_name=document_name,
                                page_number=page.page_number,
                                evidence_snippet=line[:220],
                            )
                elif inline_years:
                    y = inline_years[0]
                    key = (metric_key, y)
                    if key not in extracted:
                        extracted[key] = ExtractedMetric(
                            metric_key=metric_key,
                            metric_label=metric_label,
                            period=y,
                            value=parsed_values[0],
                            unit=unit_label,
                            document_id=document_id,
                            document_name=document_name,
                            page_number=page.page_number,
                            evidence_snippet=line[:220],
                        )
                elif header_years:
                    # Pair from right or left depending on column alignment
                    paired = list(zip(header_years, parsed_values))
                    for y, val in paired:
                        key = (metric_key, y)
                        if key not in extracted:
                            extracted[key] = ExtractedMetric(
                                metric_key=metric_key,
                                metric_label=metric_label,
                                period=y,
                                value=val,
                                unit=unit_label,
                                document_id=document_id,
                                document_name=document_name,
                                page_number=page.page_number,
                                evidence_snippet=line[:220],
                            )

    metrics_list = sorted(extracted.values(), key=lambda m: (m.period, m.metric_key))
    logger.info(f"Extracted {len(metrics_list)} structured financial metrics from {document_name}")
    return metrics_list
