import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function statusColor(status: string): string {
  switch (status) {
    case "valid":
      return "text-green-600 bg-green-50";
    case "expiring_soon":
      return "text-amber-600 bg-amber-50";
    case "expired":
      return "text-red-600 bg-red-50";
    case "error":
      return "text-gray-600 bg-gray-100";
    default:
      return "text-gray-600 bg-gray-100";
  }
}

export function daysColor(days: number | null): string {
  if (days === null) return "text-gray-500";
  if (days < 0) return "text-red-600 font-bold";
  if (days <= 7) return "text-red-600 font-semibold";
  if (days <= 14) return "text-orange-500 font-semibold";
  if (days <= 30) return "text-amber-500";
  return "text-green-600";
}

export function formatDays(days: number | null): string {
  if (days === null) return "—";
  if (days < 0) return `Expired ${Math.abs(days)}d ago`;
  if (days === 0) return "Expires today";
  return `${days}d`;
}

export function planLabel(plan: string): string {
  return { starter: "Starter", professional: "Professional", business: "Business", enterprise: "Enterprise" }[plan] ?? plan;
}
