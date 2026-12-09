import React, { useCallback, useEffect, useState } from "react";
import { Plus, Trash2, Users } from "lucide-react";
import { api, extractApiError } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { DistrictItem, StateItem } from "../types";

interface CommunityRow {
  id: number;
  name: string;
  community_type: string;
  clan_name?: string | null;
  households_count?: number | null;
  population?: number | null;
  primary_livelihood?: string | null;
  forest_dependence_notes?: string | null;
  cfr_area_ha?: number | null;
  is_pvtg: boolean;
  state_id?: number | null;
  district_id?: number | null;
}

export const CommunitiesPage: React.FC = () => {
  const { canWrite, isAdmin } = useAuth();
  const { pushToast } = useToast();
  const [items, setItems] = useState<CommunityRow[]>([]);
  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [filterType, setFilterType] = useState("");

  // Create form
  const [name, setName] = useState("");
  const [ctype, setCtype] = useState("FDST");
  const [clan, setClan] = useState("");
  const [households, setHouseholds] = useState("");
  const [population, setPopulation] = useState("");
  const [livelihood, setLivelihood] = useState("");
  const [cfrArea, setCfrArea] = useState("");
  const [isPvtg, setIsPvtg] = useState(false);
  const [stateId, setStateId] = useState("");
  const [districtId, setDistrictId] = useState("");

  const loadCommunities = useCallback(async () => {
    try {
      const res = await api.get<{ items: CommunityRow[] }>("/api/communities", {
        params: { community_type: filterType || undefined },
      });
      setItems(res.data.items || []);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  }, [filterType, pushToast]);

  useEffect(() => {
    loadCommunities();
    api.get<{ items: StateItem[] }>("/api/states").then((r) => setStates(r.data.items || []));
    api.get<{ items: DistrictItem[] }>("/api/districts").then((r) => setDistricts(r.data.items || []));
  }, [loadCommunities]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/communities", {
        name,
        community_type: ctype,
        clan_name: clan || null,
        households_count: households ? Number(households) : null,
        population: population ? Number(population) : null,
        primary_livelihood: livelihood || null,
        cfr_area_ha: cfrArea ? Number(cfrArea) : null,
        is_pvtg: isPvtg,
        state_id: stateId ? Number(stateId) : null,
        district_id: districtId ? Number(districtId) : null,
      });
      pushToast("Community profile saved.", "success");
      setName("");
      setClan("");
      setHouseholds("");
      setPopulation("");
      setLivelihood("");
      setCfrArea("");
      loadCommunities();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/api/communities/${id}`);
      pushToast("Community removed.", "info");
      loadCommunities();
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  return (
    <div className="page-container">
      <div className="panel" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 18, display: "flex", alignItems: "center", gap: 8 }}>
            <Users size={18} color="#00d6b5" />
            Tribal, PVTG & Forest-Dependent Communities Registry ({items.length})
          </h1>
          <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
            Verified FDST, PVTG, and OTFD community profiles supporting Community Rights (CR) and CFR claims.
          </div>
        </div>
        <select className="select-dark" style={{ width: 220 }} value={filterType} onChange={(e) => setFilterType(e.target.value)}>
          <option value="">All Community Types</option>
          <option value="FDST">FDST (Scheduled Tribe)</option>
          <option value="PVTG">PVTG</option>
          <option value="OTFD">OTFD (Other Traditional Forest Dweller)</option>
        </select>
      </div>

      {canWrite && (
        <form onSubmit={handleCreate} className="panel" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          <div style={{ fontWeight: 700, color: "#00d6b5" }}>Register Verified Community Profile</div>
          <div className="form-grid">
            <input className="input-dark" required placeholder="Community / Tribe Name *" value={name} onChange={(e) => setName(e.target.value)} />
            <select className="select-dark" value={ctype} onChange={(e) => setCtype(e.target.value)}>
              <option value="FDST">FDST</option>
              <option value="PVTG">PVTG</option>
              <option value="OTFD">OTFD</option>
            </select>
            <input className="input-dark" placeholder="Clan / Sub-group" value={clan} onChange={(e) => setClan(e.target.value)} />
            <input className="input-dark" type="number" placeholder="Households" value={households} onChange={(e) => setHouseholds(e.target.value)} />
            <input className="input-dark" type="number" placeholder="Population" value={population} onChange={(e) => setPopulation(e.target.value)} />
            <input className="input-dark" placeholder="Primary Livelihood (e.g. MFP / Agriculture)" value={livelihood} onChange={(e) => setLivelihood(e.target.value)} />
            <input className="input-dark" type="number" step="0.1" placeholder="CFR Area (Ha)" value={cfrArea} onChange={(e) => setCfrArea(e.target.value)} />
            <select className="select-dark" value={stateId} onChange={(e) => setStateId(e.target.value)}>
              <option value="">State (Optional)</option>
              {states.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </select>
            <select className="select-dark" value={districtId} onChange={(e) => setDistrictId(e.target.value)}>
              <option value="">District (Optional)</option>
              {districts.map((d) => (
                <option key={d.id} value={d.id}>{d.name}</option>
              ))}
            </select>
            <label style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <input type="checkbox" checked={isPvtg} onChange={(e) => setIsPvtg(e.target.checked)} />
              <span>PVTG Priority Group</span>
            </label>
          </div>
          <div>
            <button type="submit" className="btn btn-primary btn-sm">
              <Plus size={13} /> Save Community
            </button>
          </div>
        </form>
      )}

      <div className="panel">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Community Name</th>
                <th>Type</th>
                <th>Clan</th>
                <th>Households</th>
                <th>Population</th>
                <th>Primary Livelihood</th>
                <th>CFR (Ha)</th>
                {isAdmin && <th>Action</th>}
              </tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td><strong>{c.name}</strong> {c.is_pvtg && <span className="badge badge-red">PVTG</span>}</td>
                  <td><span className="badge badge-teal">{c.community_type}</span></td>
                  <td>{c.clan_name || "—"}</td>
                  <td>{c.households_count ?? "NA"}</td>
                  <td>{c.population ?? "NA"}</td>
                  <td>{c.primary_livelihood || "—"}</td>
                  <td>{c.cfr_area_ha ?? "NA"}</td>
                  {isAdmin && (
                    <td>
                      <button type="button" className="btn btn-danger btn-sm" onClick={() => handleDelete(c.id)}>
                        <Trash2 size={12} />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
              {items.length === 0 && (
                <tr>
                  <td colSpan={isAdmin ? 8 : 7} style={{ color: "var(--text-secondary)" }}>
                    No community records entered yet. Officers can register verified community profiles above.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
