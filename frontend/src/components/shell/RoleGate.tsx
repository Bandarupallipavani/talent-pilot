"use client";

import type { Role } from "@/lib/api";
import { useRequireRole } from "@/lib/auth";
import { Spinner } from "../ui";

export function RoleGate({ roles, children }: { roles: Role[]; children: React.ReactNode }) {
  const { ready } = useRequireRole(roles);
  if (!ready) return <Spinner label="Checking your access…" />;
  return <>{children}</>;
}
