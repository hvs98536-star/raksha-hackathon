import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { listIncidents } from "../../api/client.js";
import RiskBadge from "../../components/RiskBadge.jsx";
import { useAuth } from "../../context/AuthContext.jsx";

export default function Home() {
  const [incidents, setIncidents] = useState([]);
  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    listIncidents().then((res) => setIncidents(res.data)).catch(() => {});
  }, []);

  return (
    <div className="max-w-md mx-auto p-4 space-y-4">
      <h1 className="text-xl font-bold text-gray-800">Hi{user?.display_name ? `, ${user.display_name}` : ""} 👋</h1>
      <p className="text-gray-500 text-sm">Stay a step ahead of digital arrest scams and fake notes.</p>

      <button
        onClick={() => navigate("/live-call")}
        className="w-full bg-shield text-white rounded-xl p-5 text-left shadow hover:bg-shield-dark transition"
      >
        <div className="text-2xl mb-1">📞</div>
        <div className="font-semibold text-lg">I got a suspicious call</div>
        <div className="text-sm text-white/80">Start live risk monitoring for this call</div>
      </button>

      <button
        onClick={() => navigate("/note-scanner")}
        className="w-full bg-white border-2 border-shield text-shield rounded-xl p-5 text-left shadow hover:bg-shield/5 transition"
      >
        <div className="text-2xl mb-1">💵</div>
        <div className="font-semibold text-lg">Scan a Note</div>
        <div className="text-sm text-shield/70">Verify currency authenticity with your camera</div>
      </button>

      <button
        onClick={() => navigate("/whatsapp-bot")}
        className="w-full bg-green-600 text-white rounded-xl p-5 text-left shadow hover:bg-green-700 transition"
      >
        <div className="text-2xl mb-1">💬</div>
        <div className="font-semibold text-lg">Forward a Message</div>
        <div className="text-sm text-white/80">Get an instant risk verdict via WhatsApp Bot</div>
      </button>

      <div>
        <h2 className="font-semibold text-gray-700 mt-6 mb-2">Recent Activity</h2>
        {incidents.length === 0 && <p className="text-gray-400 text-sm">No incidents yet.</p>}
        <div className="space-y-2">
          {incidents.slice(0, 5).map((inc) => (
            <button
              key={inc.incident_id}
              onClick={() => navigate(`/risk-alert/${inc.incident_id}`)}
              className="w-full flex items-center justify-between bg-white rounded-lg p-3 shadow-sm text-left"
            >
              <div>
                <div className="text-sm font-medium text-gray-700 capitalize">{inc.channel} · {inc.status}</div>
                <div className="text-xs text-gray-400">{new Date(inc.created_at).toLocaleString()}</div>
              </div>
              {inc.risk && <RiskBadge band={inc.risk.risk_band} score={inc.risk.final_risk_score} />}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
