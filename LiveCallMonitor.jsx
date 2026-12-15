import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { scoreTranscript } from "../../api/client.js";
import RiskBadge from "../../components/RiskBadge.jsx";

// NOTE: Real on-device mic capture + streaming ASR (Section 7 sequence diagram:
// Mic Capture -> Speech-to-Text -> rolling 15s transcript windows) requires
// native mobile audio APIs. This screen simulates that rolling-window behavior
// with manually entered/pasted transcript chunks so the exact same
// /api/incidents/score contract can be demoed end-to-end in a browser.
export default function LiveCallMonitor() {
  const [incidentId, setIncidentId] = useState(null);
  const [chunkText, setChunkText] = useState("");
  const [transcriptLog, setTranscriptLog] = useState([]);
  const [risk, setRisk] = useState(null);
  const [callerNumber, setCallerNumber] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  const submitChunk = async (e) => {
    e.preventDefault();
    if (!chunkText.trim()) return;
    setBusy(true);
    try {
      const res = await scoreTranscript({
        incident_id: incidentId,
        channel: "app",
        text: chunkText,
        caller_number: callerNumber || undefined,
      });
      setIncidentId(res.data.incident_id);
      setTranscriptLog((prev) => [...prev, chunkText]);
      setRisk(res.data.risk);
      setChunkText("");

      if (res.data.risk.risk_band === "high") {
        navigate(`/risk-alert/${res.data.incident_id}`);
      }
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-md mx-auto p-4 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-bold text-gray-800">Live Call Monitor</h1>
        {risk && <RiskBadge band={risk.risk_band} score={risk.final_risk_score} />}
      </div>
      <p className="text-xs text-gray-400">
        Consented listening mode. Paste/type what the caller is saying as it happens - Raksha Shield
        scores each rolling window in real time, same as on-device streaming ASR would.
      </p>

      <input
        placeholder="Caller number (optional)"
        value={callerNumber}
        onChange={(e) => setCallerNumber(e.target.value)}
        className="w-full border rounded-lg px-3 py-2 text-sm"
      />

      <div className="bg-white rounded-xl shadow p-3 h-52 overflow-y-auto space-y-2">
        {transcriptLog.length === 0 && <p className="text-gray-300 text-sm">Transcript will appear here...</p>}
        {transcriptLog.map((line, idx) => (
          <p key={idx} className="text-sm text-gray-600 border-b pb-1">{line}</p>
        ))}
      </div>

      <form onSubmit={submitChunk} className="flex gap-2">
        <input
          value={chunkText}
          onChange={(e) => setChunkText(e.target.value)}
          placeholder="e.g. This is CBI, do not hang up..."
          className="flex-1 border rounded-lg px-3 py-2 text-sm"
        />
        <button
          disabled={busy}
          className="bg-shield text-white px-4 py-2 rounded-lg font-semibold disabled:opacity-60"
        >
          Send
        </button>
      </form>

      {risk && (
        <div className="bg-white rounded-xl shadow p-4 space-y-2">
          <p className="text-sm text-gray-600">Matched signals:</p>
          <ul className="list-disc list-inside text-sm text-gray-700">
            {risk.matched_signals.length === 0 && <li className="text-gray-400 list-none">None yet</li>}
            {risk.matched_signals.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}

      {incidentId && (
        <button
          onClick={() => navigate(`/risk-alert/${incidentId}`)}
          className="w-full bg-gray-100 text-gray-700 rounded-lg py-2 text-sm font-medium"
        >
          View full risk assessment →
        </button>
      )}
    </div>
  );
}
