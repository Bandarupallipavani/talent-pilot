import {
  Activity, Award, BadgeCheck, Bell, BookMarked, BookOpenCheck, Bot, Briefcase, Building2, CalendarClock, ClipboardList, Compass, CreditCard, FileText, GitBranch,
  GraduationCap, Handshake, Hourglass, Inbox, KanbanSquare, LayoutDashboard, Mail, MessagesSquare, Radar, Radio, Scale, ScrollText, Search, SearchCheck, Settings, ShieldAlert, ShieldCheck,
  Sparkles, UserCircle, Users, type LucideIcon,
} from "lucide-react";
import type { Role } from "@/lib/api";

export interface NavItem { href: string; label: string; icon: LucideIcon }
export interface NavGroup { label?: string; items: NavItem[] }

const account: NavGroup = {
  label: "Account",
  items: [
    { href: "/notifications", label: "Notifications", icon: Bell },
    { href: "/billing", label: "Plan & billing", icon: CreditCard },
    { href: "/settings", label: "Settings", icon: Settings },
  ],
};

export const NAV: Record<string, NavGroup[]> = {
  student: [
    { items: [{ href: "/student", label: "Overview", icon: LayoutDashboard }] },
    {
      label: "Opportunities",
      items: [
        { href: "/student/matches", label: "Matched jobs", icon: Sparkles },
        { href: "/student/search", label: "Search all jobs", icon: Search },
        { href: "/student/applications", label: "Applications", icon: KanbanSquare },
        { href: "/student/interviews", label: "Interviews", icon: CalendarClock },
        { href: "/student/radar", label: "Deadline radar", icon: Radar },
        { href: "/student/playbooks", label: "Interview playbooks", icon: BookMarked },
        { href: "/student/debriefs", label: "Rejection debriefs", icon: SearchCheck },
        { href: "/student/referrals", label: "Referrals", icon: Handshake },
        { href: "/student/offers", label: "Offer analyzer", icon: Scale },
        { href: "/student/scam-check", label: "Scam check", icon: ShieldAlert },
      ],
    },
    {
      label: "You",
      items: [
        { href: "/student/resumes", label: "Resumes", icon: FileText },
        { href: "/student/profile", label: "Profile & preferences", icon: UserCircle },
        { href: "/student/career", label: "Career report", icon: Compass },
        { href: "/student/interview-prep", label: "Interview prep", icon: MessagesSquare },
        { href: "/student/evidence", label: "Skill evidence", icon: Award },
        { href: "/student/learning", label: "Learning", icon: BookOpenCheck },
        { href: "/student/focus", label: "Focus mode", icon: Hourglass },
        { href: "/inbox", label: "Email inbox", icon: Inbox },
      ],
    },
    account,
  ],
  agency: [
    { items: [{ href: "/agency", label: "Overview", icon: LayoutDashboard }] },
    {
      label: "Placement",
      items: [
        { href: "/agency/students", label: "Students", icon: GraduationCap },
        { href: "/agency/requirements", label: "Requirements", icon: ClipboardList },
        { href: "/agency/pipeline", label: "Pipeline", icon: GitBranch },
        { href: "/agency/interviews", label: "Interviews", icon: CalendarClock },
      ],
    },
    {
      label: "CRM",
      items: [
        { href: "/agency/companies", label: "Companies", icon: Building2 },
        { href: "/agency/contacts", label: "HR contacts", icon: Users },
        { href: "/inbox", label: "Email & approvals", icon: Mail },
        { href: "/agency/team", label: "Team", icon: BadgeCheck },
      ],
    },
    account,
  ],
  employer: [
    { items: [{ href: "/employer", label: "Overview", icon: LayoutDashboard }] },
    {
      label: "Hiring",
      items: [
        { href: "/employer/jobs", label: "Job posts", icon: Briefcase },
        { href: "/employer/requirements", label: "Requirements", icon: ClipboardList },
        { href: "/employer/interviews", label: "Interviews", icon: CalendarClock },
        { href: "/employer/history", label: "Hiring history", icon: ScrollText },
        { href: "/employer/profile", label: "Company profile", icon: Building2 },
      ],
    },
    account,
  ],
  super_admin: [
    { items: [{ href: "/admin", label: "Platform overview", icon: LayoutDashboard }] },
    {
      label: "Operate",
      items: [
        { href: "/admin/users", label: "Users", icon: Users },
        { href: "/admin/organizations", label: "Organizations", icon: Building2 },
        { href: "/admin/agents", label: "AI agents", icon: Bot },
        { href: "/admin/workflows", label: "Workflows", icon: Activity },
        { href: "/admin/sources", label: "Job sources", icon: Radio },
      ],
    },
    {
      label: "Business",
      items: [
        { href: "/admin/billing", label: "Plans & revenue", icon: CreditCard },
        { href: "/admin/notifications", label: "Broadcast", icon: Bell },
        { href: "/admin/audit", label: "Audit log", icon: ShieldCheck },
      ],
    },
    { label: "Account", items: [{ href: "/settings", label: "Settings", icon: Settings }] },
  ],
};

export function navFor(role: Role): NavGroup[] {
  if (role === "agency_admin" || role === "recruiter") return NAV.agency;
  return NAV[role] ?? [];
}
