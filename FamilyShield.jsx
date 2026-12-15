import React, { useEffect, useState } from "react";
import { getMe, updateProfile } from "../../api/client.js";
import { SUPPORTED_LANGUAGES } from "../../constants.js";

export default function FamilyShield() {
  const [contact, setContact] = useState("");
  const [language, setLanguage] = useState("en");
  const [consent, setConsent] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getMe().then((res) => setLanguage(res.data.preferred_language || "en"));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    if (!consent) return;
    await updateProfile({
      preferred_language: language,
      family_shield_contact: contact || undefined,
    });
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="max-w-md mx-auto p-4 space-y-4">
      <h1 className="text-lg font-bold text-gray-800">Family Shield Settings</h1>
      <p className="text-sm text-gray-500">
        Raksha Shield will notify this trusted contact automatically if a live scam is detected.
      </p>

      <form onSubmit={handleSave} className="bg-white rounded-xl shadow p-4 space-y-4">
        <div>
          <label className="text-sm font-medium text-gray-700">Trusted Contact Phone</label>
          <input
            type="tel"
            value={contact}
            onChange={(e) => setContact(e.target.value)}
            placeholder="+91 90000 00000"
            className="w-full mt-1 border rounded-lg px-3 py-2"
          />
          <p className="text-xs text-gray-400 mt-1">Stored as a one-way hash, never in plain text.</p>
        </div>

        <div>
          <label className="text-sm font-medium text-gray-700">Preferred Language</label>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="w-full mt-1 border rounded-lg px-3 py-2"
          >
            {SUPPORTED_LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>{l.label}</option>
            ))}
          </select>
        </div>

        <label className="flex items-start gap-2 text-sm text-gray-600">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1" />
          I consent to Raksha Shield listening during flagged calls (on-device first, revocable anytime),
          in line with DPDP Act 2023 principles.
        </label>

        <button
          disabled={!consent}
          className="w-full bg-shield text-white rounded-lg py-2 font-semibold disabled:opacity-50"
        >
          Save Settings
        </button>
        {saved && <p className="text-green-600 text-sm text-center">Saved!</p>}
      </form>
    </div>
  );
}
