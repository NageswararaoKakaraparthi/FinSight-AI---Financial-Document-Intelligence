"""
Generate realistic multi-page sample financial PDFs in sample_documents/ for testing and demonstration.
Includes:
- Annual Report
- Income Statement
- Balance Sheet
- Cash Flow Statement
- Equity Research Report

Run: python generate_samples.py
"""
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors

OUT_DIR = Path(__file__).resolve().parent


def _build_pdf(filename: str, pages_content: list[list]) -> Path:
    path = OUT_DIR / filename
    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    story = []
    for idx, elements in enumerate(pages_content):
        story.extend(elements)
        if idx < len(pages_content) - 1:
            story.append(PageBreak())
    doc.build(story)
    return path


def _table_style():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B132B")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ])


def _styles():
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=10, textColor=colors.HexColor("#0B132B"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12, spaceAfter=6, textColor=colors.HexColor("#1D4ED8"))
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=8)
    return h1, h2, body


def generate_annual_report() -> Path:
    h1, h2, body = _styles()
    ts = _table_style()

    page1 = [
        Paragraph("AURORA CLOUD TECHNOLOGIES INC.", h1),
        Paragraph("2025 Annual Financial Report (Fiscal Years Ended December 31, 2025 & 2024)", h2),
        Paragraph(
            "Management Discussion & Analysis (MD&A): Aurora Cloud Technologies delivered strong "
            "enterprise cloud adoption in FY2025, driven by multi-year AI infrastructure contracts "
            "and disciplined operating leverage. Total revenue reached $4,820.0 million in 2025, "
            "representing 19.6% year-over-year revenue growth compared to $4,030.0 million in 2024.",
            body,
        ),
        Paragraph(
            "Operating margin expanded by 240 basis points to 21.8% as data-center automation "
            "reduced unit compute costs. Net profit rose 28.4% from $642.0 million in 2024 to "
            "$824.5 million in 2025. Research and development investment totaled $695.0 million "
            "(14.4% of revenue) to expand our sovereign enterprise AI platform.",
            body,
        ),
    ]

    income_data = [
        ["Consolidated Income Statement ($ in Millions)", "2025", "2024", "2023"],
        ["Total Revenue", "$4,820.0", "$4,030.0", "$3,390.0"],
        ["Cost of Revenue", "$1,687.0", "$1,491.0", "$1,322.0"],
        ["Gross Profit", "$3,133.0", "$2,539.0", "$2,068.0"],
        ["Operating Expenses", "$2,082.0", "$1,757.0", "$1,510.0"],
        ["Operating Income", "$1,051.0", "$782.0", "$558.0"],
        ["Net Profit", "$824.5", "$642.0", "$448.0"],
    ]
    t_inc = Table(income_data, colWidths=[2.8 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch])
    t_inc.setStyle(ts)

    page2 = [
        Paragraph("CONSOLIDATED STATEMENTS OF OPERATIONS", h1),
        Paragraph("All dollar figures in millions unless otherwise stated (in millions).", body),
        Spacer(1, 6),
        t_inc,
        Spacer(1, 12),
        Paragraph(
            "Key Revenue Drivers: Cloud Infrastructure subscriptions grew 24% YoY to $3,140.0M, "
            "while Managed Security & Compliance Services grew 12% YoY to $1,680.0M.",
            body,
        ),
    ]

    bs_data = [
        ["Consolidated Balance Sheet ($ in Millions)", "2025", "2024"],
        ["Cash and Cash Equivalents", "$1,410.0", "$1,095.0"],
        ["Accounts Receivable, Net", "$765.0", "$640.0"],
        ["Property, Equipment & Data Centers", "$2,980.0", "$2,410.0"],
        ["Total Assets", "$6,450.0", "$5,320.0"],
        ["Accounts Payable & Accrued Liabilities", "$610.0", "$535.0"],
        ["Long-Term Debt", "$1,480.0", "$1,620.0"],
        ["Deferred Revenue", "$495.0", "$415.0"],
        ["Total Liabilities", "$2,790.0", "$2,740.0"],
        ["Total Shareholders' Equity", "$3,660.0", "$2,580.0"],
    ]
    t_bs = Table(bs_data, colWidths=[3.4 * inch, 1.65 * inch, 1.65 * inch])
    t_bs.setStyle(ts)

    page3 = [
        Paragraph("BALANCE SHEET & MAJOR LIABILITIES OVERVIEW", h1),
        Paragraph("All dollar figures in millions (in millions).", body),
        Spacer(1, 6),
        t_bs,
        Spacer(1, 12),
        Paragraph(
            "Liabilities Breakdown: Major liabilities consist primarily of $1,480.0 million in "
            "long-term senior notes (maturing 2028-2031 at a weighted average fixed coupon of 4.1%), "
            "$610.0 million in accounts payable and accrued vendor obligations, and $495.0 million "
            "in current deferred revenue from upfront annual enterprise contracts.",
            body,
        ),
    ]

    cf_data = [
        ["Consolidated Cash Flow Statement ($ in Millions)", "2025", "2024"],
        ["Operating Cash Flow", "$1,285.0", "$990.0"],
        ["Investing Cash Flow", "($640.0)", "($510.0)"],
        ["Financing Cash Flow", "($330.0)", "($245.0)"],
        ["Free Cash Flow", "$695.0", "$515.0"],
    ]
    t_cf = Table(cf_data, colWidths=[3.4 * inch, 1.65 * inch, 1.65 * inch])
    t_cf.setStyle(ts)

    page4 = [
        Paragraph("CASH FLOW POSITION & FINANCIAL RISK FACTORS", h1),
        Paragraph("All dollar figures in millions (in millions).", body),
        Spacer(1, 6),
        t_cf,
        Spacer(1, 12),
        Paragraph(
            "Cash Flow Position: Operating cash flow strengthened to $1,285.0 million in 2025 "
            "(up 29.8% from $990.0 million in 2024), comfortably funding $590.0 million in data-center "
            "capital expenditures and yielding $695.0 million in Free Cash Flow. Investing cash outflows "
            "were ($640.0) million due to GPU cluster expansion, and financing cash outflows were "
            "($330.0) million reflecting $140.0 million of debt repayment and $190.0 million of share repurchases.",
            body,
        ),
        Paragraph(
            "Major Financial Risks: (1) Foreign exchange volatility across EMEA and APAC contracts "
            "representing 34% of revenue; (2) Customer concentration risk where the top 10 enterprise "
            "accounts represent 22% of annual recurring revenue; (3) Hardware supply-chain lead times "
            "and power-grid capacity constraints for new data centers; (4) Refinancing and interest-rate "
            "exposure on $1,480.0 million of senior debt upon maturity in 2028.",
            body,
        ),
    ]

    return _build_pdf("Aurora_Cloud_2025_Annual_Report.pdf", [page1, page2, page3, page4])


