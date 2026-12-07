import React from "react";
import { AlertTriangle, CheckCircle2, Info, ShieldAlert } from "lucide-react";
import type { DataStatus } from "../types";

const CONFIG: Record<
  DataStatus,
  { label: string; className: string; title: string; icon: React.ReactNode }
> = {
  verified: {
    label: "Verified Data",
    className: "badge badge-verified",
    title: "Reviewed and verified against an official or surveyed source.",
    icon: <CheckCircle2 size={13} aria-hidden="true" />,
  },
  approximate: {
    label: "Approximate",
    className: "badge badge-approximate",
    title: "Coordinates or paths are approximate and may differ slightly on the ground.",
    icon: <AlertTriangle size={13} aria-hidden="true" />,
  },
  unverified: {
    label: "Unverified",
    className: "badge badge-unverified",
    title: "Imported or user-contributed data awaiting campus administrator verification.",
    icon: <ShieldAlert size={13} aria-hidden="true" />,
  },
  mock: {
    label: "Demo / Sample Data",
    className: "badge badge-mock",
    title: "Simulated demonstration dataset; not a real campus survey.",
    icon: <Info size={13} aria-hidden="true" />,
  },
};

export function DataStatusBadge({ status }: { status: DataStatus | string }) {
  const cfg = CONFIG[(status as DataStatus) || "unverified"] ?? CONFIG.unverified;
  return (
    <span className={cfg.className} title={cfg.title}>
      {cfg.icon}
      <span>{cfg.label}</span>
    </span>
  );
}
