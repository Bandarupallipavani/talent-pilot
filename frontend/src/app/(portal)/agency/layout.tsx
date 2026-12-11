"use client";

import { RoleGate } from "@/components/shell/RoleGate";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <RoleGate roles={["agency_admin", "recruiter"]}>{children}</RoleGate>;
}
