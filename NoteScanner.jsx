import React, { useState } from "react";
import { scanNote } from "../../api/client.js";

export default function NoteScanner() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);

  const handleFile = (e) => {
    const f = e.target.files[0];
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
    setResult(null);
  };

  const handleScan = async () => {
    if (!file) return;
    setBusy(true);
    try {
      const res = await scanNote(file);
      setResult(res.data);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="max-w-md mx-auto p-4 space-y-4">
      <h1 className="text-lg font-bold text-gray-800">Note Scanner</h1>
      <p className="text-sm text-gray-500">
        Take or upload a clear, well-lit photo of the note. Confidence improves with sharper images.
      </p>

      <div className="bg-white rounded-xl shadow p-4 flex flex-col items-center gap-3">
        <div className="w-full h-48 border-2 border-dashed border-shield/40 rounded-lg flex items-center justify-center overflow-hidden bg-gray-50">
          {preview ? (
            <img src={preview} alt="note preview" className="object-contain h-full" />
          ) : (
            <span className="text-gray-300 text-sm">Alignment guide - align note within frame</span>
          )}
        </div>
        <input type="file" accept="image/*" capture="environment" onChange={handleFile} className="text-sm" />
        <button
          onClick={handleScan}
          disabled={!file || busy}
          className="w-full bg-shield text-white rounded-lg py-2 font-semibold disabled:opacity-60"
        >
          {busy ? "Analyzing..." : "Verify Note"}
        </button>
      </div>

      {result && (
        <div
          className={`rounded-xl p-4 text-white ${
            result.verdict === "genuine" ? "bg-risk-low" : "bg-risk-high"
          }`}
        >
          <p className="font-bold text-lg">
            {result.verdict === "genuine" ? "✅ Likely Genuine" : "⚠️ Suspected Fake"}
          </p>
          <p className="text-sm opacity-90">Denomination: ₹{result.denomination}</p>
          <p className="text-sm opacity-90">Confidence: {(result.authenticity_confidence * 100).toFixed(1)}%</p>
          {result.failed_feature && (
            <p className="text-sm opacity-90 mt-1">Failed check: {result.failed_feature}</p>
          )}
        </div>
      )}
    </div>
  );
}
