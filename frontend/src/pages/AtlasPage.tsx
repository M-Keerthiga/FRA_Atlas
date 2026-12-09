import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  Activity,
  Bot,
  ChevronDown,
  ChevronRight,
  Compass,
  Download,
  FileText,
  Filter,
  Layers,
  MapPin,
  Mountain,
  Printer,
  RotateCcw,
  Ruler,
  ScanSearch,
  Sparkles,
  Trees,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AtlasMap, LayerFeatureCollection, MapToolMode } from "../components/AtlasMap";
import { API_ORIGIN, api, extractApiError } from "../services/api";
import { useRealtime } from "../contexts/RealtimeContext";
import { useToast } from "../contexts/ToastContext";
import { BlockItem, ClaimItem, DashboardSummary, DistrictItem, StateItem, VillageItem } from "../types";

interface LayerMeta {
  id: string;
  label: string;
  group: string;
  feature_count: number;
  availability: string;
}

interface AnalyticsOverview {
  top_states: Array<{ name: string; total_titles: number; total_received: number }>;
  claims_by_type: Array<{ type: string; count: number }>;
  land_use: { available: boolean; source: string; items: Array<{ name: string; value: number }> };
  recent_activities: Array<{ id: number; action: string; entity_type: string; username: string; created_at?: string }>;
}

interface AiInsightData {
  advisory_only: boolean;
  human_verification_required: boolean;
  statutory_safeguard: string;
  model: string;
  fallback_used: boolean;
  narrative?: string | null;
  insights: Array<{ category: string; severity: string; text: string }>;
}

interface SchemeRow {
  id: number;
  scheme_code: string;
  name: string;
  ministry?: string;
  department: string;
  beneficiary_category: string;
  benefits?: string;
}

const PIE_COLORS = ["#10b981", "#f59e0b", "#38bdf8", "#a855f7", "#64748b"];

