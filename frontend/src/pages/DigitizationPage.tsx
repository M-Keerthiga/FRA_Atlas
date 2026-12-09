import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, FileUp, PlusCircle, ScanText, ShieldAlert } from "lucide-react";
import { api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { DistrictItem, StateItem } from "../types";

interface DocRow {
  id: number;
  claim_id?: number | null;
  original_filename: string;
  file_type: string;
  page_count?: number | null;
  detected_language?: string | null;
  ocr_engine?: string | null;
  ocr_status: string;
  extracted_text?: string | null;
  translated_text?: string | null;
  target_language?: string | null;
  extraction_confidence?: number | null;
  extracted_fields: Record<string, unknown>;
  verified_fields?: Record<string, unknown> | null;
  warnings: string[];
  verification_status: string;
  created_at?: string | null;
}

export const DigitizationPage: React.FC = () => {
  const { canWrite } = useAuth();
  const { pushToast } = useToast();

  const [docs, setDocs] = useState<DocRow[]>([]);
  const [selected, setSelected] = useState<DocRow | null>(null);
  const [file, setFile] = useState<File | null>(null);
  const [targetLang, setTargetLang] = useState("en");
  const [useAi, setUseAi] = useState(true);
  const [uploading, setUploading] = useState(false);

  // Editable verified fields
  const [editClaimType, setEditClaimType] = useState("IFR");
  const [editApplicant, setEditApplicant] = useState("");
  const [editCategory, setEditCategory] = useState("FDST");
  const [editAreaHa, setEditAreaHa] = useState("");
  const [editSurvey, setEditSurvey] = useState("");
  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [stateId, setStateId] = useState("");
  const [districtId, setDistrictId] = useState("");

  const loadDocs = useCallback(async () => {
    try {
      const res = await api.get<{ items: DocRow[] }>("/api/documents");
      setDocs(res.data.items || []);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  }, [pushToast]);

  useEffect(() => {
    loadDocs();
    api.get<{ items: StateItem[] }>("/api/states").then((r) => setStates(r.data.items || []));
    api.get<{ items: DistrictItem[] }>("/api/districts").then((r) => setDistricts(r.data.items || []));
  }, [loadDocs]);

  const selectDoc = (d: DocRow) => {
    setSelected(d);
    const src = d.verified_fields || d.extracted_fields || {};
    setEditClaimType(String(src.claim_type || "IFR"));
    setEditApplicant(String(src.applicant_name || ""));
    setEditCategory(String(src.claimant_category || "FDST"));
    setEditAreaHa(src.land_area_claimed_ha != null ? String(src.land_area_claimed_ha) : "");
    setEditSurvey(String(src.survey_number || ""));
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      pushToast("Select a PDF, image (PNG/JPG/TIFF), or DOCX file first.", "error");
      return;
    }
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("target_language", targetLang);
      form.append("use_ai_refinement", String(useAi));

      const res = await api.post<DocRow>("/api/documents/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      pushToast(`OCR complete: ${res.data.original_filename} (${res.data.extraction_confidence ?? 0}% conf)`, "success");
      setFile(null);
      await loadDocs();
      selectDoc(res.data);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    } finally {
      setUploading(false);
    }
  };

  const verifyFields = async () => {
    if (!selected) return;
    try {
      const res = await api.post<DocRow>(`/api/documents/${selected.id}/verify`, {
        verified_fields: {
          ...selected.extracted_fields,
          claim_type: editClaimType,
          applicant_name: editApplicant,
          claimant_category: editCategory,
          land_area_claimed_ha: editAreaHa ? Number(editAreaHa) : null,
          survey_number: editSurvey || null,
        },
        translated_text: selected.translated_text,
      });
      pushToast("Extracted fields verified by officer.", "success");
      await loadDocs();
      selectDoc(res.data);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const createClaimFromDoc = async () => {
    if (!selected) return;
    try {
      const form = new FormData();
      if (stateId) form.append("state_id", stateId);
      if (districtId) form.append("district_id", districtId);

      const res = await api.post<{ claim_number: string }>(`/api/documents/${selected.id}/create-claim`, form);
      pushToast(`Created & evaluated FRA Claim ${res.data.claim_number} from OCR document!`, "success");
      await loadDocs();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  return (
    <div className="page-container">
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <ScanText size={18} color="#00d6b5" />
            <span>Multilingual OCR & FRA Form Digitization Pipeline</span>
          </div>
          <span className="badge badge-teal">OpenCV + Tesseract (124 Langs) + pdfplumber + Ollama</span>
        </div>

        {!canWrite && (
          <div className="warn-banner" style={{ marginBottom: 12 }}>
            Sign in with an Officer or Gram Sabha FRC account to upload, verify, or convert digitized documents into FRA claims.
          </div>
        )}

        <form onSubmit={handleUpload} style={{ display: "grid", gridTemplateColumns: "1.6fr 1fr auto auto", gap: 10, alignItems: "end" }}>
          <div>
            <label className="field-label">Upload Scanned FRA Form / Evidence (PDF, PNG, JPG, TIF, DOCX)</label>
            <input
              type="file"
              className="input-dark"
              accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.docx"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </div>
          <div>
            <label className="field-label">Target Translation Language</label>
            <select className="select-dark" value={targetLang} onChange={(e) => setTargetLang(e.target.value)}>
              <option value="en">English (en)</option>
              <option value="hi">Hindi (hi)</option>
              <option value="or">Odia (or)</option>
            </select>
          </div>
          <label style={{ display: "flex", alignItems: "center", gap: 6, paddingBottom: 8 }}>
            <input type="checkbox" checked={useAi} onChange={(e) => setUseAi(e.target.checked)} />
            <span>Ollama JSON Refine</span>
          </label>
          <button type="submit" className="btn btn-primary" disabled={!canWrite || uploading}>
            <FileUp size={14} /> {uploading ? "Extracting..." : "Upload & Digitize"}
          </button>
        </form>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: selected ? "1fr 1.3fr" : "1fr", gap: 14 }}>
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">Digitized Document Queue ({docs.length})</span>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>File</th>
                  <th>Lang</th>
                  <th>Conf %</th>
                  <th>Status</th>
                  <th>Claim</th>
                </tr>
              </thead>
              <tbody>
                {docs.map((d) => (
                  <tr key={d.id} onClick={() => selectDoc(d)} style={{ cursor: "pointer" }}>
                    <td><strong>{d.original_filename}</strong></td>
                    <td>{d.detected_language || "—"}</td>
                    <td>{d.extraction_confidence != null ? `${d.extraction_confidence}%` : "NA"}</td>
                    <td>
                      <span className={`badge ${d.verification_status === "verified" ? "badge-green" : "badge-amber"}`}>
                        {d.verification_status}
                      </span>
                    </td>
                    <td>{d.claim_id ? `#${d.claim_id}` : "Unlinked"}</td>
                  </tr>
                ))}
                {docs.length === 0 && (
                  <tr>
                    <td colSpan={5} style={{ color: "var(--text-secondary)" }}>No documents uploaded yet.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {selected && (
          <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="panel-header">
              <span className="panel-title">{selected.original_filename} ({selected.ocr_engine})</span>
              <span className="badge badge-teal">
                {selected.detected_language} | {selected.extraction_confidence ?? 0}% conf
              </span>
            </div>

            {selected.warnings.length > 0 && (
              <div className="warn-banner" style={{ fontSize: 11 }}>
                <ShieldAlert size={13} /> {selected.warnings.join(" ")}
              </div>
            )}

            <div>
              <label className="field-label">Raw Extracted OCR Text</label>
              <textarea className="textarea-dark" rows={5} readOnly value={selected.extracted_text || ""} />
            </div>

            {selected.translated_text && (
              <div>
                <label className="field-label">Translated Text ({selected.target_language})</label>
                <textarea className="textarea-dark" rows={4} readOnly value={selected.translated_text} />
              </div>
            )}

            <div className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
              <div style={{ fontWeight: 700, color: "#00d6b5", marginBottom: 8 }}>Verify Structured FRA Fields</div>
              <div className="form-grid">
                <div>
                  <label className="field-label">Claim Type</label>
                  <select className="select-dark" value={editClaimType} onChange={(e) => setEditClaimType(e.target.value)}>
                    <option value="IFR">IFR</option>
                    <option value="CR">CR</option>
                    <option value="CFR">CFR</option>
                  </select>
                </div>
                <div>
                  <label className="field-label">Applicant Name</label>
                  <input className="input-dark" value={editApplicant} onChange={(e) => setEditApplicant(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">Category</label>
                  <select className="select-dark" value={editCategory} onChange={(e) => setEditCategory(e.target.value)}>
                    <option value="FDST">FDST</option>
                    <option value="OTFD">OTFD</option>
                    <option value="PVTG">PVTG</option>
                    <option value="Community">Community</option>
                  </select>
                </div>
                <div>
                  <label className="field-label">Land Area (Ha)</label>
                  <input className="input-dark" type="number" step="0.01" value={editAreaHa} onChange={(e) => setEditAreaHa(e.target.value)} />
                </div>
                <div>
                  <label className="field-label">Survey / Plot No.</label>
                  <input className="input-dark" value={editSurvey} onChange={(e) => setEditSurvey(e.target.value)} />
                </div>
              </div>

              <div className="form-grid" style={{ marginTop: 10 }}>
                <select className="select-dark" value={stateId} onChange={(e) => setStateId(e.target.value)}>
                  <option value="">Resolve State automatically (or pick)</option>
                  {states.map((s) => (
                    <option key={s.id} value={s.id}>{s.name}</option>
                  ))}
                </select>
                <select className="select-dark" value={districtId} onChange={(e) => setDistrictId(e.target.value)}>
                  <option value="">Resolve District automatically (or pick)</option>
                  {districts.map((d) => (
                    <option key={d.id} value={d.id}>{d.name}</option>
                  ))}
                </select>
              </div>

              {canWrite && (
                <div style={{ display: "flex", gap: 8, marginTop: 10, flexWrap: "wrap" }}>
                  <button type="button" className="btn btn-sm" onClick={verifyFields}>
                    <CheckCircle2 size={13} /> Save & Verify Fields
                  </button>
                  {!selected.claim_id && (
                    <button type="button" className="btn btn-primary btn-sm" onClick={createClaimFromDoc}>
                      <PlusCircle size={13} /> Create Evaluated Claim from Document
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
