from collections import defaultdict

from app.models.schemas import (
    AnalyticsResponse,
    AssetsLiabilitiesPoint,
    CashFlowPoint,
    ProcessingStatusSummary,
    RevenueProfitPoint,
)
from app.services.storage import store


def compute_analytics() -> AnalyticsResponse:
    docs = store.list_documents()
    metrics = store.list_metrics()
    total_questions = store.get_total_questions_asked()

    status_summary = ProcessingStatusSummary(
        indexed=sum(1 for d in docs if d.status == "indexed"),
        processing=sum(1 for d in docs if d.status == "processing"),
        failed=sum(1 for d in docs if d.status == "failed"),
    )
    total_chunks = sum(d.chunk_count for d in docs if d.status == "indexed")

    # Aggregate extracted financial metrics by period — strictly derived from uploaded PDFs
    by_period: dict[str, dict[str, float]] = defaultdict(dict)
    sources_by_period: dict[str, set[str]] = defaultdict(set)

    for m in metrics:
        # Keep the first verified value per (period, metric_key) or prefer non-zero
        if m.metric_key not in by_period[m.period]:
            by_period[m.period][m.metric_key] = m.value
        sources_by_period[m.period].add(f"{m.document_name} (p.{m.page_number})")

    sorted_periods = sorted(by_period.keys())

    revenue_profit_series: list[RevenueProfitPoint] = []
    assets_liabilities_series: list[AssetsLiabilitiesPoint] = []
    cash_flow_series: list[CashFlowPoint] = []

    for period in sorted_periods:
        vals = by_period[period]
        srcs = sorted(sources_by_period[period])

        if "revenue" in vals or "net_profit" in vals:
            revenue_profit_series.append(
                RevenueProfitPoint(
                    period=period,
                    revenue=vals.get("revenue"),
                    net_profit=vals.get("net_profit"),
                    source_documents=srcs,
                )
            )

        if "total_assets" in vals or "total_liabilities" in vals:
            assets_liabilities_series.append(
                AssetsLiabilitiesPoint(
                    period=period,
                    total_assets=vals.get("total_assets"),
                    total_liabilities=vals.get("total_liabilities"),
                    source_documents=srcs,
                )
            )

        if any(
            k in vals
            for k in (
                "operating_cash_flow",
                "investing_cash_flow",
                "financing_cash_flow",
                "free_cash_flow",
            )
        ):
            cash_flow_series.append(
                CashFlowPoint(
                    period=period,
                    operating_cash_flow=vals.get("operating_cash_flow"),
                    investing_cash_flow=vals.get("investing_cash_flow"),
                    financing_cash_flow=vals.get("financing_cash_flow"),
                    free_cash_flow=vals.get("free_cash_flow"),
                    source_documents=srcs,
                )
            )

    return AnalyticsResponse(
        total_documents=len(docs),
        total_chunks=total_chunks,
        total_questions_asked=total_questions,
        processing_status=status_summary,
        revenue_trends=[p for p in revenue_profit_series if p.revenue is not None],
        net_profit_comparison=[p for p in revenue_profit_series if p.net_profit is not None or p.revenue is not None],
        assets_vs_liabilities=assets_liabilities_series,
        cash_flow_analysis=cash_flow_series,
        extracted_metrics=metrics,
        has_financial_metrics=len(metrics) > 0,
    )
