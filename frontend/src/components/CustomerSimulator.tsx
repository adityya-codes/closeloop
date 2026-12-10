import { useState } from "react";
import { Send, Smartphone, User } from "lucide-react";
import type { Message } from "../types";

interface Props {
  phone: string;
  onPhoneChange: (phone: string) => void;
  messages: Message[];
  onSendMessage: (text: string) => Promise<void>;
}

function renderMessageText(text: string) {
  const parts = text.split(/(https?:\/\/[^\s]+)/g);
  return parts.map((part, idx) =>
    part.startsWith("http://") || part.startsWith("https://") ? (
      <a
        key={idx}
        href={part}
        target="_blank"
        rel="noreferrer"
        className="mt-1 inline-block break-all rounded bg-indigo-50 px-2 py-1 font-medium text-indigo-700 underline hover:bg-indigo-100"
      >
        Open Checkout Link →
      </a>
    ) : (
      <span key={idx}>{part}</span>
    )
  );
}

export function CustomerSimulator({
  phone,
  onPhoneChange,
  messages,
  onSendMessage,
}: Props) {
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!phone.trim() || !trimmed || sending) return;

    setInput("");
    setSending(true);
    try {
      await onSendMessage(trimmed);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="flex h-full flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-100 text-emerald-700">
            <Smartphone className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Customer Simulator
            </h2>
            <p className="text-xs text-slate-500">Test buyer conversation</p>
          </div>
        </div>

        <div className="flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1">
          <User className="h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            value={phone}
            onChange={(e) => onPhoneChange(e.target.value)}
            placeholder="Phone number"
            className="w-28 bg-transparent text-xs font-medium text-slate-700 focus:outline-none"
          />
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50/70 p-4">
        {messages.length === 0 ? (
          <div className="flex h-full flex-col items-center justify-center text-center text-xs text-slate-400">
            <p className="font-medium text-slate-500">
              {phone.trim() ? "No messages yet" : "Enter a phone number"}
            </p>
            <p className="mt-1">
              {phone.trim()
                ? <>Try asking: &ldquo;What plans do you offer?&rdquo; or &ldquo;I want to buy Pro&rdquo;</>
                : "Type a customer phone number in the top-right box to start chatting"}
            </p>
          </div>
        ) : (
          messages.map((msg, index) => {
            const isCustomer = msg.sender === "customer";
            return (
              <div
                key={index}
                className={`flex flex-col ${
                  isCustomer ? "items-end" : "items-start"
                }`}
              >
                <span className="mb-1 text-[11px] font-medium capitalize text-slate-400">
                  {msg.sender === "human" ? "Human Agent" : msg.sender}
                </span>
                <div
                  className={`max-w-[82%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed shadow-sm ${
                    isCustomer
                      ? "rounded-br-sm bg-slate-900 text-white"
                      : "rounded-bl-sm border border-slate-200 bg-white text-slate-800"
                  }`}
                >
                  {isCustomer ? msg.text : renderMessageText(msg.text)}
                </div>
              </div>
            );
          })
        )}

        {sending && (
          <div className="text-xs italic text-slate-400">AI is typing...</div>
        )}
      </div>

      {/* Input Box */}
      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 border-t border-slate-200 bg-white p-3"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={
            phone.trim()
              ? "Message as customer..."
              : "Enter a phone number above first..."
          }
          className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-800 placeholder-slate-400 focus:border-slate-900 focus:outline-none"
        />
        <button
          type="submit"
          disabled={sending || !input.trim() || !phone.trim()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <Send className="h-3.5 w-3.5" />
          Send
        </button>
      </form>
    </div>
  );
}