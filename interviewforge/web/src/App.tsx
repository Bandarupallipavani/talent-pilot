import { lazy, Suspense, type ReactNode } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./lib/auth";
import Layout from "./components/Layout";
import { Loading, ToastHost } from "./components/ui";
import Landing from "./pages/Landing";
import { Forgot, Login, Reset, Signup } from "./pages/Auth";
import Onboarding from "./pages/Onboarding";
import Dashboard from "./pages/Dashboard";
import Plan from "./pages/Plan";
import Rounds from "./pages/Rounds";
import Interview from "./pages/Interview";
import Report from "./pages/Report";
import { JDDetail, JDList } from "./pages/JD";
import Settings from "./pages/Settings";
import Privacy from "./pages/Privacy";
import Subjects from "./pages/Subjects";
import Typing from "./pages/Typing";

// Staff-only areas are split out so students never download them.
const Admin = lazy(() => import("./pages/admin/Admin"));
const College = lazy(() => import("./pages/College"));
const DSAPage = lazy(() => import("./dsa/components/DSAPage"));
const Learn = lazy(() => import("./pages/Learn"));
const Lesson = lazy(() => import("./pages/Lesson"));

function RequireAuth({ children, roles }: { children: ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth();
  const loc = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(loc.pathname)}`} replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/app" replace />;
  return <>{children}</>;
}

function Home() {
  const { user, loading } = useAuth();
  if (loading) return <Loading />;
  return user ? <Navigate to="/app" replace /> : <Landing />;
}

export default function App() {
  return (
    <>
      <Suspense fallback={<Loading />}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/forgot" element={<Forgot />} />
          <Route path="/reset" element={<Reset />} />
          <Route path="/privacy" element={<Privacy />} />
          <Route
            path="/onboarding"
            element={
              <RequireAuth>
                <Onboarding />
              </RequireAuth>
            }
          />
          <Route
            path="/session/:id"
            element={
              <RequireAuth>
                <Interview />
              </RequireAuth>
            }
          />
          <Route
            element={
              <RequireAuth>
                <Layout />
              </RequireAuth>
            }
          >
            <Route path="/app" element={<Dashboard />} />
            <Route path="/plan" element={<Plan />} />
            <Route path="/rounds" element={<Rounds />} />
            <Route path="/subjects" element={<Subjects />} />
            <Route path="/subjects/typing" element={<Typing />} />
            <Route path="/learn" element={<Learn />} />
            <Route path="/learn/:slug" element={<Lesson />} />
            <Route
              path="/dsa"
              element={
                <Suspense fallback={<Loading />}>
                  <DSAPage />
                </Suspense>
              }
            />
            <Route path="/report/:id" element={<Report />} />
            <Route path="/jd" element={<JDList />} />
            <Route path="/jd/:id" element={<JDDetail />} />
            <Route path="/settings" element={<Settings />} />
            <Route
              path="/college"
              element={
                <RequireAuth roles={["college_admin", "admin"]}>
                  <College />
                </RequireAuth>
              }
            />
            <Route
              path="/admin/*"
              element={
                <RequireAuth roles={["admin"]}>
                  <Admin />
                </RequireAuth>
              }
            />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
      <ToastHost />
    </>
  );
}
