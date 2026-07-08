"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Download, AlertTriangle } from "lucide-react";

export default function ReportsPage() {
  const token = "";

  const { data: report } = useQuery({
    queryKey: ["summary-report"],
    queryFn: () => api.getSummaryReport(token),
  });

  const { data: audit } = useQuery({
    queryKey: ["audit-log"],
    queryFn: () => api.getAuditLog(token),
  });

  const buckets = report?.expiry_buckets ?? {};

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <h1 className="text-xl font-bold text-blue-600">CertGuard</h1>
      </header>

      <main className="max-w-5xl mx-auto px-6 py-8">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-bold text-gray-900">Reports</h2>
          <a
            href={`${process.env.NEXT_PUBLIC_API_URL}/api/v1/reports/export/csv`}
            className="flex items-center gap-2 border border-gray-200 bg-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-50"
          >
            <Download className="w-4 h-4" /> Export CSV
          </a>
        </div>

        {/* Expiry buckets */}
        <div className="bg-white rounded-xl border border-gray-200 p-6 mb-6">
          <h3 className="font-semibold text-gray-900 mb-4">Expiry Distribution</h3>
          <div className="grid grid-cols-3 md:grid-cols-7 gap-3">
            {[
              { key: "expired", label: "Expired", color: "bg-red-100 text-red-700" },
              { key: "0-7", label: "0-7 days", color: "bg-red-50 text-red-600" },
              { key: "8-14", label: "8-14 days", color: "bg-orange-50 text-orange-600" },
              { key: "15-30", label: "15-30 days", color: "bg-amber-50 text-amber-600" },
              { key: "31-60", label: "31-60 days", color: "bg-yellow-50 text-yellow-600" },
              { key: "61-90", label: "61-90 days", color: "bg-lime-50 text-lime-600" },
              { key: "90+", label: "90+ days", color: "bg-green-50 text-green-600" },
            ].map((b) => (
              <div key={b.key} className={`rounded-lg p-3 text-center ${b.color}`}>
                <div className="text-2xl font-bold">{buckets[b.key] ?? 0}</div>
                <div className="text-xs mt-0.5">{b.label}</div>
              </div>
            ))}
          </div>
        </div>

        {/* Critical certs */}
        {(report?.critical?.length ?? 0) > 0 && (
          <div className="bg-white rounded-xl border border-red-200 p-6 mb-6">
            <h3 className="font-semibold text-red-700 mb-4 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4" /> Critical — Immediate Action Required
            </h3>
            <ul className="space-y-2">
              {report!.critical.map((c) => (
                <li key={c.id} className="flex items-center justify-between text-sm">
                  <span className="font-medium">{c.common_name}</span>
                  <span className={`font-semibold ${c.days < 0 ? "text-red-600" : "text-orange-500"}`}>
                    {c.days < 0 ? `Expired ${Math.abs(c.days)}d ago` : `${c.days}d remaining`}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Audit log */}
        <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-100">
            <h3 className="font-semibold text-gray-900">Audit Log</h3>
          </div>
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                {["Time", "Action", "Resource"].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {(audit ?? []).map((entry) => (
                <tr key={entry.id}>
                  <td className="px-4 py-2 text-gray-400">
                    {new Date(entry.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2 font-medium">{entry.action}</td>
                  <td className="px-4 py-2 text-gray-500">
                    {entry.resource_type} {entry.resource_id ? `#${entry.resource_id.slice(0, 8)}` : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
}
