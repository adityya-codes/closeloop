export type LeadStatus = "open" | "payment_pending" | "paid";

export interface Message {
  sender: "customer" | "ai" | "human" | string;
  text: string;
}

export interface Lead {
  phone: string;
  status: LeadStatus;
  plan: string | null;
  payment_link: string | null;
  ai_enabled: boolean;
  messages: Message[];
}