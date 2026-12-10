import { useState } from "react";
import { Bot, CheckCircle2, Clock, Headphones, Send, Users } from "lucide-react";
import type { Lead, LeadStatus } from "../types";

interface Props {
  leads: Lead[];
  selectedPhone: string;
  onSelectPhone: (phone: string) => void;
  onToggleAi: (phone: string) => Promise<void>;
  onSendHumanReply: (phone: string, text: string) => Promise<void>;
}

const STATUS_STYLES: Record<LeadStatus, string> = {
  open: "bg-blue-50 text-blue-700 border-blue-200",
  payment_pending: "bg-amber-50 text-amber-700 border-amber-200",
  paid: "bg-emerald-50 text-emerald-700 border-emerald-200",
};

const STATUS_LABELS: Record<LeadStatus, string> = {
  open: "Open",
  payment_pending: "Payment Pending",
  paid: "Paid",
};

export function OperatorConsole({
  leads,
  selectedPhone,
  onSelectPhone,
  onToggleAi,
  onSendHumanReply,
}: Props) {
  const [filter, setFilter] = useState<"all" | LeadStatus>("all");
  const [replyInput, setReplyInput] = useState("");
  const [sending, setSending] = useState(false);

  const selectedLead = leads.find((l) => l.phone === selectedPhone) || null;
  const filteredLeads =
    filter === "all" ? leads : leads.filter((l) => l.status === filter);

  // Derived KPI metrics from current leads
  const totalCount = leads.length;
  const pendingCount = leads.filter((l) => l.status === "payment_pending").length;
  const paidCount = leads.filter((l) => l.status === "paid").length;

  const handleHumanSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = replyInput.trim();
    if (!trimmed || !selectedLead || sending) return;

    setReplyInput("");
    setSending(true);
    try {
      await onSendHumanReply(selectedLead.phone, trimmed);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-full min-h-0 flex-col gap-4">
      {/* KPI Cards */}
      <div className="grid grid-cols-3 gap-3">
        <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm">
          <div className="rounded-lg bg-slate-100 p-2 text-slate-700">
            <Users className="h-4 w-4" />
          </div>
          <div>
            <p className="text-xs text-slate-500">Total Leads</p>
            <p className="text-lg font-semibold text-slate-900">{totalCount}</p>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm">
          <div className="rounded-lg bg-amber-50 p-2 text-amber-600">
            <Clock className="h-4 w-4" />
          </div>
          <div>
            <p className="text-xs text-slate-500">Payment Pending</p>
            <p className="text-lg font-semibold text-slate-900">{pendingCount}</p>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm">
          <div className="rounded-lg bg-emerald-50 p-2 text-emerald-600">
            <CheckCircle2 className="h-4 w-4" />
          </div>
          <div>
            <p className="text-xs text-slate-500">Paid Deals</p>
            <p className="text-lg font-semibold text-slate-900">{paidCount}</p>
          </div>
        </div>
      </div>

      {/* Main Split Inbox */}
      <div className="grid min-h-0 flex-1 grid-cols-12 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {/* Left Lead List */}
        <div className="col-span-5 flex min-h-0 flex-col border-r border-slate-200">
          <div className="flex flex-wrap gap-1 border-b border-slate-200 p-2.5">
            {(["all", "open", "payment_pending", "paid"] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setFilter(tab)}
                className={`rounded-md px-2 py-1 text-xs font-medium capitalize transition ${
                  filter === tab
                    ? "bg-slate-900 text-white"
                    : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {tab === "payment_pending" ? "Pending" : tab}
              </button>
            ))}
          </div>

          <div className="flex-1 divide-y divide-slate-100 overflow-y-auto">
            {filteredLeads.length === 0 ? (
              <p className="p-4 text-center text-xs text-slate-400">
                No leads in this view.
              </p>
            ) : (
              filteredLeads.map((lead) => {
                const isSelected = lead.phone === selectedPhone;
                const lastMsg = lead.messages[lead.messages.length - 1];
                return (
                  <button
                    key={lead.phone}
                    onClick={() => onSelectPhone(lead.phone)}
                    className={`w-full px-3.5 py-3 text-left transition ${
                      isSelected ? "bg-slate-100" : "hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-slate-900">
                        {lead.phone}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${
                          STATUS_STYLES[lead.status] || STATUS_STYLES.open
                        }`}
                      >
                        {STATUS_LABELS[lead.status] || lead.status}
                      </span>
                    </div>
                    <p className="mt-1 truncate text-xs text-slate-500">
                      {lastMsg ? lastMsg.text : "No messages yet"}
                    </p>
                    {lead.plan && (
                      <span className="mt-1.5 inline-block rounded bg-slate-200/70 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-700">
                        Plan: {lead.plan}
                      </span>
                    )}
                  </button>
                );
              })
            )}
          </div>
        </div>

        {/* Right Selected Lead Inspector */}
        <div className="col-span-7 flex min-h-0 flex-col">
          {!selectedLead ? (
            <div className="flex h-full items-center justify-center p-6 text-center text-xs text-slate-400">
              Select a lead from the list or send a message in the simulator.
            </div>
          ) : (
            <>
              {/* Lead Header + AI Toggle */}
              <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
                <div>
                  <h3 className="text-sm font-semibold text-slate-900">
                    {selectedLead.phone}
                  </h3>
                  <p className="text-xs text-slate-500">
                    {selectedLead.ai_enabled
                      ? "AI Autopilot is active"
                      : "Paused — Manual operator mode"}
                  </p>
                </div>

                <button
                  onClick={() => onToggleAi(selectedLead.phone)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                    selectedLead.ai_enabled
                      ? "border-indigo-200 bg-indigo-50 text-indigo-700 hover:bg-indigo-100"
                      : "border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100"
                  }`}
                >
                  {selectedLead.ai_enabled ? (
                    <>
                      <Bot className="h-3.5 w-3.5" />
                      AI On (Pause)
                    </>
                  ) : (
                    <>
                      <Headphones className="h-3.5 w-3.5" />
                      Human Takeover (Resume AI)
                    </>
                  )}
                </button>
              </div>

              {/* Transcript */}
              <div className="flex-1 space-y-2.5 overflow-y-auto bg-slate-50/50 p-4">
                {selectedLead.messages.map((m, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg border border-slate-200/80 bg-white p-2.5 text-xs"
                  >
                    <span className="font-semibold uppercase tracking-wide text-slate-500">
                      {m.sender}:
                    </span>
                    <p className="mt-1 whitespace-pre-wrap text-slate-800">
                      {m.text}
                    </p>
                  </div>
                ))}
              </div>

              {/* Human Agent Reply Box */}
              <form
                onSubmit={handleHumanSubmit}
                className="flex items-center gap-2 border-t border-slate-200 bg-white p-3"
              >
                <input
                  type="text"
                  value={replyInput}
                  onChange={(e) => setReplyInput(e.target.value)}
                  placeholder="Send manual operator reply..."
                  className="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-800 focus:border-slate-900 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={sending || !replyInput.trim()}
                  className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-40"
                >
                  <Send className="h-3 w-3" />
                  Reply
                </button>
              </form>
            </>
          )}
        </div>
      </div>
    </div>
  );
}