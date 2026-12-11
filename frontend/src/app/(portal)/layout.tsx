"use client";

import { AppShell } from "@/components/shell/AppShell";
import { RoleGate } from "@/components/shell/RoleGate";

export default function PortalLayout({ children }: { children: React.ReactNode }) {
  return (
    <RoleGate roles={["student", "agency_admin", "recruiter", "employer", "super_admin"]}>
      <AppShell>{children}</AppShell>
    </RoleGate>
  );
}
