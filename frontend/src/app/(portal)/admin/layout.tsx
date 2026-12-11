"use client";

import { RoleGate } from "@/components/shell/RoleGate";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <RoleGate roles={["super_admin"]}>{children}</RoleGate>;
}
