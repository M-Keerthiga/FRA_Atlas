import React, { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import {
  AlertCircle,
  Compass,
  Globe,
  Layers,
  LocateFixed,
  Map as MapIcon,
  Maximize2,
  Minimize2,
  Minus,
  Mountain,
  Plus,
  RefreshCw,
  RotateCcw,
  RotateCw,
  Ruler,
  X,
} from "lucide-react";

export type MapToolMode = "none" | "distance" | "area" | "elevation";
export type BasemapKey = "satellite" | "street" | "osm";

export interface LayerFeatureCollection {
  layer: string;
  count: number;
  features: Array<Record<string, unknown>>;
}

interface AtlasMapProps {
  viewMode: "2d" | "3d";
  onViewModeChange: (mode: "2d" | "3d") => void;
  enabledLayers: Record<string, boolean>;
  layerData: Record<string, LayerFeatureCollection>;
  focusCoordinates?: [number, number] | null;
  focusZoom?: number;
  focusBounds?: [number, number, number, number] | null;
  selectedBoundary?: GeoJSON.Feature | null;
  activeScopeName?: string;
  toolMode: MapToolMode;
  measureCoords: number[][];
  onMapCoordinateClick: (lngLat: [number, number]) => void;
  showLegend: boolean;
  onToggleLegend: () => void;
  measureResult?: Record<string, unknown> | null;
  onClearMeasure: () => void;
  onSelectEntity?: (props: Record<string, unknown>) => void;
  onResetScope?: () => void;
  elevationSummary?: {
    available: boolean;
    label: string;
  } | null;
  height?: string;
}

const LAYER_STYLES: Record<
  string,
  {
    color: string;
    radius: number;
    fillOpacity?: number;
    kind: "circle" | "polygon" | "line";
  }
> = {
  states: { color: "#00d6b5", radius: 7, fillOpacity: 0.08, kind: "polygon" },
  districts: { color: "#38bdf8", radius: 8, fillOpacity: 0.14, kind: "polygon" },
  blocks: { color: "#818cf8", radius: 6, fillOpacity: 0.14, kind: "polygon" },
  villages: { color: "#facc15", radius: 5, fillOpacity: 0.2, kind: "polygon" },
  claims_ifr: { color: "#f97316", radius: 6, fillOpacity: 0.28, kind: "circle" },
  claims_cr: { color: "#a855f7", radius: 7, fillOpacity: 0.28, kind: "circle" },
  claims_cfr: { color: "#22d3ee", radius: 7, fillOpacity: 0.28, kind: "circle" },
  forest_cover: { color: "#22c55e", radius: 6, fillOpacity: 0.24, kind: "polygon" },
  agriculture: { color: "#eab308", radius: 5, fillOpacity: 0.22, kind: "polygon" },
  water_body: { color: "#0ea5e9", radius: 5, fillOpacity: 0.32, kind: "polygon" },
  settlement: { color: "#fb7185", radius: 5, fillOpacity: 0.25, kind: "circle" },
  lulc: { color: "#14b8a6", radius: 5, fillOpacity: 0.2, kind: "polygon" },
  road_infrastructure: { color: "#cbd5e1", radius: 4, kind: "line" },
  elevation_sample: { color: "#c084fc", radius: 4, kind: "circle" },
};

const MAPTILER_KEY = (import.meta.env.VITE_MAPTILER_KEY as string | undefined)?.trim() || "";

function buildTerrainDemSource(): maplibregl.RasterDEMSourceSpecification {
  if (MAPTILER_KEY) {
    return {
      type: "raster-dem",
      url: `https://api.maptiler.com/tiles/terrain-rgb-v2/tiles.json?key=${MAPTILER_KEY}`,
      tileSize: 256,
    };
  }
  // Open AWS Mapzen Terrarium global DEM (30m SRTM/ALOS coverage across India, no API key required)
  return {
    type: "raster-dem",
    tiles: ["https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"],
    encoding: "terrarium",
    tileSize: 256,
    maxzoom: 15,
    attribution: "Terrain DEM © Mapzen / AWS Open Data (SRTM)",
  };
}

function buildBasemapStyle(key: BasemapKey): maplibregl.StyleSpecification {
  const demSource = buildTerrainDemSource();

  if (key === "osm") {
    return {
      version: 8,
      sources: {
        "terrain-dem": demSource,
        "osm-tiles": {
          type: "raster",
          tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
          tileSize: 256,
          maxzoom: 18,
          attribution: "© OpenStreetMap contributors",
        },
      },
      layers: [
        {
          id: "basemap-osm-layer",
          type: "raster",
          source: "osm-tiles",
          minzoom: 0,
          maxzoom: 20,
        },
        {
          id: "terrain-hillshade",
          type: "hillshade",
          source: "terrain-dem",
          paint: {
            "hillshade-exaggeration": 0.4,
            "hillshade-shadow-color": "#00141b",
            "hillshade-highlight-color": "#ffffff",
          },
        },
      ],
    };
  }

  if (key === "street") {
    return {
      version: 8,
      glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
      sources: {
        "terrain-dem": demSource,
        openmaptiles: {
          type: "vector",
          url: "https://tiles.openfreemap.org/planet",
        },
      },
      layers: [
        {
          id: "background",
          type: "background",
          paint: { "background-color": "#0a222b" },
        },
        {
          id: "landcover-wood",
          type: "fill",
          source: "openmaptiles",
          "source-layer": "landcover",
          filter: ["in", ["get", "class"], ["literal", ["wood", "forest"]]],
          paint: { "fill-color": "#114734", "fill-opacity": 0.72 },
        },
        {
          id: "landcover-grass-crop",
          type: "fill",
          source: "openmaptiles",
          "source-layer": "landcover",
          filter: ["in", ["get", "class"], ["literal", ["grass", "farmland", "scrub"]]],
          paint: { "fill-color": "#264729", "fill-opacity": 0.52 },
        },
        {
          id: "landuse-farmland",
          type: "fill",
          source: "openmaptiles",
          "source-layer": "landuse",
          filter: ["in", ["get", "class"], ["literal", ["farmland", "orchard", "vineyard", "meadow"]]],
          paint: {
            "fill-color": "#3d5e2a",
            "fill-opacity": 0.55,
            "fill-outline-color": "#648f3e",
          },
        },
        {
          id: "landuse-residential",
          type: "fill",
          source: "openmaptiles",
          "source-layer": "landuse",
          filter: ["==", ["get", "class"], "residential"],
          paint: { "fill-color": "#1d3844", "fill-opacity": 0.7 },
        },
        {
          id: "terrain-hillshade",
          type: "hillshade",
          source: "terrain-dem",
          paint: {
            "hillshade-exaggeration": 0.55,
            "hillshade-shadow-color": "#021017",
            "hillshade-highlight-color": "#6ee7b7",
            "hillshade-accent-color": "#0f766e",
          },
        },
        {
          id: "water-poly",
          type: "fill",
          source: "openmaptiles",
          "source-layer": "water",
          paint: { "fill-color": "#0c4a6e" },
        },
        {
          id: "waterway-line",
          type: "line",
          source: "openmaptiles",
          "source-layer": "waterway",
          paint: { "line-color": "#38bdf8", "line-width": 1.3, "line-opacity": 0.85 },
        },
        {
          id: "roads-minor",
          type: "line",
          source: "openmaptiles",
          "source-layer": "transportation",
          filter: ["!", ["in", ["get", "class"], ["literal", ["motorway", "trunk", "primary"]]]],
          paint: { "line-color": "#64748b", "line-width": ["interpolate", ["linear"], ["zoom"], 10, 0.5, 16, 2.5] },
        },
        {
          id: "roads-major",
          type: "line",
          source: "openmaptiles",
          "source-layer": "transportation",
          filter: ["in", ["get", "class"], ["literal", ["motorway", "trunk", "primary"]]],
          paint: { "line-color": "#f59e0b", "line-width": ["interpolate", ["linear"], ["zoom"], 6, 0.8, 15, 3.5] },
        },
        {
          id: "admin-boundary",
          type: "line",
          source: "openmaptiles",
          "source-layer": "boundary",
          paint: { "line-color": "#94a3b8", "line-width": 1, "line-dasharray": [3, 2], "line-opacity": 0.6 },
        },
        {
          id: "building-footprints",
          type: "fill",
          source: "openmaptiles",
          "source-layer": "building",
          minzoom: 12,
          paint: { "fill-color": "#475569", "fill-outline-color": "#94a3b8" },
        },
        {
          id: "building-3d",
          type: "fill-extrusion",
          source: "openmaptiles",
          "source-layer": "building",
          minzoom: 13,
          filter: ["!", ["has", "hide_3d"]],
          paint: {
            "fill-extrusion-color": [
              "interpolate",
              ["linear"],
              ["coalesce", ["get", "render_height"], 6],
              0, "#64748b",
              12, "#94a3b8",
              30, "#cbd5e1",
            ],
            "fill-extrusion-height": ["coalesce", ["get", "render_height"], ["get", "height"], 6],
            "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0],
            "fill-extrusion-opacity": 0.88,
          },
        },
        {
          id: "mountain-peak-labels",
          type: "symbol",
          source: "openmaptiles",
          "source-layer": "mountain_peak",
          minzoom: 8,
          layout: {
            "text-field": ["concat", ["get", "name"], "\n", ["to-string", ["coalesce", ["get", "ele"], ""]], "m"],
            "text-size": 10,
            "text-font": ["Noto Sans Regular"],
          },
          paint: {
            "text-color": "#a7f3d0",
            "text-halo-color": "#00141b",
            "text-halo-width": 1.2,
          },
        },
        {
          id: "place-labels",
          type: "symbol",
          source: "openmaptiles",
          "source-layer": "place",
          layout: {
            "text-field": ["coalesce", ["get", "name:en"], ["get", "name"]],
            "text-size": ["interpolate", ["linear"], ["zoom"], 4, 10, 14, 14],
            "text-font": ["Noto Sans Regular"],
          },
          paint: {
            "text-color": "#f8fafc",
            "text-halo-color": "#00141b",
            "text-halo-width": 1.4,
          },
        },
      ],
    };
  }

  // Default: Satellite 3D Hybrid (Esri World Imagery capped at maxzoom 16 so MapLibre overzooms smoothly without placeholder tiles
  // + AWS Terrarium DEM + Hillshade contours + OpenFreeMap vector roads, farmland boundaries, water, labels & 3D buildings)
  return {
    version: 8,
    glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
    sources: {
      "terrain-dem": demSource,
      "esri-satellite": {
        type: "raster",
        tiles: [
          "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        ],
        tileSize: 256,
        maxzoom: 16,
        attribution: "Imagery © Esri, Maxar, Earthstar Geographics | 3D Terrain © Mapzen/AWS",
      },
      openmaptiles: {
        type: "vector",
        url: "https://tiles.openfreemap.org/planet",
      },
    },
    layers: [
      {
        id: "esri-satellite-layer",
        type: "raster",
        source: "esri-satellite",
        minzoom: 0,
        maxzoom: 22,
      },
      {
        id: "terrain-hillshade",
        type: "hillshade",
        source: "terrain-dem",
        paint: {
          "hillshade-exaggeration": 0.45,
          "hillshade-shadow-color": "#001219",
          "hillshade-highlight-color": "#ffffff",
          "hillshade-accent-color": "#0d9488",
        },
      },
      {
        id: "field-boundaries-vector",
        type: "fill",
        source: "openmaptiles",
        "source-layer": "landuse",
        minzoom: 12,
        filter: ["in", ["get", "class"], ["literal", ["farmland", "orchard", "meadow"]]],
        paint: {
          "fill-color": "#eab308",
          "fill-opacity": 0.14,
          "fill-outline-color": "#facc15",
        },
      },
      {
        id: "water-vector-highlight",
        type: "line",
        source: "openmaptiles",
        "source-layer": "waterway",
        minzoom: 10,
        paint: {
          "line-color": "#38bdf8",
          "line-width": 1.3,
          "line-opacity": 0.72,
        },
      },
      {
        id: "roads-vector-minor",
        type: "line",
        source: "openmaptiles",
        "source-layer": "transportation",
        minzoom: 11,
        filter: ["!", ["in", ["get", "class"], ["literal", ["motorway", "trunk", "primary"]]]],
        paint: {
          "line-color": "rgba(226, 232, 240, 0.55)",
          "line-width": ["interpolate", ["linear"], ["zoom"], 11, 0.7, 17, 2.5],
        },
      },
      {
        id: "roads-vector-major",
        type: "line",
        source: "openmaptiles",
        "source-layer": "transportation",
        minzoom: 6,
        filter: ["in", ["get", "class"], ["literal", ["motorway", "trunk", "primary"]]],
        paint: {
          "line-color": "rgba(251, 191, 36, 0.8)",
          "line-width": ["interpolate", ["linear"], ["zoom"], 6, 0.8, 16, 3.2],
        },
      },
      {
        id: "admin-boundary-vector",
        type: "line",
        source: "openmaptiles",
        "source-layer": "boundary",
        paint: {
          "line-color": "rgba(255, 255, 255, 0.45)",
          "line-width": 1,
          "line-dasharray": [3, 2],
        },
      },
      {
        id: "building-3d",
        type: "fill-extrusion",
        source: "openmaptiles",
        "source-layer": "building",
        minzoom: 13,
        filter: ["!", ["has", "hide_3d"]],
        paint: {
          "fill-extrusion-color": [
            "interpolate",
            ["linear"],
            ["coalesce", ["get", "render_height"], 6],
            0, "#cbd5e1",
            15, "#e2e8f0",
            35, "#f8fafc",
          ],
          "fill-extrusion-height": ["coalesce", ["get", "render_height"], ["get", "height"], 6],
          "fill-extrusion-base": ["coalesce", ["get", "render_min_height"], 0],
          "fill-extrusion-opacity": 0.85,
        },
      },
      {
        id: "mountain-peak-labels",
        type: "symbol",
        source: "openmaptiles",
        "source-layer": "mountain_peak",
        minzoom: 8,
        layout: {
          "text-field": ["get", "name"],
          "text-size": 11,
          "text-font": ["Noto Sans Regular"],
        },
        paint: {
          "text-color": "#a7f3d0",
          "text-halo-color": "#00141b",
          "text-halo-width": 1.3,
        },
      },
      {
        id: "place-labels",
        type: "symbol",
        source: "openmaptiles",
        "source-layer": "place",
        layout: {
          "text-field": ["coalesce", ["get", "name:en"], ["get", "name"]],
          "text-size": ["interpolate", ["linear"], ["zoom"], 4, 10, 14, 14],
          "text-font": ["Noto Sans Regular"],
        },
        paint: {
          "text-color": "#ffffff",
          "text-halo-color": "#00141b",
          "text-halo-width": 1.5,
        },
      },
    ],
  };
}

export const AtlasMap: React.FC<AtlasMapProps> = ({
  viewMode,
  onViewModeChange,
  enabledLayers,
  layerData,
  focusCoordinates,
  focusZoom,
  focusBounds,
  selectedBoundary,
  toolMode,
  measureCoords,
  onMapCoordinateClick,
  showLegend,
  onToggleLegend,
  measureResult,
  onClearMeasure,
  onSelectEntity,
  onResetScope,
  elevationSummary,
  height,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  const [currentBasemap, setCurrentBasemap] = useState<BasemapKey>("satellite");
  const [terrainExaggeration, setTerrainExaggeration] = useState<number>(1.6);
  const [liveElevationM, setLiveElevationM] = useState<number | null>(null);
  const [currentZoom, setCurrentZoom] = useState<number>(4.5);
  const [fallbackNotice, setFallbackNotice] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [styleTick, setStyleTick] = useState(0);

  const toolModeRef = useRef<MapToolMode>(toolMode);
  const clickCbRef = useRef(onMapCoordinateClick);
  const entityCbRef = useRef(onSelectEntity);
  const viewModeRef = useRef(viewMode);
  const exaggerationRef = useRef(terrainExaggeration);
  const basemapRef = useRef(currentBasemap);

  toolModeRef.current = toolMode;
  clickCbRef.current = onMapCoordinateClick;
  entityCbRef.current = onSelectEntity;
  viewModeRef.current = viewMode;
  exaggerationRef.current = terrainExaggeration;
  basemapRef.current = currentBasemap;

  const applyTerrainAndSky = useCallback((map: maplibregl.Map) => {
    try {
      const is3D = viewModeRef.current === "3d";
      if (is3D && map.getSource("terrain-dem")) {
        map.setTerrain({
          source: "terrain-dem",
          exaggeration: exaggerationRef.current,
        });
        map.setSky({
          "sky-color": "#022c3a",
          "sky-horizon-blend": 0.45,
          "horizon-color": "#0a5768",
          "horizon-fog-blend": 0.4,
          "fog-color": "#01212b",
          "fog-ground-blend": 0.25,
        });
      } else {
        map.setTerrain(null);
      }
      if (map.getLayer("building-3d")) {
        map.setLayoutProperty("building-3d", "visibility", is3D ? "visible" : "none");
      }
    } catch {
      // ignore if style is mid-transition
    }
  }, []);

  const ensureMeasurementLayers = useCallback((map: maplibregl.Map) => {
    if (!map.getSource("measure-source")) {
      map.addSource("measure-source", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });
    }
    if (!map.getLayer("measure-fill")) {
      map.addLayer({
        id: "measure-fill",
        type: "fill",
        source: "measure-source",
        filter: ["==", "$type", "Polygon"],
        paint: {
          "fill-color": "#00d6b5",
          "fill-opacity": 0.22,
        },
      });
    }
    if (!map.getLayer("measure-line")) {
      map.addLayer({
        id: "measure-line",
        type: "line",
        source: "measure-source",
        paint: {
          "line-color": "#00d6b5",
          "line-width": 2.5,
          "line-dasharray": [2, 2],
        },
      });
    }
    if (!map.getLayer("measure-pts")) {
      map.addLayer({
        id: "measure-pts",
        type: "circle",
        source: "measure-source",
        filter: ["==", "$type", "Point"],
        paint: {
          "circle-color": "#ffffff",
          "circle-radius": 5,
          "circle-stroke-color": "#00d6b5",
          "circle-stroke-width": 2,
        },
      });
    }
  }, []);

  const ensureSelectedAreaLayers = useCallback((map: maplibregl.Map) => {
    if (!map.getSource("selected-area-source")) {
      map.addSource("selected-area-source", {
        type: "geojson",
        data: { type: "FeatureCollection", features: [] },
      });
    }
    if (!map.getLayer("selected-area-fill")) {
      map.addLayer({
        id: "selected-area-fill",
        type: "fill",
        source: "selected-area-source",
        filter: ["==", "$type", "Polygon"],
        paint: {
          "fill-color": "rgba(0, 214, 181, 0.16)",
        },
      });
    }
    if (!map.getLayer("selected-area-outline")) {
      map.addLayer({
        id: "selected-area-outline",
        type: "line",
        source: "selected-area-source",
        paint: {
          "line-color": "#00d6b5",
          "line-width": 3,
        },
      });
    }
  }, []);

  // --------------------------------------------------
  // 1. INITIALIZE MAPLIBRE ONCE (NO TEARDOWN ON STATE CHANGES)
  // --------------------------------------------------
  const initMap = useCallback(() => {
    const container = containerRef.current;
    if (!container) return;

    if (mapRef.current) {
      mapRef.current.remove();
      mapRef.current = null;
    }

    setMapError(null);
    setMapReady(false);

    try {
      const initialStyle = buildBasemapStyle(basemapRef.current);

      const map = new maplibregl.Map({
        container,
        style: initialStyle,
        center: [79.5, 21.8],
        zoom: 4.5,
        pitch: viewModeRef.current === "3d" ? 55 : 0,
        bearing: viewModeRef.current === "3d" ? -14 : 0,
        minZoom: 3,
        maxZoom: 20,
        maxPitch: 80,
        attributionControl: { compact: true },
      });

      mapRef.current = map;

      map.addControl(
        new maplibregl.ScaleControl({ maxWidth: 110, unit: "metric" }),
        "bottom-left"
      );

      const doResize = () => {
        try {
          if (mapRef.current) mapRef.current.resize();
        } catch {
          // ignore
        }
      };

      map.on("style.load", () => {
        doResize();
        applyTerrainAndSky(map);
        ensureMeasurementLayers(map);
        ensureSelectedAreaLayers(map);
        setStyleTick((t) => t + 1);
      });

      map.on("load", () => {
        doResize();
        applyTerrainAndSky(map);
        ensureMeasurementLayers(map);
        ensureSelectedAreaLayers(map);
        setMapReady(true);
        setStyleTick((t) => t + 1);
      });

      map.on("zoomend", () => {
        setCurrentZoom(Number(map.getZoom().toFixed(1)));
      });

      map.on("mousemove", (event) => {
        try {
          if (typeof map.queryTerrainElevation === "function") {
            const elev = map.queryTerrainElevation(event.lngLat);
            if (elev !== null && elev !== undefined && Number.isFinite(elev)) {
              setLiveElevationM(Math.round(elev));
            }
          }
        } catch {
          // ignore when terrain tiles still loading
        }
      });

      map.on("error", (event) => {
        const msg = event?.error?.message || "";
        console.warn("FRA Atlas Map warning:", msg);
        if (
          basemapRef.current !== "osm" &&
          (msg.includes("World_Imagery") || msg.includes("Failed to fetch"))
        ) {
          setCurrentBasemap("osm");
          setFallbackNotice("External imagery host unreachable; switched to OpenStreetMap fallback.");
          try {
            map.setStyle(buildBasemapStyle("osm"));
          } catch {
            // ignore
          }
        }
      });

      map.on("click", (event) => {
        if (toolModeRef.current !== "none") {
          clickCbRef.current([event.lngLat.lng, event.lngLat.lat]);
        }
      });

      const timer = setTimeout(() => {
        doResize();
        setMapReady(true);
      }, 3200);

      const t1 = setTimeout(doResize, 80);
      const t2 = setTimeout(doResize, 300);

      return () => {
        clearTimeout(timer);
        clearTimeout(t1);
        clearTimeout(t2);
      };
    } catch (err: unknown) {
      console.error("FRA Atlas Map initialization failed:", err);
      setMapError(err instanceof Error ? err.message : "Failed to initialize 3D map canvas.");
    }
  }, [applyTerrainAndSky, ensureMeasurementLayers, ensureSelectedAreaLayers]);

  useEffect(() => {
    const cleanup = initMap();
    const container = containerRef.current;
    let resizeObserver: ResizeObserver | null = null;

    if (container && typeof ResizeObserver !== "undefined") {
      resizeObserver = new ResizeObserver(() => {
        try {
          mapRef.current?.resize();
        } catch {
          // ignore
        }
      });
      resizeObserver.observe(container);
    }

    const handleWindowResize = () => {
      try {
        mapRef.current?.resize();
      } catch {
        // ignore
      }
    };
    window.addEventListener("resize", handleWindowResize);

    return () => {
      cleanup?.();
      resizeObserver?.disconnect();
      window.removeEventListener("resize", handleWindowResize);
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
      }
    };
  }, [initMap]);

  // --------------------------------------------------
  // 2. BASEMAP SWITCHING (SATELLITE 3D vs STREET 3D)
  // --------------------------------------------------
  const switchBasemap = (key: BasemapKey) => {
    if (key === currentBasemap) return;
    setCurrentBasemap(key);
    setFallbackNotice(null);
    const map = mapRef.current;
    if (map) {
      try {
        map.setStyle(buildBasemapStyle(key));
      } catch (err) {
        console.error("Failed to switch basemap:", err);
      }
    }
  };

  // --------------------------------------------------
  // 3. 2D / 3D VIEW & TERRAIN EXAGGERATION SYNC
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    applyTerrainAndSky(map);
    map.easeTo({
      pitch: viewMode === "3d" ? 56 : 0,
      bearing: viewMode === "3d" ? -14 : 0,
      duration: 600,
    });
  }, [viewMode, mapReady, applyTerrainAndSky]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    applyTerrainAndSky(map);
  }, [terrainExaggeration, mapReady, applyTerrainAndSky]);

  // --------------------------------------------------
  // 4. SELECTED BOUNDARY HIGHLIGHT SYNC
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const source = map.getSource("selected-area-source") as maplibregl.GeoJSONSource | undefined;
    if (!source) return;

    if (selectedBoundary) {
      source.setData(selectedBoundary);
    } else {
      source.setData({ type: "FeatureCollection", features: [] });
    }
  }, [selectedBoundary, mapReady, styleTick]);

  // --------------------------------------------------
  // 5. FOCUS BOUNDS & ZOOM TRANSITIONS
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    if (focusBounds && focusBounds.length === 4) {
      map.fitBounds(
        [
          [focusBounds[0], focusBounds[1]],
          [focusBounds[2], focusBounds[3]],
        ],
        {
          padding: { top: 60, bottom: 60, left: 60, right: 60 },
          duration: 950,
          maxZoom: 16.5,
          pitch: viewModeRef.current === "3d" ? 56 : 0,
        }
      );
    } else if (focusCoordinates) {
      map.flyTo({
        center: focusCoordinates,
        zoom: focusZoom || 7,
        pitch: viewModeRef.current === "3d" ? 56 : 0,
        duration: 850,
      });
    }
  }, [focusBounds, focusCoordinates, focusZoom, mapReady]);

  // --------------------------------------------------
  // 6. FRA OVERLAY GEOJSON LAYERS (SEPARATE FROM BASEMAP)
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    Object.entries(LAYER_STYLES).forEach(([layerId, config]) => {
      const sourceId = `fra-src-${layerId}`;
      const fillId = `fra-fill-${layerId}`;
      const lineId = `fra-line-${layerId}`;
      const circleId = `fra-circle-${layerId}`;

      const visible = Boolean(enabledLayers[layerId]);
      const data = layerData[layerId];
      const geojson: GeoJSON.FeatureCollection = {
        type: "FeatureCollection",
        features: (data?.features || []) as unknown as GeoJSON.Feature[],
      };

      const existingSource = map.getSource(sourceId) as maplibregl.GeoJSONSource | undefined;

      if (!existingSource) {
        map.addSource(sourceId, { type: "geojson", data: geojson });

        if (config.kind === "polygon") {
          map.addLayer({
            id: fillId,
            type: "fill",
            source: sourceId,
            filter: ["==", "$type", "Polygon"],
            paint: {
              "fill-color": config.color,
              "fill-opacity": config.fillOpacity || 0.2,
            },
          });

          map.addLayer({
            id: lineId,
            type: "line",
            source: sourceId,
            filter: ["in", "$type", "Polygon", "LineString"],
            paint: {
              "line-color": config.color,
              "line-width": 1.6,
            },
          });
        }

        if (config.kind === "line") {
          map.addLayer({
            id: lineId,
            type: "line",
            source: sourceId,
            paint: {
              "line-color": config.color,
              "line-width": 2,
            },
          });
        }

        map.addLayer({
          id: circleId,
          type: "circle",
          source: sourceId,
          filter: ["==", "$type", "Point"],
          paint: {
            "circle-color": layerId.startsWith("claims")
              ? [
                  "match",
                  ["get", "claim_status"],
                  "approved", "#10b981",
                  "rejected", "#ef4444",
                  "#f59e0b",
                ]
              : config.color,
            "circle-radius": config.radius,
            "circle-stroke-color": "#00161d",
            "circle-stroke-width": 1.6,
            "circle-opacity": 0.92,
          },
        });

        const handleFeatureClick = (event: maplibregl.MapLayerMouseEvent) => {
          if (toolModeRef.current !== "none") return;
          const feature = event.features?.[0];
          if (!feature) return;

          const props = (feature.properties || {}) as Record<string, unknown>;
          entityCbRef.current?.(props);

          const title = String(props.name || props.claim_number || props.title || layerId);
          const rows = Object.entries(props)
            .filter(([key, value]) => value !== null && value !== undefined && value !== "" && key !== "layer")
            .slice(0, 6)
            .map(
              ([key, value]) =>
                `<div><span style="color:#8bb4bd">${key}:</span> <strong>${String(value)}</strong></div>`
            )
            .join("");

          const popupContent = document.createElement("div");
          popupContent.style.cssText = `
            background: #01212b;
            color: #e6f4f5;
            padding: 9px;
            border-radius: 6px;
            font-size: 12px;
            border: 1px solid #197a89;
          `;
          popupContent.innerHTML = `
            <div style="font-weight:700;color:#00d6b5;margin-bottom:5px;font-size:13px">${title}</div>
            <div style="display:flex;flex-direction:column;gap:3px">${rows}</div>
          `;

          new maplibregl.Popup({ closeButton: true, maxWidth: "290px" })
            .setLngLat(event.lngLat)
            .setDOMContent(popupContent)
            .addTo(map);
        };

        [circleId, fillId].forEach((layerName) => {
          if (map.getLayer(layerName)) {
            map.on("click", layerName, handleFeatureClick);
            map.on("mouseenter", layerName, () => {
              map.getCanvas().style.cursor = toolModeRef.current === "none" ? "pointer" : "crosshair";
            });
            map.on("mouseleave", layerName, () => {
              map.getCanvas().style.cursor = toolModeRef.current === "none" ? "" : "crosshair";
            });
          }
        });
      } else {
        existingSource.setData(geojson);
      }

      const visibility = visible ? "visible" : "none";
      [fillId, lineId, circleId].forEach((layerName) => {
        if (map.getLayer(layerName)) {
          map.setLayoutProperty(layerName, "visibility", visibility);
        }
      });
    });
  }, [enabledLayers, layerData, mapReady, styleTick]);

  // --------------------------------------------------
  // 7. MEASUREMENT TOOL SYNC
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    map.getCanvas().style.cursor = toolMode === "none" ? "" : "crosshair";
    const source = map.getSource("measure-source") as maplibregl.GeoJSONSource | undefined;
    if (!source) return;

    const features: GeoJSON.Feature[] = [];
    measureCoords.forEach((pt) => {
      features.push({ type: "Feature", geometry: { type: "Point", coordinates: pt }, properties: {} });
    });

    if (measureCoords.length >= 2) {
      if (toolMode === "area" && measureCoords.length >= 3) {
        features.push({
          type: "Feature",
          geometry: { type: "Polygon", coordinates: [[...measureCoords, measureCoords[0]]] },
          properties: {},
        });
      } else {
        features.push({
          type: "Feature",
          geometry: { type: "LineString", coordinates: measureCoords },
          properties: {},
        });
      }
    }

    source.setData({ type: "FeatureCollection", features });
  }, [measureCoords, toolMode, mapReady, styleTick]);

  const resetIndiaView = () => {
    if (onResetScope) {
      onResetScope();
      return;
    }
    const map = mapRef.current;
    if (!map) return;
    map.fitBounds(
      [
        [68.1, 6.7],
        [97.4, 37.1],
      ],
      {
        padding: 40,
        pitch: viewMode === "3d" ? 56 : 0,
        bearing: viewMode === "3d" ? -14 : 0,
        duration: 850,
      }
    );
  };

  const zoomIn = () => mapRef.current?.zoomIn();
  const zoomOut = () => mapRef.current?.zoomOut();
  const rotateLeft = () => mapRef.current?.easeTo({ bearing: mapRef.current.getBearing() - 30, duration: 300 });
  const rotateRight = () => mapRef.current?.easeTo({ bearing: mapRef.current.getBearing() + 30, duration: 300 });
  const resetNorth = () => mapRef.current?.easeTo({ bearing: 0, pitch: viewMode === "3d" ? 55 : 0, duration: 400 });

  const toggleFullscreen = () => {
    const el = containerRef.current?.parentElement;
    if (!el) return;
    if (!document.fullscreenElement) {
      el.requestFullscreen().then(() => setIsFullscreen(true));
    } else {
      document.exitFullscreen().then(() => setIsFullscreen(false));
    }
  };

  return (
    <div
      className={`atlas-map-wrap ${isFullscreen ? "fullscreen-map" : ""}`}
      style={{
        position: "relative",
        width: "100%",
        height: isFullscreen ? "100vh" : height || "560px",
        minHeight: "440px",
        background: "#021820",
        borderRadius: "var(--radius-md)",
        overflow: "hidden",
        border: "1px solid var(--border-bright)",
      }}
    >
      <div
        ref={containerRef}
        className="atlas-map-container"
        style={{ position: "absolute", inset: 0, width: "100%", height: "100%", minHeight: "440px" }}
      />

      {!mapReady && !mapError && (
        <div className="atlas-map-loading">
          <div className="atlas-map-loader" />
          <span style={{ fontWeight: 600 }}>Loading 3D Topographic GIS Map...</span>
          <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>
            Streaming satellite imagery, SRTM 3D DEM terrain & OpenMapTiles buildings
          </span>
        </div>
      )}

      {mapError && (
        <div className="atlas-map-loading" style={{ background: "rgba(7, 24, 32, 0.95)", zIndex: 30 }}>
          <AlertCircle size={32} color="#ef4444" />
          <span style={{ fontWeight: 700, color: "#ef4444" }}>Map Display Issue Detected</span>
          <span style={{ fontSize: 12, maxWidth: "80%", textAlign: "center" }}>{mapError}</span>
          <button type="button" className="btn btn-primary btn-sm" onClick={initMap} style={{ marginTop: 8 }}>
            <RefreshCw size={13} /> Retry Map Load
          </button>
        </div>
      )}

      {fallbackNotice && (
        <div
          style={{
            position: "absolute",
            top: 52,
            left: "50%",
            transform: "translateX(-50%)",
            background: "#032934",
            border: "1px solid #00d6b5",
            borderRadius: 6,
            padding: "6px 12px",
            fontSize: 11,
            color: "#e6f4f5",
            zIndex: 25,
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span>{fallbackNotice}</span>
          <button
            type="button"
            onClick={() => setFallbackNotice(null)}
            style={{ background: "none", border: "none", color: "#8bb4bd", cursor: "pointer" }}
          >
            <X size={12} />
          </button>
        </div>
      )}

      {/* TOP CONTROLS OVERLAY */}
      <div
        className="map-overlay-top"
        style={{
          position: "absolute",
          top: 10,
          left: 10,
          right: 10,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: 6,
          zIndex: 15,
          pointerEvents: "none",
        }}
      >
        {/* Left: 2D/3D, Basemap Switcher, Navigation */}
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", pointerEvents: "auto" }}>
          <div className="map-chip">
            <button
              type="button"
              className={`btn btn-sm ${viewMode === "2d" ? "btn-primary" : ""}`}
              onClick={() => onViewModeChange("2d")}
              title="2D Top-down orthographic view"
            >
              <Layers size={12} /> 2D
            </button>
            <button
              type="button"
              className={`btn btn-sm ${viewMode === "3d" ? "btn-primary" : ""}`}
              onClick={() => onViewModeChange("3d")}
              title="3D DEM Terrain + Extruded Buildings View"
            >
              <Compass size={12} /> 3D Terrain
            </button>
            <button type="button" className="btn btn-sm" onClick={resetIndiaView} title="Reset to Scope / India View">
              <LocateFixed size={12} /> Reset
            </button>
          </div>

          {/* Satellite vs Street Mode */}
          <div className="map-chip">
            <button
              type="button"
              className={`btn btn-sm ${currentBasemap === "satellite" ? "btn-primary" : ""}`}
              onClick={() => switchBasemap("satellite")}
              title="Satellite Imagery + 3D DEM + Vector Roads & Buildings"
            >
              <Globe size={12} /> Satellite
            </button>
            <button
              type="button"
              className={`btn btn-sm ${currentBasemap === "street" ? "btn-primary" : ""}`}
              onClick={() => switchBasemap("street")}
              title="Street / Topographic Vector Map + 3D Buildings"
            >
              <MapIcon size={12} /> Street
            </button>
          </div>

          {/* Zoom & 3D Camera Rotation */}
          <div className="map-chip">
            <button type="button" className="btn btn-sm" onClick={zoomIn} title="Zoom in">
              <Plus size={12} />
            </button>
            <button type="button" className="btn btn-sm" onClick={zoomOut} title="Zoom out">
              <Minus size={12} />
            </button>
            <button type="button" className="btn btn-sm" onClick={rotateLeft} title="Rotate Left">
              <RotateCcw size={12} />
            </button>
            <button type="button" className="btn btn-sm" onClick={rotateRight} title="Rotate Right">
              <RotateCw size={12} />
            </button>
            <button type="button" className="btn btn-sm" onClick={resetNorth} title="Align North">
              N
            </button>
            <button type="button" className="btn btn-sm" onClick={toggleFullscreen} title="Toggle Fullscreen">
              {isFullscreen ? <Minimize2 size={12} /> : <Maximize2 size={12} />}
            </button>
          </div>
        </div>

        {/* Right: Terrain Exaggeration, Live Elevation & Legend */}
        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap", pointerEvents: "auto" }}>
          {viewMode === "3d" && (
            <div className="map-chip" title="Adjust 3D Terrain DEM Exaggeration">
              <Mountain size={12} color="#00d6b5" />
              <span style={{ fontSize: 10, color: "var(--text-secondary)" }}>Relief {terrainExaggeration.toFixed(1)}x</span>
              <input
                type="range"
                min={0.6}
                max={3.0}
                step={0.2}
                value={terrainExaggeration}
                onChange={(e) => setTerrainExaggeration(Number(e.target.value))}
                style={{ width: 64, accentColor: "#00d6b5", cursor: "pointer" }}
                aria-label="Terrain Exaggeration"
              />
            </div>
          )}

          <div className="map-chip">
            <Mountain size={13} color="#00d6b5" />
            <span style={{ fontSize: 11 }}>
              {liveElevationM !== null
                ? `Elev: ${liveElevationM} m | z${currentZoom}`
                : elevationSummary?.available
                ? elevationSummary.label
                : `DEM 3D Ready | z${currentZoom}`}
            </span>
          </div>

          <button
            type="button"
            className={`map-chip ${showLegend ? "active" : ""}`}
            onClick={onToggleLegend}
            title="Toggle Map Legend"
          >
            Legend
          </button>
        </div>
      </div>

      {/* MEASUREMENT TOOL ACTIVE BANNER */}
      {toolMode !== "none" && (
        <div
          className="map-chip"
          style={{
            position: "absolute",
            bottom: 14,
            left: "50%",
            transform: "translateX(-50%)",
            zIndex: 16,
            borderColor: "#00d6b5",
            background: "#01212b",
            display: "flex",
            alignItems: "center",
            gap: 10,
            padding: "6px 14px",
            boxShadow: "0 6px 18px rgba(0,0,0,0.5)",
          }}
        >
          <Ruler size={14} color="#00d6b5" />
          <span style={{ fontSize: 12 }}>
            Tool Mode: <strong>{toolMode.toUpperCase()}</strong> ({measureCoords.length} pts clicked)
          </span>

          {measureResult && (
            <span className="badge badge-teal" style={{ fontSize: 12, padding: "3px 8px" }}>
              {toolMode === "area"
                ? `${String(measureResult.area_ha ?? "")} ha (${String(measureResult.area_sqkm ?? "")} sq.km)`
                : `${String(measureResult.distance_km ?? "")} km (${String(measureResult.distance_m ?? "")} m)`}
            </span>
          )}

          <button type="button" className="btn btn-sm" onClick={onClearMeasure} style={{ fontSize: 11, padding: "2px 8px" }}>
            <X size={12} /> Clear
          </button>
        </div>
      )}

      {/* MAP LEGEND OVERLAY */}
      {showLegend && (
        <div
          className="map-legend-card"
          style={{
            position: "absolute",
            bottom: 14,
            right: 14,
            zIndex: 15,
            background: "rgba(1, 33, 43, 0.94)",
            border: "1px solid #197a89",
            borderRadius: 6,
            padding: "10px 12px",
            fontSize: 11,
            boxShadow: "0 4px 14px rgba(0,0,0,0.5)",
            maxWidth: 250,
          }}
        >
          <div
            style={{
              fontWeight: 700,
              color: "#00d6b5",
              marginBottom: 6,
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <span>FRA 3D Atlas Legend</span>
            <button
              type="button"
              onClick={onToggleLegend}
              style={{ background: "none", border: "none", color: "#8bb4bd", cursor: "pointer", padding: 0 }}
            >
              <X size={12} />
            </button>
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 5, fontSize: 10 }}>
            <span>● States / Dist</span>
            <span style={{ color: "#38bdf8" }}>Cyan / Teal</span>
            <span>● IFR (Form-A)</span>
            <span style={{ color: "#f97316" }}>Orange</span>
            <span>● CR (Form-B)</span>
            <span style={{ color: "#a855f7" }}>Purple</span>
            <span>● CFR (Form-C)</span>
            <span style={{ color: "#22d3ee" }}>Cyan</span>
            <span>● Approved Title</span>
            <span style={{ color: "#10b981" }}>Green</span>
            <span>● Pending / Verify</span>
            <span style={{ color: "#f59e0b" }}>Amber</span>
            <span>● Forest Cover</span>
            <span style={{ color: "#22c55e" }}>Emerald</span>
            <span>● Agri / Fields</span>
            <span style={{ color: "#eab308" }}>Gold</span>
            <span>● Water Body</span>
            <span style={{ color: "#0ea5e9" }}>Sky Blue</span>
            <span>■ 3D Buildings</span>
            <span style={{ color: "#e2e8f0" }}>Extruded (z≥13)</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default AtlasMap;
