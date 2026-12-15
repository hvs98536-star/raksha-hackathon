import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getIncident, updateIncidentStatus } from "../../api/client.js";

const BAND_STYLES = {
  high: "bg-risk-high",
  medium: "bg-risk-medium",
  low: "bg-risk-low",
};

export default function RiskAlert() {
  const { incidentId } = useParams();
  const [incident, setIncident] = useState(null);
  const navigate = useNavigate();

  const load = () => {
    getIncident(incidentId).then((res) => setIncident(res.data)).catch(() => {});
  };

  useEffect(() => { load(); }, [incidentId]);

  if (!incident) {
    return <div className="p-8 text-center text-gray-400">Loading assessment...</div>;
  }

  const band = incident.risk?.risk_band || "low";

  const markFalseAlarm = async () => {
    await updateIncidentStatus(incidentId, "false_alarm");
    load();
  };

  return (
    <div className={`min-h-screen ${BAND_STYLES[band]} text-white flex flex-col`}>
      <div className="flex-1 flex flex-col items-center justify-center px-6 text-center">
        <div className="text-6xl mb-4">{band === "high" ? "🚨" : band === "medium" ? "⚠️" : "✅"}</div>
        <h1 className="text-2xl font-bold mb-2">{band.toUpperCase()} RISK</h1>
        <p className="text-white/90 mb-6">{incident.risk?.advisory_message}</p>

        {incident.risk?.matched_signals?.length > 0 && (
          <div className="bg-white/10 rounded-lg p-4 text-left w-full max-w-sm mb-6">
            <p className="font-semibold mb-2">Why this was flagged:</p>
            <ul className="list-disc list-inside text-sm space-y-1">
              {incident.risk.matched_signals.map((s, i) => <li key={i}>{s}</li>)}
            </ul>
          </div>
        )}
      </div>

      <div className="p-6 space-y-3 bg-black/10">
        <button
          onClick={() => navigate(`/report/${incidentId}`)}
          className="w-full bg-white text-gray-900 font-semibold rounded-xl py-3"
        >
          📝 Report Now (one-tap NCRP complaint)
        </button>
        <button
          onClick={() => navigate("/family-shield")}
          className="w-full bg-white/20 font-semibold rounded-xl py-3"
        >
          👨‍👩‍👧 Notify Family Shield Contact
        </button>
        <button
          onClick={markFalseAlarm}
          className="w-full text-white/80 underline text-sm py-2"
        >
          This was a false alarm
        </button>
      </div>
    </div>
  );
}
