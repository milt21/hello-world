"use client";

import { useUser } from "@auth0/nextjs-auth0/client";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api, Certificate } from "@/lib/api";
import { cn, statusColor, daysColor, formatDays } from "@/lib/utils";
import { ShieldCheck, AlertTriangle, XCircle, Search, RefreshCw, Trash2, Plus } from "lucide-react";

export default function DashboardPage() {
  const { user } = useUser();
  const qc = useQueryClient();
  const [scanInput, setScanInput] = useState("");
  const [scanError, setScanError] = useState("");

  const token = ""; // In production: get from Auth0 getAccessTokenSilently

  const { data: stats } = useQuery({
    queryKey: ["cert-stats"],
    queryFn: () => api.getCertificateStats(token),
  });

  const { data: certs, isLoading } = useQuery({
    queryKey: ["certificates"],
    queryFn: () => api.getCertificates(token),
  });

  const scanMutation = useMutation({
    mutationFn: (hostname: string) => api.scanCertificate(token, hostname),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["certificates"] });
      qc.invalidateQueries({ queryKey: ["cert-stats"] });
      setScanInput("");
      setScanError("");
    },
    onError: (e: Error) => setScanError(e.message),
  });

  const rescanMutation = useMutation({
    mutationFn: (id: string) => api.rescanCertificate(token, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["certificates"] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteCertificate(token, id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["certificates"] });
      qc.invalidateQueries({ queryKey: ["cert-stats"] });
    },
  });

  const handleScan = (e: React.FormEvent) => {
    e.preventDefault();
    const hostname = scanInput.trim().replace(/^https?:\/\//, "");
    if (!hostname) return;
    scanMutation.mutate(hostname);
  };

  const statCards = [
    { label: "Total", value: stats?.total ?? 0, icon: ShieldCheck, color: "text-blue-600", bg: "bg-blue-50" },
    { label: "Valid", value: stats?.valid ?? 0, icon: ShieldCheck, color: "text-green-600", bg: "bg-green-50" },
    { label: "Expiring Soon", value: stats?.expiring_soon ?? 0, icon: AlertTriangle, color: "text-amber-600", bg: "bg-amber-50" },
    { label: "Expired", value: stats?.expired ?? 0, icon: XCircle, color: "text-red-600", bg: "bg-red-50" },
  ];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Top nav */}
      <header className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
        <span className="text-lg font-bold text-blue-600">CertGuard</span>
        <div className="flex items-center gap-4">
          <span className="text-sm text-gray-500">{user?.email}</span>
          <a href="/api/auth/logout" className="text-sm text-gray-500 hover:text-gray-900">Logout</a>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        <h1 className="text-2xl font-bold text-gray-900 mb-6">Dashboard</h1>

        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {statCards.map((s) => (
            <div key={s.label} className="bg-white rounded-xl border border-gray-200 p-5">
              <div className={cn("w-10 h-10 rounded-lg flex items-center justify-center mb-3", s.bg)}>
                <s.icon className={cn("w-5 h-5", s.color)} />
              </div>
              <div className="text-2xl font-bold text-gray-900">{s.value}</div>
              <div className="text-sm text-gray-500">{s.label}</div>
            </div>
          ))}
        </div>

        {/* Scan form */}
        <div className="bg-white rounded-xl border border-gray-200 p-6 mb-6">
          <h2 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
            <Plus className="w-4 h-4" /> Add Certificate
          </h2>
          <form onSubmit={handleScan} className="flex gap-3">
            <div className="flex-1">
              <input
                type="text"
                value={scanInput}
                onChange={(e) => setScanInput(e.target.value)}
                placeholder="example.com or 192.168.1.1:8443"
                className="w-full border border-gray-200 rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              {scanError && <p className="text-red-500 text-xs mt-1">{scanError}</p>}
            </div>
            <button
              type="submit"
              disabled={scanMutation.isPending}
              className="bg-blue-600 text-white px-5 py-2.5 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
            >
              <Search className="w-4 h-4" />
              {scanMutation.isPending ? "Scanning…" : "Scan"}
            </button>
          </form>
        </div>

        {/* Certificate table */}
        <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
          <div className="px-6 py-4 border-b border-gray-100">
            <h2 className="font-semibold text-gray-900">Certificate Inventory</h2>
          </div>
          {isLoading ? (
            <div className="py-12 text-center text-gray-400">Loading…</div>
          ) : !certs?.length ? (
            <div className="py-12 text-center text-gray-400">
              No certificates yet. Add one above to get started.
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-100">
                <tr>
                  {["Common Name", "Hostname", "Issuer", "Expires", "Days Left", "Status", ""].map((h) => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wide">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {certs.map((cert: Certificate) => (
                  <tr key={cert.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium text-gray-900">
                      {cert.common_name}
                      {cert.is_wildcard && (
                        <span className="ml-1 text-xs bg-purple-50 text-purple-600 px-1.5 py-0.5 rounded">wildcard</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-gray-600">{cert.hostname}:{cert.port}</td>
                    <td className="px-4 py-3 text-gray-500 max-w-xs truncate">{cert.issuer ?? "—"}</td>
                    <td className="px-4 py-3 text-gray-600">{cert.not_after ?? "—"}</td>
                    <td className={cn("px-4 py-3 font-semibold", daysColor(cert.days_until_expiry))}>
                      {formatDays(cert.days_until_expiry)}
                    </td>
                    <td className="px-4 py-3">
                      <span className={cn("px-2 py-0.5 rounded text-xs font-medium", statusColor(cert.status))}>
                        {cert.status.replace("_", " ")}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex gap-2">
                        <button
                          onClick={() => rescanMutation.mutate(cert.id)}
                          disabled={rescanMutation.isPending}
                          title="Re-scan"
                          className="text-gray-400 hover:text-blue-600"
                        >
                          <RefreshCw className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => deleteMutation.mutate(cert.id)}
                          title="Remove"
                          className="text-gray-400 hover:text-red-500"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
}