def generate_income_statement() -> Path:
    h1, h2, body = _styles()
    ts = _table_style()

    rows = [
        ["Consolidated Income Statement ($ in Millions)", "2025", "2024", "2023"],
        ["Total Revenue", "$4,820.0", "$4,030.0", "$3,390.0"],
        ["Cost of Revenue", "$1,687.0", "$1,491.0", "$1,322.0"],
        ["Gross Profit", "$3,133.0", "$2,539.0", "$2,068.0"],
        ["Research and Development", "$695.0", "$590.0", "$510.0"],
        ["Sales, General & Administrative", "$1,387.0", "$1,167.0", "$1,000.0"],
        ["Operating Income", "$1,051.0", "$782.0", "$558.0"],
        ["Interest Expense, Net", "$46.0", "$52.0", "$58.0"],
        ["Income Before Taxes", "$1,005.0", "$730.0", "$500.0"],
        ["Provision for Income Taxes", "$180.5", "$88.0", "$52.0"],
        ["Net Profit", "$824.5", "$642.0", "$448.0"],
    ]
    tbl = Table(rows, colWidths=[2.8 * inch, 1.3 * inch, 1.3 * inch, 1.3 * inch])
    tbl.setStyle(ts)

    page1 = [
        Paragraph("AURORA CLOUD TECHNOLOGIES INC.", h1),
        Paragraph("Consolidated Income Statement (FY2023 – FY2025)", h2),
        Paragraph("All dollar figures in millions unless otherwise specified (in millions).", body),
        Spacer(1, 6),
        tbl,
        Spacer(1, 12),
        Paragraph(
            "Income Statement Notes: Gross margin improved from 61.0% in 2023 to 63.0% in 2024 and "
            "65.0% in 2025. Year-over-year total revenue growth was 19.6% in 2025 and 18.9% in 2024. "
            "Diluted earnings per share increased to $4.12 in 2025 compared to $3.18 in 2024.",
            body,
        ),
    ]
    return _build_pdf("Aurora_Cloud_2025_Income_Statement.pdf", [page1])


