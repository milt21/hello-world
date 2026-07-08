"use client";

import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { planLabel } from "@/lib/utils";
import { CreditCard, ExternalLink } from "lucide-react";

const PLANS = [
  { key: "starter", name: "Starter", price: 49, certs: 25 },
  { key: "professional", name: "Professional", price: 99, certs: 100 },
  { key: "business", name: "Business", price: 199, certs: 500 },
  { key: "enterprise", name: "Enterprise", price: 499, certs: 999999 },
];

export default function BillingPage() {
  const token = "";

  const { data: sub, isLoading } = useQuery({
    queryKey: ["subscription"],
    queryFn: () => api.getSubscription(token),
  });

  const checkoutMutation = useMutation({
    mutationFn: (plan: string) => api.createCheckout(token, plan),
    onSuccess: (data) => { window.location.href = data.checkout_url; },
  });

  const portalMutation = useMutation({
    mutationFn: () => api.openBillingPortal(token),
    onSuccess: (data) => { window.location.href = data.portal_url; },
  });

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <h1 className="text-xl font-bold text-blue-600">CertGuard</h1>
      </header>

      <main className="max-w-4xl mx-auto px-6 py-8">
        <h2 className="text-2xl font-bold text-gray-900 mb-6">Billing & Subscription</h2>

        {/* Current plan */}
        {sub && (
          <div className="bg-white rounded-xl border border-gray-200 p-6 mb-8 flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-500">Current plan</p>
              <p className="text-xl font-bold text-gray-900">{planLabel(sub.plan)}</p>
              <p className="text-sm text-gray-500">
                ${(sub.amount_cents / 100).toFixed(0)}/month · Status:{" "}
                <span className={sub.status === "active" ? "text-green-600" : "text-amber-600"}>{sub.status}</span>
              </p>
              {sub.current_period_end && (
                <p className="text-xs text-gray-400 mt-1">
                  Renews {new Date(sub.current_period_end).toLocaleDateString()}
                </p>
              )}
            </div>
            <button
              onClick={() => portalMutation.mutate()}
              disabled={portalMutation.isPending}
              className="flex items-center gap-2 border border-gray-200 px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-50"
            >
              <CreditCard className="w-4 h-4" /> Manage billing
              <ExternalLink className="w-3 h-3" />
            </button>
          </div>
        )}

        {/* Plan cards */}
        <h3 className="font-semibold text-gray-900 mb-4">Change plan</h3>
        <div className="grid md:grid-cols-4 gap-4">
          {PLANS.map((plan) => {
            const isCurrent = sub?.plan === plan.key;
            return (
              <div
                key={plan.key}
                className={`bg-white rounded-xl border p-5 ${isCurrent ? "border-blue-500 ring-2 ring-blue-500" : "border-gray-200"}`}
              >
                <h4 className="font-semibold text-gray-900">{plan.name}</h4>
                <div className="text-2xl font-bold mt-1 mb-1">${plan.price}<span className="text-sm font-normal text-gray-500">/mo</span></div>
                <p className="text-xs text-gray-500 mb-4">
                  {plan.certs === 999999 ? "Unlimited" : plan.certs} certs
                </p>
                <button
                  disabled={isCurrent || checkoutMutation.isPending}
                  onClick={() => checkoutMutation.mutate(plan.key)}
                  className={`w-full py-2 rounded-lg text-sm font-medium ${isCurrent ? "bg-blue-50 text-blue-600 cursor-default" : "bg-blue-600 text-white hover:bg-blue-700"}`}
                >
                  {isCurrent ? "Current plan" : "Switch"}
                </button>
              </div>
            );
          })}
        </div>
      </main>
    </div>
  );
}
