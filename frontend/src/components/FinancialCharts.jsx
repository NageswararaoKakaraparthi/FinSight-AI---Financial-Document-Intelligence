import React from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { BarChart3 } from "lucide-react";
import { formatCurrencyMillions } from "../utils/format";

function ChartEmptyState({ title, subtitle }) {
  return (
    <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-6 text-center">
      <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-full bg-slate-100 text-slate-400">
        <BarChart3 className="h-5 w-5" />
      </div>
      <p className="text-sm font-medium text-slate-700">{title}</p>
      <p className="mt-1 max-w-xs text-xs text-slate-500">{subtitle}</p>
    </div>
  );
}

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const sourceDocs = payload[0]?.payload?.source_documents || [];
  return (
    <div className="max-w-xs rounded-xl border border-slate-200 bg-white p-3 shadow-lg">
      <p className="mb-1.5 text-xs font-semibold text-navy-900">Fiscal Period: {label}</p>
      <div className="space-y-1">
        {payload.map((entry) => (
          <div key={entry.dataKey} className="flex items-center justify-between gap-4 text-xs">
            <span className="flex items-center gap-1.5 text-slate-600">
              <span
                className="h-2 w-2 rounded-full"
                style={{ backgroundColor: entry.color }}
              />
              {entry.name}
            </span>
            <span className="font-semibold tabular-nums text-navy-900">
              {formatCurrencyMillions(entry.value)}
            </span>
          </div>
        ))}
      </div>
      {sourceDocs.length > 0 && (
        <p className="mt-2 border-t border-slate-100 pt-1.5 text-[10px] text-slate-400">
          Source: {sourceDocs.join(", ")}
        </p>
      )}
    </div>
  );
}

export default function FinancialCharts({ analytics }) {
  const revenueData = analytics?.revenue_trends || [];
  const profitData = analytics?.net_profit_comparison || [];
  const balanceData = analytics?.assets_vs_liabilities || [];
  const cashFlowData = analytics?.cash_flow_analysis || [];

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
      {/* 1. Revenue Trends */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">Revenue Trends</h3>
            <p className="text-xs text-slate-500">
              Extracted revenue figures normalized to USD Millions
            </p>
          </div>
          <span className="rounded-full bg-brand-50 px-2.5 py-1 text-[11px] font-medium text-brand-700">
            Document Verified
          </span>
        </div>
        {revenueData.length === 0 ? (
          <ChartEmptyState
            title="No revenue figures extracted yet"
            subtitle="Upload an Income Statement or Annual Report PDF containing revenue rows to populate this chart."
          />
        ) : (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={revenueData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="revGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563EB" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#2563EB" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#475569" }}
                  tickFormatter={(v) => `$${v >= 1000 ? `${(v / 1000).toFixed(1)}B` : `${v}M`}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <Area
                  type="monotone"
                  dataKey="revenue"
                  name="Total Revenue"
                  stroke="#2563EB"
                  strokeWidth={2.5}
                  fill="url(#revGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 2. Net Profit Comparison */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">Revenue vs. Net Profit Comparison</h3>
            <p className="text-xs text-slate-500">
              Year-over-year profitability extracted from financial statements
            </p>
          </div>
          <span className="rounded-full bg-brand-50 px-2.5 py-1 text-[11px] font-medium text-brand-700">
            Document Verified
          </span>
        </div>
        {profitData.length === 0 ? (
          <ChartEmptyState
            title="No net profit data extracted yet"
            subtitle="Upload financial statements with Net Income or Net Profit rows to compare periods."
          />
        ) : (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={profitData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#475569" }}
                  tickFormatter={(v) => `$${v >= 1000 ? `${(v / 1000).toFixed(1)}B` : `${v}M`}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="revenue" name="Revenue" fill="#1E3A8A" radius={[6, 6, 0, 0]} />
                <Bar dataKey="net_profit" name="Net Profit" fill="#3B82F6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 3. Assets vs Liabilities */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">Assets vs. Liabilities</h3>
            <p className="text-xs text-slate-500">
              Balance sheet position extracted across reported fiscal years
            </p>
          </div>
          <span className="rounded-full bg-brand-50 px-2.5 py-1 text-[11px] font-medium text-brand-700">
            Document Verified
          </span>
        </div>
        {balanceData.length === 0 ? (
          <ChartEmptyState
            title="No balance sheet figures extracted yet"
            subtitle="Upload a Balance Sheet or Annual Report containing Total Assets and Total Liabilities."
          />
        ) : (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={balanceData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#475569" }}
                  tickFormatter={(v) => `$${v >= 1000 ? `${(v / 1000).toFixed(1)}B` : `${v}M`}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="total_assets" name="Total Assets" fill="#0F172A" radius={[6, 6, 0, 0]} />
                <Bar
                  dataKey="total_liabilities"
                  name="Total Liabilities"
                  fill="#64748B"
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      {/* 4. Cash Flow Analysis */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="mb-4 flex items-start justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">Cash Flow Analysis</h3>
            <p className="text-xs text-slate-500">
              Operating, investing, financing, and free cash flow figures
            </p>
          </div>
          <span className="rounded-full bg-brand-50 px-2.5 py-1 text-[11px] font-medium text-brand-700">
            Document Verified
          </span>
        </div>
        {cashFlowData.length === 0 ? (
          <ChartEmptyState
            title="No cash flow metrics extracted yet"
            subtitle="Upload a Cash Flow Statement or Annual Report to visualize cash flow components."
          />
        ) : (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={cashFlowData} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="period" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis
                  tick={{ fontSize: 11, fill: "#475569" }}
                  tickFormatter={(v) => `$${v >= 1000 ? `${(v / 1000).toFixed(1)}B` : `${v}M`}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar
                  dataKey="operating_cash_flow"
                  name="Operating CF"
                  fill="#2563EB"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="investing_cash_flow"
                  name="Investing CF"
                  fill="#0EA5E9"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="financing_cash_flow"
                  name="Financing CF"
                  fill="#6366F1"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="free_cash_flow"
                  name="Free Cash Flow"
                  fill="#10B981"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}
