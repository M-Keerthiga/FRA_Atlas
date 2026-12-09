import React, { useCallback, useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import {
  AlertCircle,
  Compass,
  Layers,
  LocateFixed,
  Maximize2,
  Minimize2,
  Mountain,
  Plus,
  Minus,
  RefreshCw,
  Ruler,
  X,
} from "lucide-react";

export type MapToolMode = "none" | "distance" | "area" | "elevation";
export type BasemapKey = "satellite" | "osm";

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
  states: { color: "#00d6b5", radius: 7, fillOpacity: 0.12, kind: "polygon" },
  districts: { color: "#38bdf8", radius: 8, fillOpacity: 0.16, kind: "polygon" },
  blocks: { color: "#818cf8", radius: 6, fillOpacity: 0.14, kind: "polygon" },
  villages: { color: "#facc15", radius: 5, fillOpacity: 0.22, kind: "polygon" },
  claims_ifr: { color: "#f97316", radius: 6, fillOpacity: 0.25, kind: "circle" },
  claims_cr: { color: "#a855f7", radius: 7, fillOpacity: 0.25, kind: "circle" },
  claims_cfr: { color: "#22d3ee", radius: 7, fillOpacity: 0.25, kind: "circle" },
  forest_cover: { color: "#22c55e", radius: 6, fillOpacity: 0.26, kind: "polygon" },
  agriculture: { color: "#eab308", radius: 5, fillOpacity: 0.22, kind: "polygon" },
  water_body: { color: "#0ea5e9", radius: 5, fillOpacity: 0.32, kind: "polygon" },
  settlement: { color: "#fb7185", radius: 5, fillOpacity: 0.25, kind: "circle" },
  lulc: { color: "#14b8a6", radius: 5, fillOpacity: 0.2, kind: "polygon" },
  road_infrastructure: { color: "#cbd5e1", radius: 4, kind: "line" },
  elevation_sample: { color: "#c084fc", radius: 4, kind: "circle" },
};

export const BASEMAP_DEFINITIONS: Record<
  BasemapKey,
  { label: string; style: maplibregl.StyleSpecification }
> = {
  satellite: {
    label: "Esri Satellite Imagery",
    style: {
      version: 8,
      sources: {
        "esri-satellite": {
          type: "raster",
          tiles: [
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
          ],
          tileSize: 256,
          attribution: "Tiles © Esri, Maxar, Earthstar Geographics, USDA, USGS, AeroGRID, IGN, and the GIS User Community",
          maxzoom: 19,
        },
        "esri-transportation": {
          type: "raster",
          tiles: [
            "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}",
          ],
          tileSize: 256,
          maxzoom: 19,
        },
        "esri-labels": {
          type: "raster",
          tiles: [
            "https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
          ],
          tileSize: 256,
          maxzoom: 19,
        },
      },
      layers: [
        {
          id: "esri-satellite-layer",
          type: "raster",
          source: "esri-satellite",
          minzoom: 0,
          maxzoom: 19,
        },
        {
          id: "esri-transportation-layer",
          type: "raster",
          source: "esri-transportation",
          minzoom: 0,
          maxzoom: 19,
        },
        {
          id: "esri-labels-layer",
          type: "raster",
          source: "esri-labels",
          minzoom: 0,
          maxzoom: 19,
        },
      ],
    },
  },
  osm: {
    label: "OpenStreetMap Fallback",
    style: {
      version: 8,
      sources: {
        "osm-tiles": {
          type: "raster",
          tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
          tileSize: 256,
          attribution: "© OpenStreetMap contributors",
        },
      },
      layers: [
        {
          id: "basemap-layer",
          type: "raster",
          source: "osm-tiles",
          minzoom: 0,
          maxzoom: 19,
        },
      ],
    },
  },
};

