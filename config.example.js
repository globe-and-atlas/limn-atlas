// Example of public browser settings only. CDSE and Earth Engine credentials
// belong in the tile server environment, never in browser JavaScript.
//
// The Atlas viewer renders tiles via Google Earth Engine. Real Earth Engine
// service-account credentials belong on your backend (server/gee_tile_server.mjs)
// only — never in this browser-side config.
window.CONFIG = {
    ATLAS_GEE_TILE_ENDPOINT: "/api/gee/tiles",
    ATLAS_IMAGE_PROVIDER: "gee",
    GEE_API_KEY: "YOUR_OPTIONAL_GEE_BROWSER_API_KEY_HERE",
    ALLOW_SENTINEL_FALLBACK: false,
    ATLAS_SENTINEL_CREDIT_GUARD: true,
    ATLAS_SENTINEL_LIVE_TILES: false,
    ATLAS_SENTINEL_MIN_ZOOM: 14,
    ATLAS_WMS_SOURCE: "configured", // "configured" or "viewer"; the Atlas HUD can switch this per session
    // Optional alternate WMS source for the SAR/TROPOMI demo overlays. Blank
    // uses the built-in fallback WMS endpoint. Override with a real WMS
    // configuration instance id or full WMS URL; Copernicus Browser/Viewer ids
    // that begin with "sh-" are not accepted by the OGC WMS endpoint.
    ATLAS_VIEWER_INSTANCE_ID: "",
    ATLAS_VIEWER_WMS_URL: "",

    // Optional Sentinel Hub WMS settings.
    // Leave blank to use the built-in fallback WMS endpoint.
    SH_WMS_URL: "",
    // Optical formulas use L2A reflectance, SCL scene classification, and CLM.
    // An alternate WMS instance must provide an equivalent Sentinel-2 L2A layer.
    SH_WMS_LAYER: "SENTINEL-2-L2A",
    ATLAS_WMS_LAYER: "SENTINEL-2-L2A"
};
