import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { getIncident, generateComplaint, uploadEvidence } from "../../api/client.js";
import RiskBadge from "../../components/RiskBadge.jsx";

export default function ReportGenerator() {
  const { incidentId } = useParams();
  const [incident, setIncident] = useState(null);
  const [complaint, setComplaint] = useState(null);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const apiBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

  useEffect(() => {
    getIncident(incidentId).then((res) => setIncident(res.data));
  }, [incidentId]);

  const handleUpload = async () => {
    if (!file) return;
    setBusy(true);
    try {
      await uploadEvidence(incidentId, "screenshot", file);
      setMessage("Evidence attached.");
      setFile(null);
    } finally {
      setBusy(false);
    }
  };

  const handleGenerate = async () => {
    setBusy(true);
    try {
      const res = await generateComplaint(incidentId);
      setComplaint(res.data);
    } finally {
      setBusy(false);
    }
  };

  if (!incident) return <div className="p-8 text-center text-gray-400">Loading...</div>;

  return (
    <div className="max-w-md mx-auto p-4 space-y-4">
      <h1 className="text-lg font-bold text-gray-800">Report Generator</h1>
      <p className="text-sm text-gray-500">
        Auto-filled NCRP-style complaint form. This uses a clearly-labeled pilot integration -
        the real NCRP portal isn't publicly API-accessible for hackathons (Section 9 of the blueprint).
      </p>

      <div className="bg-white rounded-xl shadow p-4 space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-500">Incident</span>
          <span className="text-sm font-mono">{incident.incident_id.slice(0, 8)}...</span>
        </div>
        {incident.risk && (
          <div className="flex justify-between items-center">
            <span className="text-sm text-gray-500">Risk</span>
            <RiskBadge band={incident.risk.risk_band} score={incident.risk.final_risk_score} />
          </div>
        )}
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-500">Channel</span>
          <span className="text-sm capitalize">{incident.channel}</span>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow p-4 space-y-3">
        <p className="font-semibold text-sm text-gray-700">Attach Evidence</p>
        <input type="file" onChange={(e) => setFile(e.target.files[0])} className="text-sm" />
        <button
          onClick={handleUpload}
          disabled={!file || busy}
          className="w-full bg-gray-100 text-gray-700 rounded-lg py-2 text-sm font-medium disabled:opacity-50"
        >
          Upload Evidence
        </button>
        {message && <p className="text-green-600 text-xs">{message}</p>}
      </div>

      {!complaint ? (
        <button
          onClick={handleGenerate}
          disabled={busy}
          className="w-full bg-shield text-white rounded-xl py-3 font-semibold disabled:opacity-60"
        >
          {busy ? "Generating..." : "One-Tap: Generate & Submit Complaint"}
        </button>
      ) : (
        <div className="bg-green-50 border border-green-200 rounded-xl p-4 space-y-2">
          <p className="text-green-800 font-semibold">Complaint Filed ✅</p>
          <p className="text-sm text-green-700">Reference: {complaint.reference_number}</p>
          <p className="text-xs text-green-600">Status: {complaint.ncrp_mock_status}</p>
          <a
            href={`${apiBase}/${complaint.pdf_path?.replace(/^\.\//, "")}`}
            target="_blank"
            rel="noreferrer"
            className="inline-block mt-2 text-sm underline text-green-800"
          >
            Download PDF copy
          </a>
        </div>
      )}
    </div>
  );
}
