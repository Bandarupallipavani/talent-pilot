import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { registerSW } from "virtual:pwa-register";
import App from "./App";
import { AuthProvider } from "./lib/auth";
import "./styles.css";

registerSW({ immediate: true });

// Inside TalentPilot's interview-prep page (same-origin iframe): TalentPilot shows its own header and branding.
try {
  if (window.self !== window.top) document.documentElement.classList.add("embedded");
} catch {
  document.documentElement.classList.add("embedded");
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter basename={import.meta.env.BASE_URL.replace(/\/$/, "") || "/"}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
);
