import { useCallback, useEffect, useState } from "react";
import { ExternalLink, Sparkles } from "lucide-react";
import { Navigate, NavLink, Route, Routes, useSearchParams } from "react-router-dom";
import { CustomerSimulator } from "./components/CustomerSimulator";
import { OperatorConsole } from "./components/OperatorConsole";
import type { Lead } from "./types";

const API_BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function App() {
  const [searchParams] = useSearchParams();
  const initialPhone = searchParams.get("phone") || "9876543210";

  const [leads, setLeads] = useState<Lead[]>([]);
  const [customerPhone, setCustomerPhone] = useState(initialPhone);
  const [operatorPhone, setOperatorPhone] = useState(initialPhone);

  const fetchLeads = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/leads`);
      if (!res.ok) return;
      const data: Lead[] = await res.json();
      setLeads(data);
    } catch {
      // Backend still starting up
    }
  }, []);

  useEffect(() => {
    let active = true;
    const sync = async () => {
      try {
        const res = await fetch(`${API_BASE}/leads`);
        if (!res.ok) return;
        const data: Lead[] = await res.json();
        if (active) setLeads(data);
      } catch {
        // Backend still starting up
      }
    };

    void sync();
    const timer = setInterval(() => void sync(), 2000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const handleSendCustomerMessage = async (message: string) => {
    await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ phone: customerPhone, message }),
    });
    await fetchLeads();
  };

  const handleToggleAi = async (phone: string) => {
    await fetch(`${API_BASE}/leads/${phone}/toggle-ai`, { method: "POST" });
    await fetchLeads();
  };

  const handleSendHumanReply = async (phone: string, message: string) => {
    await fetch(`${API_BASE}/leads/${phone}/human-reply`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    await fetchLeads();
  };

  const handleSelectSplitPhone = (phone: string) => {
    setCustomerPhone(phone);
    setOperatorPhone(phone);
  };

  const activeCustomerLead = leads.find((l) => l.phone === customerPhone);
  const effectiveOperatorPhone = leads.some((l) => l.phone === operatorPhone)
    ? operatorPhone
    : leads[0]?.phone || "";

  const navClass = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-1.5 text-xs font-medium transition ${
      isActive
        ? "bg-slate-900 text-white"
        : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
    }`;

  return (
    <div className="flex h-screen flex-col bg-slate-100 text-slate-900">
      {/* Top Navbar */}
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-6 py-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white">
            <Sparkles className="h-4 w-4" />
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight text-slate-900">
              CloseLoop AI
            </h1>
            <p className="text-[11px] text-slate-500">
              Autonomous Sales &amp; Payment Closing Console
            </p>
          </div>
        </div>

        {/* Route Switcher + Open in New Tab */}
        <nav className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 p-1">
          <NavLink to="/" end className={navClass}>
            Split View
          </NavLink>
          <div className="flex items-center gap-0.5">
            <NavLink to="/chat" className={navClass}>
              Customer Chat
            </NavLink>
            <a
              href="/chat"
              target="_blank"
              rel="noreferrer"
              title="Open Customer Chat in new tab"
              className="rounded p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
            >
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
          <div className="flex items-center gap-0.5">
            <NavLink to="/operator" className={navClass}>
              Operator Console
            </NavLink>
            <a
              href="/operator"
              target="_blank"
              rel="noreferrer"
              title="Open Operator Console in new tab"
              className="rounded p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
            >
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
        </nav>

        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
          PostgreSQL Sync Active
        </span>
      </header>

      {/* Route Views */}
      <Routes>
        <Route
          path="/"
          element={
            <main className="mx-auto grid min-h-0 w-full max-w-7xl flex-1 grid-cols-1 gap-5 p-5 lg:grid-cols-12">
              <section className="min-h-0 lg:col-span-5">
                <CustomerSimulator
                  phone={customerPhone}
                  onPhoneChange={setCustomerPhone}
                  messages={activeCustomerLead?.messages ?? []}
                  onSendMessage={handleSendCustomerMessage}
                />
              </section>

              <section className="min-h-0 lg:col-span-7">
                <OperatorConsole
                  leads={leads}
                  selectedPhone={effectiveOperatorPhone}
                  onSelectPhone={handleSelectSplitPhone}
                  onToggleAi={handleToggleAi}
                  onSendHumanReply={handleSendHumanReply}
                />
              </section>
            </main>
          }
        />

        <Route
          path="/chat"
          element={
            <main className="mx-auto flex min-h-0 w-full max-w-2xl flex-1 flex-col p-5">
              <div className="min-h-0 flex-1">
                <CustomerSimulator
                  phone={customerPhone}
                  onPhoneChange={setCustomerPhone}
                  messages={activeCustomerLead?.messages ?? []}
                  onSendMessage={handleSendCustomerMessage}
                />
              </div>
            </main>
          }
        />

        <Route
          path="/operator"
          element={
            <main className="mx-auto flex min-h-0 w-full max-w-7xl flex-1 flex-col p-5">
              <div className="min-h-0 flex-1">
                <OperatorConsole
                  leads={leads}
                  selectedPhone={effectiveOperatorPhone}
                  onSelectPhone={setOperatorPhone}
                  onToggleAi={handleToggleAi}
                  onSendHumanReply={handleSendHumanReply}
                />
              </div>
            </main>
          }
        />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}