def generate_balance_sheet() -> Path:
    h1, h2, body = _styles()
    ts = _table_style()

    rows = [
        ["Consolidated Balance Sheet ($ in Millions)", "2025", "2024"],
        ["Cash and Cash Equivalents", "$1,410.0", "$1,095.0"],
        ["Short-Term Marketable Securities", "$380.0", "$310.0"],
        ["Accounts Receivable, Net", "$765.0", "$640.0"],
        ["Prepaid Expenses and Other Current Assets", "$195.0", "$175.0"],
        ["Total Current Assets", "$2,750.0", "$2,220.0"],
        ["Property, Equipment & Data Centers, Net", "$2,980.0", "$2,410.0"],
        ["Goodwill and Intangible Assets", "$720.0", "$690.0"],
        ["Total Assets", "$6,450.0", "$5,320.0"],
        ["Accounts Payable & Accrued Liabilities", "$610.0", "$535.0"],
        ["Current Deferred Revenue", "$495.0", "$415.0"],
        ["Current Portion of Long-Term Debt", "$205.0", "$170.0"],
        ["Long-Term Debt", "$1,480.0", "$1,620.0"],
        ["Total Liabilities", "$2,790.0", "$2,740.0"],
        ["Total Shareholders' Equity", "$3,660.0", "$2,580.0"],
    ]
    tbl = Table(rows, colWidths=[3.5 * inch, 1.6 * inch, 1.6 * inch])
    tbl.setStyle(ts)

    page1 = [
        Paragraph("AURORA CLOUD TECHNOLOGIES INC.", h1),
        Paragraph("Consolidated Balance Sheet (As of December 31, 2025 & 2024)", h2),
        Paragraph("All dollar figures in millions (in millions).", body),
        Spacer(1, 6),
        tbl,
        Spacer(1, 12),
        Paragraph(
            "Balance Sheet Commentary: Total assets increased 21.2% YoY to $6,450.0 million, driven by "
            "data-center infrastructure expansion and strong cash generation. Total liabilities stood "
            "at $2,790.0 million, resulting in a debt-to-equity ratio of 0.46x and a healthy current ratio of 2.10x.",
            body,
        ),
    ]
    return _build_pdf("Aurora_Cloud_2025_Balance_Sheet.pdf", [page1])


def generate_cash_flow_statement() -> Path:
    h1, h2, body = _styles()
    ts = _table_style()

    rows = [
        ["Consolidated Statement of Cash Flows ($ in Millions)", "2025", "2024"],
        ["Net Profit", "$824.5", "$642.0"],
        ["Depreciation & Amortization", "$385.0", "$310.0"],
        ["Stock-Based Compensation", "$145.0", "$120.0"],
        ["Changes in Working Capital", "($69.5)", "($82.0)"],
        ["Operating Cash Flow", "$1,285.0", "$990.0"],
        ["Capital Expenditures (Data Centers)", "($590.0)", "($475.0)"],
        ["Acquisitions & Strategic Investments", "($50.0)", "($35.0)"],
        ["Investing Cash Flow", "($640.0)", "($510.0)"],
        ["Repayment of Long-Term Debt", "($140.0)", "($110.0)"],
        ["Common Stock Repurchases", "($190.0)", "($135.0)"],
        ["Financing Cash Flow", "($330.0)", "($245.0)"],
        ["Net Increase in Cash", "$315.0", "$235.0"],
        ["Free Cash Flow", "$695.0", "$515.0"],
    ]
    tbl = Table(rows, colWidths=[3.5 * inch, 1.6 * inch, 1.6 * inch])
    tbl.setStyle(ts)

    page1 = [
        Paragraph("AURORA CLOUD TECHNOLOGIES INC.", h1),
        Paragraph("Consolidated Statement of Cash Flows (FY2025 & FY2024)", h2),
        Paragraph("All dollar figures in millions (in millions).", body),
        Spacer(1, 6),
        tbl,
        Spacer(1, 12),
        Paragraph(
            "Cash Flow Summary: Operating cash flow rose 29.8% to $1,285.0 million in FY2025. After "
            "funding $590.0 million in capital expenditures for AI compute clusters, Aurora generated "
            "$695.0 million in Free Cash Flow (14.4% FCF margin) while reducing debt by $140.0 million.",
            body,
        ),
    ]
    return _build_pdf("Aurora_Cloud_2025_Cash_Flow_Statement.pdf", [page1])


def generate_research_report() -> Path:
    h1, h2, body = _styles()

    page1 = [
        Paragraph("EQUITY RESEARCH REPORT: AURORA CLOUD TECHNOLOGIES", h1),
        Paragraph("Institutional Coverage Note — Q4 2025 Assessment", h2),
        Paragraph(
            "Investment Thesis: Aurora Cloud Technologies maintains an Overweight rating with a "
            "12-month target price of $148.00 per share, supported by 19.6% annual revenue growth "
            "and 14.4% free cash flow margin in FY2025. Net debt decreased to $70.0 million as cash "
            "reserves reached $1,410.0 million against $1,480.0 million in long-term debt.",
            body,
        ),
        Paragraph(
            "Peer Valuation & Sensitivity: Trading at 24.5x forward EV/EBITDA, Aurora commands a modest "
            "premium over legacy infrastructure peers due to higher recurring cloud margins (65.0% gross margin). "
            "Key downside risks include GPU procurement inflation and tighter European AI compliance audits.",
            body,
        ),
    ]

    return _build_pdf("Aurora_Cloud_Q4_2025_Equity_Research.pdf", [page1])


if __name__ == "__main__":
    generated = [
        generate_annual_report(),
        generate_income_statement(),
        generate_balance_sheet(),
        generate_cash_flow_statement(),
        generate_research_report(),
    ]
    print("Generated sample financial PDFs:")
    for p in generated:
        print(f"- {p}")
