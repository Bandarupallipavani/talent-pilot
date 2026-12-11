import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { t, useLang } from "../lib/i18n";
import { IconBook, IconCode, IconHome, IconInterview, IconJD, IconLearn, IconPlan, IconRounds, IconSettings, IconShield, IconUsers } from "./icons";
import { useOnline } from "./ui";

export default function Layout() {
  useLang();
  const { user, logout, goal } = useAuth();
  const online = useOnline();
  const links = [
    { to: "/app", label: t("dashboard"), icon: IconHome, end: true },
    { to: "/plan", label: t("plan"), icon: IconPlan },
    { to: "/rounds", label: t("rounds"), icon: IconRounds },
    { to: "/subjects", label: t("subjects"), icon: IconBook },
    { to: "/learn", label: t("learn"), icon: IconLearn },
    { to: "/dsa", label: t("dsa"), icon: IconCode },
    { to: "/jd", label: t("jd"), icon: IconJD },
    { to: "/settings", label: t("settings"), icon: IconSettings },
  ];
  return (
    <>
      {!online && <div className="offline-bar">You're offline — showing saved data. Answers you type are kept on this device.</div>}
      <div className="shell">
        <aside className="sidebar" aria-label="Main navigation">
          <NavLink to="/app" className="brand">
            <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" /> InterviewForge
          </NavLink>
          {links.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `navlink${isActive ? " active" : ""}`}>
              <l.icon /> {l.label}
            </NavLink>
          ))}
          {(user?.role === "college_admin" || user?.role === "admin") && (
            <NavLink to="/college" className={({ isActive }) => `navlink${isActive ? " active" : ""}`}>
              <IconUsers /> {t("college")}
            </NavLink>
          )}
          {user?.role === "admin" && (
            <NavLink to="/admin" className={({ isActive }) => `navlink${isActive ? " active" : ""}`}>
              <IconShield /> {t("admin")}
            </NavLink>
          )}
          <div className="spacer" />
          {goal && (
            <div className="card flat tight small" style={{ marginBottom: 8 }}>
              <div className="faint tiny">Preparing for</div>
              <div style={{ fontWeight: 600 }}>{goal.mode === "jd" ? goal.jd_company ?? goal.company_name : goal.role_label}</div>
              <div className="faint tiny">
                {goal.company_label}
                {goal.placed_label ? ` · ${goal.placed_label}` : ""}
              </div>
            </div>
          )}
          <div className="small faint" style={{ padding: "0 10px 6px" }}>
            {user?.name || user?.email}
          </div>
          <button className="btn ghost sm" onClick={logout} style={{ justifyContent: "flex-start" }}>
            {t("logout")}
          </button>
        </aside>
        <div>
          <header className="topbar">
            <NavLink to="/app" className="brand" style={{ padding: 0 }}>
              <img src={`${import.meta.env.BASE_URL}icon-192.png`} alt="" /> InterviewForge
            </NavLink>
            <div className="row">
              {user?.role === "admin" && (
                <NavLink to="/admin" className="btn sm ghost">
                  {t("admin")}
                </NavLink>
              )}
              {(user?.role === "college_admin" || user?.role === "admin") && (
                <NavLink to="/college" className="btn sm ghost">
                  {t("college")}
                </NavLink>
              )}
            </div>
          </header>
          <main className="main" id="main">
            <Outlet />
          </main>
        </div>
      </div>
      <nav className="bottomnav" aria-label="Main navigation">
        {[links[0], links[1], { to: "/rounds", label: t("interview"), icon: IconInterview }, links[3], links[4], links[5]].map((l) => (
          <NavLink key={l.to + l.label} to={l.to} end={(l as any).end} className={({ isActive }) => (isActive ? "active" : "")}>
            <l.icon />
            {l.label}
          </NavLink>
        ))}
      </nav>
    </>
  );
}
