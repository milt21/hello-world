const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function request<T>(
  path: string,
  options: RequestInit & { token?: string } = {}
): Promise<T> {
  const { token, ...init } = options;
  const res = await fetch(`${API_URL}/api/v1${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Request failed");
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // Certificates
  getCertificates: (token: string) =>
    request<Certificate[]>("/certificates", { token }),

  getCertificateStats: (token: string) =>
    request<CertificateStats>("/certificates/stats", { token }),

  scanCertificate: (token: string, hostname: string, port = 443) =>
    request<Certificate>("/certificates/scan", {
      method: "POST",
      body: JSON.stringify({ hostname, port }),
      token,
    }),

  rescanCertificate: (token: string, id: string) =>
    request<Certificate>(`/certificates/${id}/rescan`, { method: "POST", token }),

  deleteCertificate: (token: string, id: string) =>
    request<void>(`/certificates/${id}`, { method: "DELETE", token }),

  toggleMonitoring: (token: string, id: string, is_monitored: boolean) =>
    request<Certificate>(`/certificates/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_monitored }),
      token,
    }),

  // Organization
  getOrganization: (token: string) =>
    request<Organization>("/organizations/me", { token }),

  createOrganization: (token: string, data: { name: string; slug: string; domain?: string }) =>
    request<Organization>("/organizations", { method: "POST", body: JSON.stringify(data), token }),

  // Reports
  getSummaryReport: (token: string) =>
    request<SummaryReport>("/reports/summary", { token }),

  getAuditLog: (token: string) =>
    request<AuditEntry[]>("/reports/audit", { token }),

  // Billing
  createCheckout: (token: string, plan: string) =>
    request<{ checkout_url: string }>("/billing/checkout", {
      method: "POST",
      body: JSON.stringify({ plan }),
      token,
    }),

  openBillingPortal: (token: string) =>
    request<{ portal_url: string }>("/billing/portal", { method: "POST", token }),

  getSubscription: (token: string) =>
    request<Subscription>("/billing/subscription", { token }),
};

// Types
export interface Certificate {
  id: string;
  organization_id: string;
  common_name: string;
  issuer: string | null;
  hostname: string;
  port: number;
  source: string;
  not_before: string | null;
  not_after: string | null;
  days_until_expiry: number | null;
  status: "valid" | "expiring_soon" | "expired" | "error";
  is_monitored: boolean;
  is_wildcard: boolean;
  is_self_signed: boolean;
  key_algorithm: string | null;
  key_size: number | null;
  fingerprint_sha256: string | null;
  last_checked_at: string | null;
  last_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface CertificateStats {
  total: number;
  valid: number;
  expiring_soon: number;
  expired: number;
  error: number;
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  domain: string | null;
  plan: string;
  cert_limit: number;
  is_active: boolean;
  created_at: string;
}

export interface Subscription {
  id: string;
  organization_id: string;
  plan: string;
  status: string;
  trial_ends_at: string | null;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  amount_cents: number;
  created_at: string;
}

export interface SummaryReport {
  generated_at: string;
  total_certificates: number;
  expiry_buckets: Record<string, number>;
  critical: Array<{ id: string; common_name: string; days: number }>;
}

export interface AuditEntry {
  id: string;
  action: string;
  resource_type: string | null;
  resource_id: string | null;
  details: string | null;
  created_at: string;
}
