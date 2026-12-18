import { useEffect, useState } from "react";
import api from "../api/client";

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/analytics/summary")
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">Loading analytics...</div>;
  }

  if (!data) {
    return <div className="p-8 text-sm text-rose-600">Failed to load analytics.</div>;
  }

  const kpis = [
    { label: "Total Tickets", value: data.total_tickets },
    { label: "Open", value: data.open_tickets },
    { label: "Urgent", value: data.urgent_tickets },
    { label: "Resolved", value: data.resolved_tickets },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Tenant Analytics</h1>
          <p className="text-sm text-slate-600 mt-0.5">
            Real-time support metrics (Redis-cached for 60s)
          </p>
        </div>
        <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 border border-slate-200">
          {data.cached ? "Served from Redis Cache" : "Fresh from PostgreSQL"}
        </span>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map((kpi) => (
          <div
            key={kpi.label}
            className="bg-white p-5 rounded-xl border border-slate-200"
          >
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
              {kpi.label}
            </p>
            <p className="text-3xl font-bold text-slate-900 mt-2">{kpi.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-3">
          <h2 className="text-base font-semibold text-slate-900">By Category</h2>
          <div className="space-y-2">
            {Object.entries(data.by_category).map(([cat, count]) => (
              <div key={cat} className="flex items-center justify-between text-sm">
                <span className="text-slate-700">{cat}</span>
                <span className="font-semibold text-slate-900">{count}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-3">
          <h2 className="text-base font-semibold text-slate-900">By Priority</h2>
          <div className="space-y-2">
            {Object.entries(data.by_priority).map(([pri, count]) => (
              <div key={pri} className="flex items-center justify-between text-sm">
                <span className="text-slate-700">{pri}</span>
                <span className="font-semibold text-slate-900">{count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