export const AtlasMap: React.FC<AtlasMapProps> = ({
  viewMode,
  onViewModeChange,
  enabledLayers,
  layerData,
  focusCoordinates,
  focusZoom,
  focusBounds,
  selectedBoundary,
  activeScopeName,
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
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);

  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);
  const [currentBasemap, setCurrentBasemap] = useState<BasemapKey>("satellite");
  const [fallbackNotice, setFallbackNotice] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const toolModeRef = useRef<MapToolMode>(toolMode);
  const clickCbRef = useRef(onMapCoordinateClick);
  const entityCbRef = useRef(onSelectEntity);

  toolModeRef.current = toolMode;
  clickCbRef.current = onMapCoordinateClick;
  entityCbRef.current = onSelectEntity;

  // --------------------------------------------------
  // Helper to attach measurement sources & layers
  // --------------------------------------------------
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

  // --------------------------------------------------
  // Helper to attach selected area boundary highlight
  // --------------------------------------------------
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
          "fill-color": "rgba(0, 214, 181, 0.18)",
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
  // 1. MAP INITIALIZATION & LIFECYCLE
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
      const initialStyle = BASEMAP_DEFINITIONS[currentBasemap].style;

      const map = new maplibregl.Map({
        container,
        style: initialStyle,
        center: [79.5, 21.8], // Central India overview
        zoom: 4.5,
        pitch: viewMode === "3d" ? 55 : 0,
        bearing: viewMode === "3d" ? -14 : 0,
        minZoom: 3,
        maxZoom: 18,
        attributionControl: { compact: true },
      });

      mapRef.current = map;

      // Add scale control
      map.addControl(
        new maplibregl.ScaleControl({ maxWidth: 110, unit: "metric" }),
        "bottom-left"
      );

      // Sizing triggers
      const doResize = () => {
        try {
          if (mapRef.current) mapRef.current.resize();
        } catch {
          // ignore during teardown
        }
      };

      // Handle style loading
      map.on("style.load", () => {
        doResize();
        ensureMeasurementLayers(map);
        ensureSelectedAreaLayers(map);
      });

      // Handle map complete load
      map.on("load", () => {
        doResize();
        ensureMeasurementLayers(map);
        ensureSelectedAreaLayers(map);
        setMapReady(true);
      });

      // Handle tile / resource errors
      map.on("error", (event) => {
        console.warn("FRA Atlas Map warning/error:", event.error);
        if (
          currentBasemap === "satellite" &&
          event.error &&
          event.error.message &&
          event.error.message.includes("tile")
        ) {
          // Auto fallback to OpenStreetMap if Esri tile network is unreachable
          setCurrentBasemap("osm");
          setFallbackNotice(
            "Satellite tiles encountered network delay. Switched to OpenStreetMap fallback basemap."
          );
          try {
            map.setStyle(BASEMAP_DEFINITIONS.osm.style);
          } catch {
            // ignore
          }
        }
      });

      // Map click handler for GIS measurement
      map.on("click", (event) => {
        if (toolModeRef.current !== "none") {
          clickCbRef.current([event.lngLat.lng, event.lngLat.lat]);
        }
      });

      // Safety timeout: reveal map within 3.5s regardless of external tile speed
      const timer = setTimeout(() => {
        doResize();
        setMapReady(true);
      }, 3500);

      // Staggered resize events for CSS layout reflows
      const t1 = setTimeout(doResize, 60);
      const t2 = setTimeout(doResize, 250);
      const t3 = setTimeout(doResize, 600);

      return () => {
        clearTimeout(timer);
        clearTimeout(t1);
        clearTimeout(t2);
        clearTimeout(t3);
      };
    } catch (err: unknown) {
      console.error("FRA Atlas Map initialization failed:", err);
      setMapError(
        err instanceof Error
          ? err.message
          : "Failed to initialize MapLibre GL instance."
      );
    }
  }, [currentBasemap, ensureMeasurementLayers, viewMode]);

  useEffect(() => {
    const cleanup = initMap();

    const container = containerRef.current;
    let resizeObserver: ResizeObserver | null = null;

    if (container && typeof ResizeObserver !== "undefined") {
      resizeObserver = new ResizeObserver(() => {
        if (mapRef.current) {
          try {
            mapRef.current.resize();
          } catch {
            // ignore
          }
        }
      });
      resizeObserver.observe(container);
    }

    const handleWindowResize = () => {
      if (mapRef.current) {
        try {
          mapRef.current.resize();
        } catch {
          // ignore
        }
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
  // 2. BASEMAP SWITCHING
  // --------------------------------------------------
  const switchBasemap = (key: BasemapKey) => {
    if (key === currentBasemap) return;
    setCurrentBasemap(key);
    setFallbackNotice(null);
    const map = mapRef.current;
    if (map) {
      try {
        map.setStyle(BASEMAP_DEFINITIONS[key].style);
      } catch (err) {
        console.error("Failed to switch basemap:", err);
      }
    }
  };

  // --------------------------------------------------
  // 3. 2D / 3D VIEW TOGGLE
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    map.easeTo({
      pitch: viewMode === "3d" ? 55 : 0,
      bearing: viewMode === "3d" ? -14 : 0,
      duration: 550,
    });
  }, [viewMode, mapReady]);

  // --------------------------------------------------
  // 4. SELECTED BOUNDARY HIGHLIGHT SYNCHRONIZATION
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const source = map.getSource("selected-area-source") as
      | maplibregl.GeoJSONSource
      | undefined;
    if (!source) return;

    if (selectedBoundary) {
      source.setData(selectedBoundary);
    } else {
      source.setData({ type: "FeatureCollection", features: [] });
    }
  }, [selectedBoundary, mapReady]);

  // --------------------------------------------------
  // 5. FOCUS BOUNDS & COORDINATES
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
          duration: 900,
          maxZoom: 16.5,
        }
      );
    } else if (focusCoordinates) {
      map.flyTo({
        center: focusCoordinates,
        zoom: focusZoom || 7,
        duration: 850,
      });
    }
  }, [focusBounds, focusCoordinates, focusZoom, mapReady]);

  // --------------------------------------------------
  // 6. GEOJSON LAYER SYNCHRONIZATION (14 LAYERS)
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

      const existingSource = map.getSource(sourceId) as
        | maplibregl.GeoJSONSource
        | undefined;

      if (!existingSource) {
        map.addSource(sourceId, {
          type: "geojson",
          data: geojson,
        });

        // Polygon layers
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

        // Line layers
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

        // Point / Circle layers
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
                  "approved",
                  "#10b981",
                  "rejected",
                  "#ef4444",
                  "#f59e0b",
                ]
              : config.color,
            "circle-radius": config.radius,
            "circle-stroke-color": "#00161d",
            "circle-stroke-width": 1.6,
            "circle-opacity": 0.9,
          },
        });

        // Popup & selection handlers
        const handleFeatureClick = (event: maplibregl.MapLayerMouseEvent) => {
          if (toolModeRef.current !== "none") return;
          const feature = event.features?.[0];
          if (!feature) return;

          const props = (feature.properties || {}) as Record<string, unknown>;
          entityCbRef.current?.(props);

          const title = String(
            props.name || props.claim_number || props.title || layerId
          );
          const rows = Object.entries(props)
            .filter(
              ([key, value]) =>
                value !== null &&
                value !== undefined &&
                value !== "" &&
                key !== "layer"
            )
            .slice(0, 6)
            .map(
              ([key, value]) =>
                `<div><span style="color:#8bb4bd">${key}:</span> <strong>${String(
                  value
                )}</strong></div>`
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
              map.getCanvas().style.cursor =
                toolModeRef.current === "none" ? "pointer" : "crosshair";
            });
            map.on("mouseleave", layerName, () => {
              map.getCanvas().style.cursor =
                toolModeRef.current === "none" ? "" : "crosshair";
            });
          }
        });
      } else {
        existingSource.setData(geojson);
      }

      // Visibility update
      const visibility = visible ? "visible" : "none";
      [fillId, lineId, circleId].forEach((layerName) => {
        if (map.getLayer(layerName)) {
          map.setLayoutProperty(layerName, "visibility", visibility);
        }
      });
    });
  }, [enabledLayers, layerData, mapReady]);

  // --------------------------------------------------
  // 6. MEASUREMENT TOOL SYNCHRONIZATION
  // --------------------------------------------------
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    map.getCanvas().style.cursor = toolMode === "none" ? "" : "crosshair";
    const source = map.getSource("measure-source") as
      | maplibregl.GeoJSONSource
      | undefined;
    if (!source) return;

    const features: GeoJSON.Feature[] = [];

    // Points
    measureCoords.forEach((pt) => {
      features.push({
        type: "Feature",
        geometry: { type: "Point", coordinates: pt },
        properties: {},
      });
    });

    // Lines / Polygons
    if (measureCoords.length >= 2) {
      if (toolMode === "area" && measureCoords.length >= 3) {
        features.push({
          type: "Feature",
          geometry: {
            type: "Polygon",
            coordinates: [[...measureCoords, measureCoords[0]]],
          },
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

    source.setData({
      type: "FeatureCollection",
      features,
    });
  }, [measureCoords, toolMode, mapReady]);

  // View reset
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
        pitch: viewMode === "3d" ? 55 : 0,
        bearing: viewMode === "3d" ? -14 : 0,
        duration: 800,
      }
    );
  };

  const zoomIn = () => mapRef.current?.zoomIn();
  const zoomOut = () => mapRef.current?.zoomOut();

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
        height: isFullscreen ? "100vh" : "600px",
        minHeight: "480px",
        background: "#021820",
        borderRadius: "var(--radius-md)",
        overflow: "hidden",
        border: "1px solid var(--border-bright)",
      }}
    >
      {/* Container Element */}
      <div
        ref={containerRef}
        className="atlas-map-container"
        style={{
          position: "absolute",
          inset: 0,
          width: "100%",
          height: "100%",
          minHeight: "480px",
        }}
      />

      {/* Loading Overlay */}
      {!mapReady && !mapError && (
        <div className="atlas-map-loading">
          <div className="atlas-map-loader" />
          <span style={{ fontWeight: 600 }}>Loading FRA Atlas Map Canvas...</span>
          <span style={{ fontSize: 11, color: "var(--text-secondary)" }}>
            Initializing MapLibre GL & geospatial vector layers
          </span>
        </div>
      )}

      {/* Error Fallback Overlay */}
      {mapError && (
        <div
          className="atlas-map-loading"
          style={{ background: "rgba(7, 24, 32, 0.95)", zIndex: 30 }}
        >
          <AlertCircle size={32} color="#ef4444" />
          <span style={{ fontWeight: 700, color: "#ef4444" }}>
            Map Display Issue Detected
          </span>
          <span style={{ fontSize: 12, maxWidth: "80%", textAlign: "center" }}>
            {mapError}
          </span>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            onClick={initMap}
            style={{ marginTop: 8 }}
          >
            <RefreshCw size={13} /> Retry Map Load
          </button>
        </div>
      )}

      {/* Network Fallback Toast */}
      {fallbackNotice && (
        <div
          style={{
            position: "absolute",
            top: 50,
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
            boxShadow: "0 4px 12px rgba(0,0,0,0.4)",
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
          gap: 8,
          zIndex: 15,
          pointerEvents: "none",
        }}
      >
        {/* Left: 2D/3D & Navigation Chips */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            pointerEvents: "auto",
          }}
        >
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
              title="3D Perspective tilt view"
            >
              <Compass size={12} /> 3D
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={resetIndiaView}
              title="Reset to All-India View"
            >
              <LocateFixed size={12} /> Reset
            </button>
          </div>

          {/* Quick Zoom buttons */}
          <div className="map-chip">
            <button type="button" className="btn btn-sm" onClick={zoomIn} title="Zoom in">
              <Plus size={12} />
            </button>
            <button type="button" className="btn btn-sm" onClick={zoomOut} title="Zoom out">
              <Minus size={12} />
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={toggleFullscreen}
              title="Toggle Fullscreen"
            >
              {isFullscreen ? <Minimize2 size={12} /> : <Maximize2 size={12} />}
            </button>
          </div>
        </div>

        {/* Right: Basemap Selector & Legend */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            pointerEvents: "auto",
          }}
        >
          {/* Satellite GIS Indicator */}
          <div className="map-chip" style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: currentBasemap === "satellite" ? "#00d6b5" : "#f59e0b",
                display: "inline-block",
                boxShadow: currentBasemap === "satellite" ? "0 0 8px #00d6b5" : "none",
              }}
            />
            <span style={{ fontSize: 11, fontWeight: 700, color: "#e6f4f5" }}>
              {currentBasemap === "satellite"
                ? "Satellite GIS (Esri High-Res)"
                : "Basemap (OSM Fallback)"}
            </span>
          </div>

          <div className="map-chip">
            <Mountain size={13} color="#00d6b5" />
            <span style={{ fontSize: 11 }}>
              {elevationSummary?.available
                ? elevationSummary.label
                : "Elevation: Active"}
            </span>
          </div>

          <button
            type="button"
            className={`map-chip ${showLegend ? "active" : ""}`}
            onClick={onToggleLegend}
            title="Toggle Map Legend"
          >
            <Maximize2 size={12} /> Legend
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
                ? `${String(measureResult.area_ha ?? "")} ha (${String(
                    measureResult.area_sqkm ?? ""
                  )} sq.km)`
                : `${String(measureResult.distance_km ?? "")} km (${String(
                    measureResult.distance_m ?? ""
                  )} m)`}
            </span>
          )}

          <button
            type="button"
            className="btn btn-sm"
            onClick={onClearMeasure}
            style={{ fontSize: 11, padding: "2px 8px" }}
          >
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
            background: "#01212b",
            border: "1px solid #197a89",
            borderRadius: 6,
            padding: "10px 12px",
            fontSize: 11,
            boxShadow: "0 4px 14px rgba(0,0,0,0.5)",
            maxWidth: 240,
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
            <span>FRA Atlas Legend</span>
            <button
              type="button"
              onClick={onToggleLegend}
              style={{
                background: "none",
                border: "none",
                color: "#8bb4bd",
                cursor: "pointer",
                padding: 0,
              }}
            >
              <X size={12} />
            </button>
          </div>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "1fr 1fr",
              gap: 5,
              fontSize: 10,
            }}
          >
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

            <span>● In-Review / Pending</span>
            <span style={{ color: "#f59e0b" }}>Amber</span>

            <span>● Forest Cover</span>
            <span style={{ color: "#22c55e" }}>Emerald</span>

            <span>● Agriculture</span>
            <span style={{ color: "#eab308" }}>Gold</span>

            <span>● Water Body</span>
            <span style={{ color: "#0ea5e9" }}>Sky Blue</span>

            <span>● Roads & Infra</span>
            <span style={{ color: "#cbd5e1" }}>Silver</span>
          </div>
        </div>
      )}
    </div>
  );
};

export default AtlasMap;