export const AtlasPage: React.FC = () => {
  const { t } = useTranslation();
  const { pushToast } = useToast();
  const { claimsVersion } = useRealtime();

  // Geo dropdown cascade
  const [states, setStates] = useState<StateItem[]>([]);
  const [districts, setDistricts] = useState<DistrictItem[]>([]);
  const [blocks, setBlocks] = useState<BlockItem[]>([]);
  const [villages, setVillages] = useState<VillageItem[]>([]);
  const [selectedStateId, setSelectedStateId] = useState<string>("");
  const [selectedDistrictId, setSelectedDistrictId] = useState<string>("");
  const [selectedBlockId, setSelectedBlockId] = useState<string>("");
  const [selectedVillageId, setSelectedVillageId] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState("");

  // Applied filter params
  const [appliedFilter, setAppliedFilter] = useState<{
    state_id?: number;
    district_id?: number;
    block_id?: number;
    village_id?: number;
  }>({});

  // Map view & layers (3D topographic terrain enabled by default)
  const [viewMode, setViewMode] = useState<"2d" | "3d">("3d");
  const [layerCatalog, setLayerCatalog] = useState<LayerMeta[]>([]);
  const [enabledLayers, setEnabledLayers] = useState<Record<string, boolean>>({
    states: true,
    districts: true,
    blocks: true,
    villages: true,
    claims_ifr: true,
    claims_cr: true,
    claims_cfr: true,
    forest_cover: true,
    agriculture: false,
    water_body: false,
    settlement: false,
    lulc: false,
    road_infrastructure: false,
    elevation_sample: false,
  });
  const [fraGroupOpen, setFraGroupOpen] = useState(true);
  const [layerData, setLayerData] = useState<Record<string, LayerFeatureCollection>>({});
  const [focusCoords, setFocusCoords] = useState<[number, number] | null>(null);
  const [focusZoom, setFocusZoom] = useState<number>(4.5);
  const [focusBounds, setFocusBounds] = useState<[number, number, number, number] | null>(null);
  const [selectedBoundary, setSelectedBoundary] = useState<GeoJSON.Feature | null>(null);
  const [loadingScope, setLoadingScope] = useState(false);

  // Interactive GIS tools
  const [toolMode, setToolMode] = useState<MapToolMode>("none");
  const [measureCoords, setMeasureCoords] = useState<number[][]>([]);
  const [measureResult, setMeasureResult] = useState<Record<string, unknown> | null>(null);
  const [elevationData, setElevationData] = useState<{
    available: boolean;
    source?: string;
    points: Array<{ name: string; elevation_m: number }>;
    message?: string;
  }>({ available: false, points: [] });
  const [showLegend, setShowLegend] = useState(true);

  // Right intelligence panel + bottom charts
  const [activeTab, setActiveTab] = useState<"overview" | "fra" | "resources" | "schemes" | "insights">("overview");
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [claims, setClaims] = useState<ClaimItem[]>([]);
  const [schemes, setSchemes] = useState<SchemeRow[]>([]);
  const [insights, setInsights] = useState<AiInsightData | null>(null);
  const [insightQuestion, setInsightQuestion] = useState("");
  const [askingAi, setAskingAi] = useState(false);

  // Boundary & scope loader
  const loadScopeBoundary = useCallback(
    async (scope: {
      state_id?: number;
      district_id?: number;
      block_id?: number;
      village_id?: number;
    }) => {
      setLoadingScope(true);
      try {
        const res = await api.get<{
          level: string;
          id: number | null;
          name: string;
          display_name: string;
          bbox: [number, number, number, number];
          center: [number, number];
          zoom: number;
          geojson: GeoJSON.Feature | null;
        }>("/api/gis/boundary", { params: scope });

        if (res.data) {
          if (res.data.bbox && res.data.bbox.length === 4) {
            setFocusBounds(res.data.bbox);
          }
          if (res.data.center && res.data.center.length === 2) {
            setFocusCoords(res.data.center);
          }
          if (res.data.zoom) {
            setFocusZoom(res.data.zoom);
          }
          setSelectedBoundary(res.data.geojson || null);
        }
      } catch (err) {
        console.warn("Failed to load scope boundary:", err);
      } finally {
        setLoadingScope(false);
      }
    },
    []
  );

  // Initial load of FRA-relevant states, layer catalog, schemes, and initial national scope
  useEffect(() => {
    api.get<{ items: StateItem[] }>("/api/states", { params: { fra_only: true } }).then((r) => setStates(r.data.items || []));
    api.get<{ items: LayerMeta[] }>("/api/gis/layers").then((r) => setLayerCatalog(r.data.items || []));
    api.get<{ items: SchemeRow[] }>("/api/schemes").then((r) => setSchemes(r.data.items || []));
    loadScopeBoundary({});
  }, [loadScopeBoundary]);

  // Reactive cascading handlers (only FRA-associated locations)
  const handleStateChange = useCallback(
    (stateId: string) => {
      setSelectedStateId(stateId);
      setSelectedDistrictId("");
      setSelectedBlockId("");
      setSelectedVillageId("");
      setBlocks([]);
      setVillages([]);

      if (stateId) {
        const sid = Number(stateId);
        api
          .get<{ items: DistrictItem[] }>("/api/districts", { params: { state_id: sid, fra_only: true } })
          .then((r) => setDistricts(r.data.items || []));
        setAppliedFilter({ state_id: sid });
        loadScopeBoundary({ state_id: sid });
      } else {
        setDistricts([]);
        setAppliedFilter({});
        loadScopeBoundary({});
      }
    },
    [loadScopeBoundary]
  );

  const handleDistrictChange = useCallback(
    (districtId: string) => {
      setSelectedDistrictId(districtId);
      setSelectedBlockId("");
      setSelectedVillageId("");
      setVillages([]);

      const sid = selectedStateId ? Number(selectedStateId) : undefined;
      if (districtId) {
        const did = Number(districtId);
        api
          .get<{ items: BlockItem[] }>("/api/blocks", { params: { district_id: did, fra_only: true } })
          .then((r) => setBlocks(r.data.items || []));
        setAppliedFilter({ state_id: sid, district_id: did });
        loadScopeBoundary({ state_id: sid, district_id: did });
      } else {
        setBlocks([]);
        setAppliedFilter({ state_id: sid });
        loadScopeBoundary({ state_id: sid });
      }
    },
    [selectedStateId, loadScopeBoundary]
  );

  const handleBlockChange = useCallback(
    (blockId: string) => {
      setSelectedBlockId(blockId);
      setSelectedVillageId("");

      const sid = selectedStateId ? Number(selectedStateId) : undefined;
      const did = selectedDistrictId ? Number(selectedDistrictId) : undefined;
      if (blockId) {
        const bid = Number(blockId);
        api
          .get<{ items: VillageItem[] }>("/api/villages", { params: { block_id: bid } })
          .then((r) => setVillages(r.data.items || []));
        setAppliedFilter({ state_id: sid, district_id: did, block_id: bid });
        loadScopeBoundary({ state_id: sid, district_id: did, block_id: bid });
      } else {
        setVillages([]);
        setAppliedFilter({ state_id: sid, district_id: did });
        loadScopeBoundary({ state_id: sid, district_id: did });
      }
    },
    [selectedStateId, selectedDistrictId, loadScopeBoundary]
  );

  const handleVillageChange = useCallback(
    (villageId: string) => {
      setSelectedVillageId(villageId);
      const sid = selectedStateId ? Number(selectedStateId) : undefined;
      const did = selectedDistrictId ? Number(selectedDistrictId) : undefined;
      const bid = selectedBlockId ? Number(selectedBlockId) : undefined;
      if (villageId) {
        const vid = Number(villageId);
        setAppliedFilter({ state_id: sid, district_id: did, block_id: bid, village_id: vid });
        loadScopeBoundary({ state_id: sid, district_id: did, block_id: bid, village_id: vid });
      } else {
        setAppliedFilter({ state_id: sid, district_id: did, block_id: bid });
        loadScopeBoundary({ state_id: sid, district_id: did, block_id: bid });
      }
    },
    [selectedStateId, selectedDistrictId, selectedBlockId, loadScopeBoundary]
  );

  const resetFilters = useCallback(() => {
    setSelectedStateId("");
    setSelectedDistrictId("");
    setSelectedBlockId("");
    setSelectedVillageId("");
    setDistricts([]);
    setBlocks([]);
    setVillages([]);
    setAppliedFilter({});
    loadScopeBoundary({});
  }, [loadScopeBoundary]);

  const applyFilters = () => {
    const nextFilter = {
      state_id: selectedStateId ? Number(selectedStateId) : undefined,
      district_id: selectedDistrictId ? Number(selectedDistrictId) : undefined,
      block_id: selectedBlockId ? Number(selectedBlockId) : undefined,
      village_id: selectedVillageId ? Number(selectedVillageId) : undefined,
    };
    setAppliedFilter(nextFilter);
    loadScopeBoundary(nextFilter);
  };

  const handleSelectScope = useCallback(
    (level: "national" | "state" | "district" | "block" | "village") => {
      if (level === "national") {
        resetFilters();
      } else if (level === "state") {
        handleDistrictChange("");
      } else if (level === "district") {
        handleBlockChange("");
      } else if (level === "block") {
        handleVillageChange("");
      }
    },
    [resetFilters, handleDistrictChange, handleBlockChange, handleVillageChange]
  );

  // Fetch summary, analytics, claims, insights, and enabled GeoJSON layers when filter changes
  const fetchContextData = useCallback(async () => {
    try {
      const params = { ...appliedFilter };
      const [sumRes, anaRes, clRes, insRes] = await Promise.all([
        api.get<DashboardSummary>("/api/dashboard/summary", { params }),
        api.get<AnalyticsOverview>("/api/analytics/overview", { params }),
        api.get<{ items: ClaimItem[] }>("/api/claims", { params: { ...params, limit: 50 } }),
        api.post<AiInsightData>("/api/ai/insights", params),
      ]);
      setSummary(sumRes.data);
      setAnalytics(anaRes.data);
      setClaims(clRes.data.items || []);
      setInsights(insRes.data);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  }, [appliedFilter, pushToast]);

  useEffect(() => {
    fetchContextData();
  }, [fetchContextData, claimsVersion]);

  // Load GeoJSON data for active layers
  useEffect(() => {
    const activeIds = Object.entries(enabledLayers)
      .filter(([, on]) => on)
      .map(([id]) => id);
    if (activeIds.length === 0) return;

    Promise.all(
      activeIds.map((lid) =>
        api
          .get<LayerFeatureCollection>(`/api/gis/layers/${lid}`, { params: appliedFilter })
          .then((r) => [lid, r.data] as const)
      )
    ).then((entries) => {
      setLayerData((prev) => {
        const next = { ...prev };
        for (const [k, v] of entries) next[k] = v;
        return next;
      });
    });
  }, [enabledLayers, appliedFilter, claimsVersion]);

  const handleMapClick = async (lngLat: [number, number]) => {
    const nextCoords = [...measureCoords, lngLat];
    setMeasureCoords(nextCoords);

    if (toolMode === "distance" && nextCoords.length >= 2) {
      try {
        const res = await api.post("/api/gis/measure", { mode: "distance", coordinates: nextCoords });
        setMeasureResult(res.data);
      } catch (err) {
        pushToast(extractApiError(err), "error");
      }
    } else if (toolMode === "area" && nextCoords.length >= 3) {
      try {
        const res = await api.post("/api/gis/measure", { mode: "area", coordinates: nextCoords });
        setMeasureResult(res.data);
      } catch (err) {
        pushToast(extractApiError(err), "error");
      }
    } else if (toolMode === "elevation" && nextCoords.length >= 2) {
      try {
        const res = await api.post("/api/gis/elevation-profile", { coordinates: nextCoords }, { params: appliedFilter });
        setElevationData(res.data);
      } catch (err) {
        pushToast(extractApiError(err), "error");
      }
    }
  };

  const activateTool = (mode: MapToolMode) => {
    setMeasureCoords([]);
    setMeasureResult(null);
    setToolMode((prev) => (prev === mode ? "none" : mode));
  };

  const handleSearchJump = async () => {
    if (!searchQuery.trim()) return;
    try {
      const res = await api.get<{ items: Array<Record<string, unknown>> }>("/api/locations", {
        params: { q: searchQuery.trim() },
      });
      const first = res.data.items?.[0];
      if (!first) {
        pushToast("No matching administrative location found in database.", "info");
        return;
      }
      if (first.type === "state") {
        handleStateChange(String(first.id));
      } else if (first.type === "district") {
        if (first.state_id) {
          setSelectedStateId(String(first.state_id));
        }
        handleDistrictChange(String(first.id));
      }
    } catch (err) {
      pushToast(extractApiError(err), "error");
    }
  };

  const askAiAssistant = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!insightQuestion.trim()) return;
    setAskingAi(true);
    try {
      const res = await api.post<AiInsightData>("/api/ai/insights", {
        ...appliedFilter,
        question: insightQuestion.trim(),
      });
      setInsights(res.data);
    } catch (err) {
      pushToast(extractApiError(err), "error");
    } finally {
      setAskingAi(false);
    }
  };

  const downloadPdfReport = () => {
    const q = new URLSearchParams({ report_type: appliedFilter.district_id ? "district" : "state_mpr", format: "pdf" });
    if (appliedFilter.state_id) q.set("state_id", String(appliedFilter.state_id));
    if (appliedFilter.district_id) q.set("district_id", String(appliedFilter.district_id));
    if (appliedFilter.village_id) q.set("village_id", String(appliedFilter.village_id));
    window.open(`${API_ORIGIN}/api/reports/download?${q.toString()}`, "_blank");
  };

  const countMap = useMemo(() => {
    const m: Record<string, LayerMeta> = {};
    for (const item of layerCatalog) m[item.id] = item;
    return m;
  }, [layerCatalog]);

  const selectedStateObj = useMemo(
    () => states.find((s) => String(s.id) === selectedStateId),
    [states, selectedStateId]
  );
  const selectedDistrictObj = useMemo(
    () => districts.find((d) => String(d.id) === selectedDistrictId),
    [districts, selectedDistrictId]
  );
  const selectedBlockObj = useMemo(
    () => blocks.find((b) => String(b.id) === selectedBlockId),
    [blocks, selectedBlockId]
  );
  const selectedVillageObj = useMemo(
    () => villages.find((v) => String(v.id) === selectedVillageId),
    [villages, selectedVillageId]
  );

  const breadcrumbs = useMemo(() => {
    const list: Array<{ label: string; level: "national" | "state" | "district" | "block" | "village"; active: boolean }> = [
      { label: "India", level: "national", active: !selectedStateId }
    ];
    if (selectedStateObj) {
      list.push({
        label: selectedStateObj.name,
        level: "state",
        active: Boolean(selectedStateId && !selectedDistrictId)
      });
    }
    if (selectedDistrictObj) {
      list.push({
        label: selectedDistrictObj.name,
        level: "district",
        active: Boolean(selectedDistrictId && !selectedBlockId)
      });
    }
    if (selectedBlockObj) {
      list.push({
        label: selectedBlockObj.name,
        level: "block",
        active: Boolean(selectedBlockId && !selectedVillageId)
      });
    }
    if (selectedVillageObj) {
      list.push({
        label: selectedVillageObj.name,
        level: "village",
        active: Boolean(selectedVillageId)
      });
    }
    return list;
  }, [selectedStateId, selectedDistrictId, selectedBlockId, selectedVillageId, selectedStateObj, selectedDistrictObj, selectedBlockObj, selectedVillageObj]);

  const progressPct = useMemo(() => {
    if (summary?.mpr_summary?.pct_titles_distributed != null && summary.mpr_summary.pct_titles_distributed > 0) {
      return Number(Number(summary.mpr_summary.pct_titles_distributed).toFixed(2));
    }
    if (summary?.mpr_summary?.total_claims_received && summary?.mpr_summary?.total_titles_distributed) {
      return Number(
        ((summary.mpr_summary.total_titles_distributed / summary.mpr_summary.total_claims_received) * 100).toFixed(2)
      );
    }
    if (summary?.live_claims?.total && summary.live_claims.total > 0 && summary.live_claims.approved > 0) {
      return Number(((summary.live_claims.approved / summary.live_claims.total) * 100).toFixed(2));
    }
    return 0;
  }, [summary]);

  const activeScopeTitle = useMemo(() => {
    if (summary?.village_profile) return summary.village_profile.name;
    if (summary?.district_fact_sheet) return `${summary.district_fact_sheet.name} District`;
    return summary?.mpr_summary?.scope || "India National Atlas";
  }, [summary]);

  const toggleLayer = useCallback(
    (id: string) => {
      setEnabledLayers((prev) => {
        const nextVal = !prev[id];
        const next = { ...prev, [id]: nextVal };
        if (nextVal && !layerData[id]) {
          api
            .get<LayerFeatureCollection>(`/api/gis/layers/${id}`, { params: appliedFilter })
            .then((r) => {
              setLayerData((prevData) => ({ ...prevData, [id]: r.data }));
            })
            .catch((err) => console.warn(`Failed to fetch layer ${id}:`, err));
        }
        return next;
      });
    },
    [layerData, appliedFilter]
  );

  return (
    <div className="atlas-grid">
      {/* LEFT SIDEBAR */}
      <aside className="atlas-sidebar">
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <MapPin size={14} color="#00d6b5" />
              {t("atlas.locationSelection")}
            </span>
          </div>

          <div style={{ display: "flex", gap: 6, marginBottom: 10 }}>
            <input
              className="input-dark"
              placeholder="Search state / district / block..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearchJump()}
            />
            <button type="button" className="btn btn-sm" onClick={handleSearchJump} title="Search location">
              <ScanSearch size={13} />
            </button>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div>
              <label className="field-label">{t("atlas.state")}</label>
              <select className="select-dark" value={selectedStateId} onChange={(e) => handleStateChange(e.target.value)}>
                <option value="">{t("atlas.selectState")}</option>
                {states.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="field-label">{t("atlas.district")}</label>
              <select
                className="select-dark"
                value={selectedDistrictId}
                onChange={(e) => handleDistrictChange(e.target.value)}
                disabled={!selectedStateId}
              >
                <option value="">{t("atlas.selectDistrict")}</option>
                {districts.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="field-label">{t("atlas.block")}</label>
              <select
                className="select-dark"
                value={selectedBlockId}
                onChange={(e) => handleBlockChange(e.target.value)}
                disabled={!selectedDistrictId}
              >
                <option value="">{t("atlas.selectBlock")}</option>
                {blocks.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="field-label">{t("atlas.village")}</label>
              <select
                className="select-dark"
                value={selectedVillageId}
                onChange={(e) => handleVillageChange(e.target.value)}
                disabled={!selectedBlockId}
              >
                <option value="">{t("atlas.selectVillage")}</option>
                {villages.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.name}
                  </option>
                ))}
              </select>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr auto", gap: 6, marginTop: 4 }}>
              <button type="button" className="btn btn-primary btn-sm" onClick={applyFilters}>
                <Filter size={12} /> {t("atlas.apply")}
              </button>
              <button type="button" className="btn btn-sm" onClick={resetFilters} title={t("atlas.reset")}>
                <RotateCcw size={12} />
              </button>
            </div>
          </div>

          <div className="segmented" style={{ marginTop: 10 }}>
            <button type="button" className={`seg-btn ${viewMode === "2d" ? "active" : ""}`} onClick={() => setViewMode("2d")}>
              <Layers size={13} /> {t("atlas.view2d")}
            </button>
            <button type="button" className={`seg-btn ${viewMode === "3d" ? "active" : ""}`} onClick={() => setViewMode("3d")}>
              <Compass size={13} /> {t("atlas.view3d")}
            </button>
          </div>
        </div>

        {/* MAP LAYERS */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Layers size={14} color="#00d6b5" />
              {t("atlas.mapLayers")}
            </span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
            {[
              { id: "states", label: "States (MPR)", color: "#00d6b5" },
              { id: "districts", label: "Districts / LWE", color: "#38bdf8" },
              { id: "blocks", label: "Blocks", color: "#818cf8" },
              { id: "villages", label: "Villages", color: "#facc15" },
              { id: "forest_cover", label: "Forest Cover", color: "#22c55e" },
              { id: "agriculture", label: "Agriculture", color: "#eab308" },
              { id: "water_body", label: "Water Bodies", color: "#0ea5e9" },
              { id: "settlement", label: "Settlements", color: "#fb7185" },
              { id: "lulc", label: "LULC", color: "#14b8a6" },
              { id: "road_infrastructure", label: "Roads & Infra", color: "#cbd5e1" },
              { id: "elevation_sample", label: "Elevation Samples", color: "#c084fc" },
            ].map((l) => (
              <label key={l.id} className="layer-row">
                <span style={{ display: "flex", alignItems: "center", gap: 7 }}>
                  <input type="checkbox" checked={Boolean(enabledLayers[l.id])} onChange={() => toggleLayer(l.id)} />
                  <span style={{ width: 8, height: 8, borderRadius: "50%", background: l.color, display: "inline-block" }} />
                  <span>{l.label}</span>
                </span>
                <span style={{ fontSize: 10, color: "var(--text-secondary)" }}>{countMap[l.id]?.feature_count ?? 0}</span>
              </label>
            ))}

            <div style={{ marginTop: 4, borderTop: "1px solid var(--border-subtle)", paddingTop: 4 }}>
              <button
                type="button"
                className="layer-row"
                style={{ width: "100%", background: "transparent", border: "none", color: "inherit" }}
                onClick={() => setFraGroupOpen((v) => !v)}
              >
                <span style={{ fontWeight: 700, color: "#00d6b5" }}>FRA Claims Layers</span>
                {fraGroupOpen ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
              </button>
              {fraGroupOpen &&
                [
                  { id: "claims_ifr", label: "IFR (Form-A)", color: "#f97316" },
                  { id: "claims_cr", label: "CR (Form-B)", color: "#a855f7" },
                  { id: "claims_cfr", label: "CFR (Form-C)", color: "#22d3ee" },
                ].map((l) => (
                  <label key={l.id} className="layer-row" style={{ paddingLeft: 14 }}>
                    <span style={{ display: "flex", alignItems: "center", gap: 7 }}>
                      <input type="checkbox" checked={Boolean(enabledLayers[l.id])} onChange={() => toggleLayer(l.id)} />
                      <span style={{ width: 8, height: 8, borderRadius: "50%", background: l.color, display: "inline-block" }} />
                      <span>{l.label}</span>
                    </span>
                    <span style={{ fontSize: 10, color: "var(--text-secondary)" }}>{countMap[l.id]?.feature_count ?? 0}</span>
                  </label>
                ))}
            </div>
          </div>
        </div>

        {/* MAP TOOLS */}
        <div className="panel">
          <div className="panel-header">
            <span className="panel-title">
              <Ruler size={14} color="#00d6b5" />
              {t("atlas.mapTools")}
            </span>
          </div>
          <div className="tools-grid">
            <button
              type="button"
              className={`btn btn-sm ${toolMode === "distance" ? "btn-primary" : ""}`}
              onClick={() => activateTool("distance")}
            >
              <Ruler size={12} /> {t("atlas.measureDistance")}
            </button>
            <button
              type="button"
              className={`btn btn-sm ${toolMode === "area" ? "btn-primary" : ""}`}
              onClick={() => activateTool("area")}
            >
              <Layers size={12} /> {t("atlas.measureArea")}
            </button>
            <button
              type="button"
              className={`btn btn-sm ${toolMode === "elevation" ? "btn-primary" : ""}`}
              onClick={() => activateTool("elevation")}
            >
              <Mountain size={12} /> {t("atlas.elevationProfile")}
            </button>
            <button type="button" className="btn btn-sm" onClick={() => window.print()}>
              <Printer size={12} /> {t("atlas.print")}
            </button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1.4fr", gap: 6, marginTop: 8 }}>
            <button type="button" className="btn btn-sm" onClick={() => setShowLegend((v) => !v)}>
              {t("atlas.legend")}
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={downloadPdfReport}>
              <Download size={12} /> {t("atlas.generateReport")}
            </button>
          </div>
        </div>
      </aside>

      {/* CENTER MAP + BOTTOM 4-CARD ANALYTICS STRIP */}
      <section className="atlas-center">
        <AtlasMap
          viewMode={viewMode}
          onViewModeChange={setViewMode}
          enabledLayers={enabledLayers}
          layerData={layerData}
          focusCoordinates={focusCoords}
          focusZoom={focusZoom}
          focusBounds={focusBounds}
          selectedBoundary={selectedBoundary}
          activeScopeName={activeScopeTitle}
          onResetScope={resetFilters}
          toolMode={toolMode}
          measureCoords={measureCoords}
          onMapCoordinateClick={handleMapClick}
          showLegend={showLegend}
          onToggleLegend={() => setShowLegend((v) => !v)}
          measureResult={measureResult}
          onClearMeasure={() => {
            setMeasureCoords([]);
            setMeasureResult(null);
            setToolMode("none");
          }}
          elevationSummary={
            elevationData.available
              ? { available: true, label: `Elevation samples: ${elevationData.points.length}` }
              : null
          }
          onSelectEntity={(props) => {
            if (props.village_id) {
              handleVillageChange(String(props.village_id));
            } else if (props.block_id) {
              handleBlockChange(String(props.block_id));
            } else if (props.district_id) {
              handleDistrictChange(String(props.district_id));
            } else if (props.state_id) {
              handleStateChange(String(props.state_id));
            }
          }}
        />

        <div className="atlas-bottom-strip">
          {/* Card 1: Elevation Profile */}
          <div className="panel">
            <div className="panel-header" style={{ marginBottom: 6 }}>
              <span className="panel-title" style={{ fontSize: 12 }}>
                <Mountain size={13} color="#00d6b5" />
                {t("atlas.charts.elevation")}
              </span>
            </div>
            {elevationData.available && elevationData.points.length > 0 ? (
              <div style={{ width: "100%", height: 135 }}>
                <ResponsiveContainer>
                  <AreaChart data={elevationData.points}>
                    <XAxis dataKey="name" stroke="#8bb4bd" tick={{ fontSize: 9 }} />
                    <YAxis stroke="#8bb4bd" tick={{ fontSize: 9 }} />
                    <Tooltip contentStyle={{ background: "#01212b", border: "1px solid #197a89" }} />
                    <Area type="monotone" dataKey="elevation_m" stroke="#00d6b5" fill="rgba(0,214,181,0.28)" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div style={{ fontSize: 11, color: "var(--text-secondary)", paddingTop: 14 }}>
                {elevationData.message || "Click Elevation tool & draw a transect, or import DEM/elevation samples."}
              </div>
            )}
          </div>

          {/* Card 2: Land Use Distribution */}
          <div className="panel">
            <div className="panel-header" style={{ marginBottom: 6 }}>
              <span className="panel-title" style={{ fontSize: 12 }}>
                <Trees size={13} color="#10b981" />
                {t("atlas.charts.landUse")}
              </span>
            </div>
            {analytics?.land_use?.available ? (
              <div style={{ width: "100%", height: 135 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie data={analytics.land_use.items} dataKey="value" nameKey="name" innerRadius={28} outerRadius={50}>
                      {analytics.land_use.items.map((_, i) => (
                        <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ background: "#01212b", border: "1px solid #197a89" }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            ) : (
              <div style={{ fontSize: 11, color: "var(--text-secondary)", paddingTop: 14 }}>
                Select Angul / Balangir district (Odisha Fact Sheets) or a village with land-use records to view distribution.
              </div>
            )}
          </div>

          {/* Card 3: Claims & Titles Chart */}
          <div className="panel">
            <div className="panel-header" style={{ marginBottom: 6 }}>
              <span className="panel-title" style={{ fontSize: 12 }}>
                <FileText size={13} color="#38bdf8" />
                {t("atlas.charts.beneficiaries")}
              </span>
            </div>
            <div style={{ width: "100%", height: 135 }}>
              <ResponsiveContainer>
                <BarChart data={(analytics?.top_states || []).slice(0, 5)}>
                  <XAxis dataKey="name" stroke="#8bb4bd" tick={{ fontSize: 9 }} />
                  <YAxis stroke="#8bb4bd" tick={{ fontSize: 9 }} hide />
                  <Tooltip contentStyle={{ background: "#01212b", border: "1px solid #197a89" }} />
                  <Bar dataKey="total_titles" name="Titles" fill="#00d6b5" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Card 4: Recent Activities */}
          <div className="panel">
            <div className="panel-header" style={{ marginBottom: 6 }}>
              <span className="panel-title" style={{ fontSize: 12 }}>
                <Activity size={13} color="#f59e0b" />
                {t("atlas.charts.activities")}
              </span>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6, maxHeight: 135, overflowY: "auto" }}>
              {(analytics?.recent_activities || []).length === 0 ? (
                <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>No officer audit activity recorded yet.</div>
              ) : (
                analytics?.recent_activities.slice(0, 5).map((act) => (
                  <div key={act.id} style={{ fontSize: 11, borderLeft: "2px solid #00d6b5", paddingLeft: 7 }}>
                    <strong>{act.action}</strong> ({act.entity_type})
                    <div style={{ fontSize: 10, color: "var(--text-secondary)" }}>
                      by {act.username} {act.created_at ? `• ${act.created_at.slice(0, 10)}` : ""}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </section>

      {/* RIGHT INTELLIGENCE PANEL */}
      <aside className="atlas-right">
        <div className="panel">
          {/* Dynamic Geographical Breadcrumbs */}
          <nav
            aria-label="Geographical Breadcrumb"
            style={{
              display: "flex",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 4,
              background: "var(--bg-panel-elevated)",
              border: "1px solid var(--border-subtle)",
              borderRadius: "var(--radius-sm)",
              padding: "6px 8px",
              marginBottom: 10,
              fontSize: 11,
            }}
          >
            {breadcrumbs.map((crumb, idx) => (
              <React.Fragment key={crumb.level}>
                {idx > 0 && <span style={{ color: "var(--text-secondary)", opacity: 0.6, fontSize: 10 }}>→</span>}
                <button
                  type="button"
                  onClick={() => handleSelectScope(crumb.level)}
                  style={{
                    background: "none",
                    border: "none",
                    padding: "2px 4px",
                    color: crumb.active ? "#00d6b5" : "#8bb4bd",
                    fontWeight: crumb.active ? 700 : 500,
                    cursor: "pointer",
                    borderRadius: 3,
                    textDecoration: crumb.active ? "underline" : "none",
                    textUnderlineOffset: 3,
                  }}
                  title={`Switch scope to ${crumb.label}`}
                >
                  {crumb.label}
                </button>
              </React.Fragment>
            ))}
            {loadingScope && (
              <span style={{ fontSize: 10, color: "#00d6b5", marginLeft: "auto", display: "flex", alignItems: "center", gap: 3 }}>
                <RotateCcw size={10} className="spinning" /> Loading GIS...
              </span>
            )}
          </nav>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8, marginBottom: 10 }}>
            <div>
              <div style={{ fontSize: 15, fontWeight: 800, color: "#fff" }}>{activeScopeTitle}</div>
              <div style={{ fontSize: 11, color: "var(--text-secondary)" }}>
                {summary?.mpr_summary?.reporting_period ? `MoTA MPR Period: ${summary.mpr_summary.reporting_period}` : "Verified Database Context"}
              </div>
            </div>
            <span className="badge badge-teal">{summary?.district_fact_sheet?.is_lwe ? "LWE District" : "Verified"}</span>
          </div>

          <div className="tabs-bar" style={{ marginBottom: 12 }}>
            {(["overview", "fra", "resources", "schemes", "insights"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                className={`tab-btn ${activeTab === tab ? "active" : ""}`}
                onClick={() => setActiveTab(tab)}
              >
                {t(`atlas.tabs.${tab}`)}
              </button>
            ))}
          </div>

          {activeTab === "overview" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {summary?.district_fact_sheet ? (
                <div className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                  <div style={{ fontWeight: 700, marginBottom: 6, color: "#00d6b5" }}>District Fact Sheet</div>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, fontSize: 12 }}>
                    <div>Blocks: <strong>{summary.district_fact_sheet.blocks_count ?? "NA"}</strong></div>
                    <div>Gram Panchayats: <strong>{summary.district_fact_sheet.gps_count ?? "NA"}</strong></div>
                    <div>Total Villages: <strong>{summary.district_fact_sheet.total_villages ?? "NA"}</strong></div>
                    <div>FRA Potential Villages: <strong>{summary.district_fact_sheet.fra_potential_villages ?? "NA"}</strong></div>
                    <div>Forest Area: <strong>{summary.district_fact_sheet.total_forest_area_sqkm ?? "NA"} sq.km</strong></div>
                    <div>Potential FRA: <strong>{summary.district_fact_sheet.potential_fra_area_sqkm ?? "NA"} sq.km</strong></div>
                  </div>
                </div>
              ) : summary?.village_profile ? (
                <div className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                  <div style={{ fontWeight: 700, marginBottom: 6, color: "#00d6b5" }}>Village Information</div>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, fontSize: 12 }}>
                    <div>Population: <strong>{summary.village_profile.population ?? "NA"}</strong></div>
                    <div>ST Pop: <strong>{summary.village_profile.st_population ?? "NA"}</strong></div>
                    <div>Households: <strong>{summary.village_profile.households ?? "NA"}</strong></div>
                    <div>Forest Area: <strong>{summary.village_profile.forest_area_ha ?? "NA"} ha</strong></div>
                  </div>
                </div>
              ) : null}

              <div className="panel" style={{ background: "var(--bg-panel-elevated)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                  <span style={{ fontWeight: 700 }}>FRA Implementation Progress</span>
                  <span style={{ fontSize: 11, color: "#00d6b5", fontWeight: 700 }}>{progressPct}% Title Distribution</span>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                  <div
                    style={{
                      width: 68,
                      height: 68,
                      borderRadius: "50%",
                      background: `conic-gradient(#00d6b5 ${progressPct * 3.6}deg, #0d4b58 0deg)`,
                      display: "grid",
                      placeItems: "center",
                      flexShrink: 0,
                    }}
                  >
                    <div
                      style={{
                        width: 50,
                        height: 50,
                        borderRadius: "50%",
                        background: "#042b37",
                        display: "grid",
                        placeItems: "center",
                        fontWeight: 800,
                        fontSize: 13,
                        color: "#00d6b5",
                      }}
                    >
                      {progressPct}%
                    </div>
                  </div>
                  <div style={{ fontSize: 12, display: "flex", flexDirection: "column", gap: 3 }}>
                    <div>
                      MoTA Claims: <strong>{summary?.mpr_summary?.total_claims_received?.toLocaleString("en-IN") ?? "NA"}</strong>
                    </div>
                    <div style={{ color: "#10b981" }}>
                      Titles Distributed: <strong>{summary?.mpr_summary?.total_titles_distributed?.toLocaleString("en-IN") ?? "NA"}</strong>
                    </div>
                    <div style={{ color: "#f59e0b" }}>
                      Digitized DB Claims: <strong>{summary?.live_claims?.total ?? 0}</strong> ({summary?.live_claims?.pending ?? 0} active)
                    </div>
                  </div>
                </div>
              </div>

              {insights && (
                <div className="notice-banner" style={{ flexDirection: "column", alignItems: "flex-start" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, fontWeight: 700, color: "#00d6b5" }}>
                    <Sparkles size={14} /> AI Insight (Advisory Only)
                  </div>
                  <div style={{ fontSize: 11 }}>{insights.insights?.[0]?.text || insights.statutory_safeguard}</div>
                </div>
              )}
            </div>
          )}

          {activeTab === "fra" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              <div style={{ fontSize: 12, color: "var(--text-secondary)" }}>
                Live Digitized & Officer Claims in Selected Scope: <strong>{claims.length}</strong>
              </div>
              {claims.length === 0 ? (
                <div className="warn-banner">
                  No individual claim rows entered for this geographic scope yet. Use Forms or OCR Digitization to add claims.
                </div>
              ) : (
                claims.slice(0, 12).map((c) => (
                  <div key={c.id} className="panel" style={{ background: "var(--bg-panel-elevated)", padding: 9 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <strong>{c.claim_number}</strong>
                      <span className="badge badge-teal">{c.claim_type}</span>
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 3 }}>
                      {c.applicant_name} | Stage: {c.processing_stage} | Status: {c.claim_status}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {activeTab === "resources" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 8, fontSize: 12 }}>
              {analytics?.land_use?.available ? (
                analytics.land_use.items.map((item) => (
                  <div key={item.name} className="panel" style={{ background: "var(--bg-panel-elevated)", display: "flex", justifyContent: "space-between" }}>
                    <span>{item.name}</span>
                    <strong style={{ color: "#00d6b5" }}>{item.value}</strong>
                  </div>
                ))
              ) : (
                <div className="warn-banner">
                  Village-level land-use, forest cover, or water resource layers have not been imported for this selection.
                </div>
              )}
            </div>
          )}

          {activeTab === "schemes" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {schemes.slice(0, 8).map((s) => (
                <div key={s.id} className="panel" style={{ background: "var(--bg-panel-elevated)", padding: 9 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", gap: 6 }}>
                    <strong style={{ fontSize: 12 }}>{s.name}</strong>
                    <span className="badge badge-teal">{s.beneficiary_category}</span>
                  </div>
                  <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 3 }}>
                    {s.department} • {s.benefits || ""}
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeTab === "insights" && (
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
              <form onSubmit={askAiAssistant} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                <input
                  className="input-dark"
                  placeholder="Ask AI advisory on selected state/district..."
                  value={insightQuestion}
                  onChange={(e) => setInsightQuestion(e.target.value)}
                />
                <button type="submit" className="btn btn-primary btn-sm" disabled={askingAi}>
                  <Bot size={13} /> {askingAi ? "Analyzing verified DB metrics..." : "Generate Grounded Insight"}
                </button>
              </form>

              {insights?.insights?.map((item, idx) => (
                <div key={idx} className="panel" style={{ background: "var(--bg-panel-elevated)", padding: 9 }}>
                  <div style={{ fontWeight: 700, color: "#00d6b5", fontSize: 11 }}>{item.category}</div>
                  <div style={{ fontSize: 12, marginTop: 3 }}>{item.text}</div>
                </div>
              ))}

              {insights?.narrative && (
                <div className="panel" style={{ background: "var(--bg-panel-elevated)", padding: 10, whiteSpace: "pre-wrap", fontSize: 12 }}>
                  <div style={{ fontWeight: 700, color: "#22d3ee", marginBottom: 4 }}>Model ({insights.model}) Advisory:</div>
                  {insights.narrative}
                </div>
              )}

              <div className="warn-banner" style={{ fontSize: 11 }}>
                {insights?.statutory_safeguard || t("common.rule12aNote")}
              </div>
            </div>
          )}
        </div>
      </aside>
    </div>
  );
};
