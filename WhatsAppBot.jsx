import React, { useState } from "react";
import { sendWhatsAppMessage } from "../../api/client.js";
import { SUPPORTED_LANGUAGES } from "../../constants.js";

// Simulates the WhatsApp bot conversation UI referenced in Section 12 wireframes.
// Calls the same /api/whatsapp/webhook a real Meta Cloud API integration would hit.
export default function WhatsAppBot() {
  const [messages, setMessages] = useState([
    { from: "bot", text: "Forward a suspicious message or describe the call, and I'll give you a risk verdict within seconds." },
  ]);
  const [input, setInput] = useState("");
  const [language, setLanguage] = useState("en");
  const [busy, setBusy] = useState(false);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    const userMsg = { from: "user", text: input };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setBusy(true);
    try {
      const res = await sendWhatsAppMessage({
        from_number: "+91-demo-forward",
        message_text: userMsg.text,
        language,
      });
      setMessages((prev) => [...prev, { from: "bot", text: res.data.reply_text, risk: res.data.risk_band }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-md mx-auto p-4 flex flex-col h-[calc(100vh-56px)]">
      <div className="flex items-center justify-between mb-2">
        <h1 className="text-lg font-bold text-gray-800">Fraud Shield Bot</h1>
        <select value={language} onChange={(e) => setLanguage(e.target.value)} className="text-xs border rounded px-2 py-1">
          {SUPPORTED_LANGUAGES.map((l) => <option key={l.code} value={l.code}>{l.label}</option>)}
        </select>
      </div>
      <p className="text-xs text-gray-400 mb-2">
        Mock Meta WhatsApp Cloud API integration - real credentials aren't accessible for this build,
        so this simulates the exact bot conversation contract (Section 9).
      </p>

      <div className="flex-1 bg-[#e5ddd5] rounded-xl p-3 overflow-y-auto space-y-2">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.from === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-lg px-3 py-2 text-sm whitespace-pre-wrap ${
                m.from === "user" ? "bg-green-200" : "bg-white"
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
        {busy && <div className="text-xs text-gray-500">Bot is typing...</div>}
      </div>

      <form onSubmit={handleSend} className="flex gap-2 mt-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type or paste the suspicious message..."
          className="flex-1 border rounded-full px-4 py-2 text-sm"
        />
        <button disabled={busy} className="bg-green-600 text-white rounded-full px-4 py-2 text-sm font-semibold disabled:opacity-60">
          Send
        </button>
      </form>
    </div>
  );
}
