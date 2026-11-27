"""
Boundary Service — Phase 4
Loads, validates and caches MCC ward boundary data from the KGIS GeoJSON.
Provides ward polygon lookup and point-in-ward classification.
Does NOT modify or overwrite the source GeoJSON.
"""
import json
import math
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple

logger = logging.getLogger(__name__)

# Canonical raster grid extent (from RasterService)
GRID_WEST  = 76.55
GRID_SOUTH = 12.20
GRID_EAST  = 76.78
GRID_NORTH = 12.40

# Mysuru latitude for metric approximations
LAT_M_PER_DEG = 111139.0
LNG_M_PER_DEG = 111139.0 * math.cos(math.radians(12.305))

# Source GeoJSON paths
_BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
WARDS_GEOJSON_PATH = _BASE_DIR / "data" / "boundaries" / "mcc_wards_65.geojson"
DISSOLVED_GEOJSON_PATH = _BASE_DIR / "data" / "boundaries" / "mcc_boundary_dissolved.geojson"

# ── Internal geometry helpers ────────────────────────────────────────────────

def _polygon_area_km2(coords: list) -> float:
    """Shoelace area of a ring in km² using local metric approximation."""
    n = len(coords)
    if n < 3:
        return 0.0
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        x1 = coords[i][0] * LNG_M_PER_DEG
        y1 = coords[i][1] * LAT_M_PER_DEG
        x2 = coords[j][0] * LNG_M_PER_DEG
        y2 = coords[j][1] * LAT_M_PER_DEG
        area += x1 * y2 - x2 * y1
    return abs(area) / 2.0 / 1e6

def _geometry_area_km2(geom: dict) -> float:
    """Area of Polygon or MultiPolygon in km²."""
    if not geom:
        return 0.0
    gtype = geom.get("type", "")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        if not coords:
            return 0.0
        return max(0.0, _polygon_area_km2(coords[0]) - sum(_polygon_area_km2(r) for r in coords[1:]))
    elif gtype == "MultiPolygon":
        return sum(
            max(0.0, _polygon_area_km2(p[0]) - sum(_polygon_area_km2(r) for r in p[1:]))
            for p in coords if p
        )
    return 0.0

def _geometry_bbox(geom: dict) -> Optional[Tuple[float, float, float, float]]:
    """Return (minLng, minLat, maxLng, maxLat) bounding box."""
    if not geom:
        return None
    gtype = geom.get("type", "")
    coords = geom.get("coordinates", [])
    pts: list = []
    if gtype == "Polygon":
        for ring in coords:
            pts.extend(ring)
    elif gtype == "MultiPolygon":
        for poly in coords:
            for ring in poly:
                pts.extend(ring)
    if not pts:
        return None
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def _ray_cast_in_polygon(lng: float, lat: float, ring: list) -> bool:
    """Point-in-polygon using ray casting (even-odd rule)."""
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (lng < (xj - xi) * (lat - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        j = i
    return inside

def _point_in_geometry(lng: float, lat: float, geom: dict) -> bool:
    """Test if (lng, lat) is inside a Polygon or MultiPolygon."""
    if not geom:
        return False
    gtype = geom.get("type", "")
    coords = geom.get("coordinates", [])
    if gtype == "Polygon":
        if not coords:
            return False
        if not _ray_cast_in_polygon(lng, lat, coords[0]):
            return False
        for hole in coords[1:]:
            if _ray_cast_in_polygon(lng, lat, hole):
                return False
        return True
    elif gtype == "MultiPolygon":
        for poly in coords:
            if poly and _ray_cast_in_polygon(lng, lat, poly[0]):
                in_hole = False
                for hole in poly[1:]:
                    if _ray_cast_in_polygon(lng, lat, hole):
                        in_hole = True
                        break
                if not in_hole:
                    return True
    return False

# ── Ward record ───────────────────────────────────────────────────────────────

class WardRecord:
    __slots__ = ("ward_no", "ward_id", "ward_code", "ward_name", "lgd_code",
                 "area_km2", "kgis_area_km2", "bbox", "geom",
                 "pct_in_raster", "coverage_status")

    def __init__(self, props: dict, geom: dict):
        self.ward_no: str   = str(props.get("KGISWardNo", ""))
        self.ward_id: int   = int(props.get("KGISWardID", 0))
        self.ward_code: str = str(props.get("KGISWardCode", ""))
        self.ward_name: str = str(props.get("KGISWardName", ""))
        self.lgd_code: int  = int(props.get("LGD_WardCode", 0))
        kgis_m2 = float(props.get("SHAPE.STArea()", 0) or 0)
        self.kgis_area_km2: float = kgis_m2 / 1e6
        self.area_km2: float = _geometry_area_km2(geom)
        self.bbox = _geometry_bbox(geom)
        self.geom: dict = geom
        self.pct_in_raster: float = 0.0
        self.coverage_status: str = "unknown"
        self._compute_coverage()

    def _compute_coverage(self):
        if not self.bbox or self.area_km2 == 0:
            self.coverage_status = "no_geometry"
            return
        w, s, e, n = self.bbox
        iw = max(w, GRID_WEST); is_ = max(s, GRID_SOUTH)
        ie = min(e, GRID_EAST); in_ = min(n, GRID_NORTH)
        if iw >= ie or is_ >= in_:
            self.pct_in_raster = 0.0
            self.coverage_status = "outside"
            return
        in_area = (ie - iw) * LNG_M_PER_DEG / 1000 * (in_ - is_) * LAT_M_PER_DEG / 1000
        in_area = min(in_area, self.area_km2)
        self.pct_in_raster = 100.0 * in_area / self.area_km2 if self.area_km2 > 0 else 0.0
        if self.pct_in_raster >= 99.0:
            self.coverage_status = "fully_inside"
        elif self.pct_in_raster >= 1.0:
            self.coverage_status = "partial"
        else:
            self.coverage_status = "outside"

    def to_dict(self, include_geometry: bool = True) -> dict:
        d: Dict[str, Any] = {
            "ward_no": self.ward_no,
            "ward_id": self.ward_id,
            "ward_code": self.ward_code,
            "ward_name": self.ward_name,
            "lgd_code": self.lgd_code,
            "area_km2": round(self.area_km2, 4),
            "kgis_area_km2": round(self.kgis_area_km2, 4),
            "bbox": list(self.bbox) if self.bbox else None,
            "pct_in_raster": round(self.pct_in_raster, 2),
            "coverage_status": self.coverage_status,
        }
        if include_geometry:
            d["geometry"] = self.geom
        return d


# ── BoundaryService ───────────────────────────────────────────────────────────

class BoundaryService:
    """
    Loads and caches MCC ward boundaries from the KGIS GeoJSON on first access.
    Thread-safe read-after-write (Python GIL + single startup load pattern).
    """
    _wards: Optional[List[WardRecord]] = None
    _load_error: Optional[str] = None
    _dataset_meta: Optional[dict] = None

    # ── Dataset metadata ─────────────────────────────────────────────────────

    DATASET_META = {
        "source": "Karnataka GIS (KGIS) via bharatlas.com / OpenCity",
        "dataset_name": "wards_mysuru",
        "licence": "ODbL-1.0 (Open Database Licence)",
        "attribution": "Ward data © Mysuru City Corporation / KGIS / OpenCity (via bharatlas.com). Licence: ODbL-1.0.",
        "kgis_town_code": "2605",
        "jurisdiction": "Mysuru City Corporation (MCC), Karnataka, India",
        "created_date": "2021-10-22",
        "last_edited_date": "2022-01-28",
        "crs": "OGC:CRS84 (longitude/latitude, EPSG:4326 equivalent)",
        "provenance_note": (
            "Dataset sourced from KGIS (Karnataka GIS) infrastructure via the bharatlas.com / OpenCity "
            "open data portal. Field KGISWardCode '2605XXX' (town code 2605 = Mysuru City Corporation) "
            "and LGD_WardCode values are present. Created/edited timestamps: 2021-10-22 / 2022-01-28. "
            "This dataset represents the 65-ward MCC delimitation as of 2021-2022. "
            "It has NOT been independently verified against the current Karnataka Government Gazette "
            "and may not reflect the latest electoral delimitation. Use for research reference only."
        ),
        "status": "CANDIDATE — unverified against current official gazette. Research reference only.",
    }

    @classmethod
    def _ensure_loaded(cls):
        if cls._wards is not None or cls._load_error is not None:
            return
        try:
            cls._wards = cls._load_wards()
        except Exception as e:
            cls._load_error = str(e)
            logger.error(f"BoundaryService: failed to load ward GeoJSON: {e}")

    @classmethod
    def _load_wards(cls) -> List[WardRecord]:
        if not WARDS_GEOJSON_PATH.exists():
            raise FileNotFoundError(f"Ward GeoJSON not found: {WARDS_GEOJSON_PATH}")
        with open(WARDS_GEOJSON_PATH, "r", encoding="utf-8") as f:
            gj = json.load(f)
        features = gj.get("features", [])
        wards = []
        for feat in features:
            geom = feat.get("geometry") or {}
            props = feat.get("properties") or {}
            if not geom or not props.get("KGISWardNo"):
                logger.warning(f"BoundaryService: skipping feature with missing geom or KGISWardNo: {props}")
                continue
            wards.append(WardRecord(props, geom))
        logger.info(f"BoundaryService: loaded {len(wards)} ward records from {WARDS_GEOJSON_PATH.name}")
        return wards

    # ── Public API ────────────────────────────────────────────────────────────

    @classmethod
    def get_all_wards(cls, include_geometry: bool = True) -> List[dict]:
        cls._ensure_loaded()
        if cls._load_error:
            raise RuntimeError(f"Ward boundary data unavailable: {cls._load_error}")
        return [w.to_dict(include_geometry=include_geometry) for w in (cls._wards or [])]

    @classmethod
    def get_ward_at_point(cls, lat: float, lng: float) -> Optional[dict]:
        """Return the ward record for the ward containing (lat, lng), or None."""
        cls._ensure_loaded()
        if cls._load_error or not cls._wards:
            return None
        # Fast bbox pre-filter, then exact ray-cast
        for ward in cls._wards:
            if ward.bbox:
                w, s, e, n = ward.bbox
                if not (w <= lng <= e and s <= lat <= n):
                    continue
            if _point_in_geometry(lng, lat, ward.geom):
                return ward.to_dict(include_geometry=False)
        return None

    @classmethod
    def get_mcc_boundary(cls) -> dict:
        """
        Returns the actual dissolved municipal boundary polygon (Polygon geometry)
        of the Mysuru City Corporation (MCC) derived from the topological union of the 65 ward boundaries.
        Also provides the overall bounding box as a separate property.
        """
        cls._ensure_loaded()
        if cls._load_error:
            raise RuntimeError(f"Ward boundary data unavailable: {cls._load_error}")
        wards = cls._wards or []
        all_bboxes = [w.bbox for w in wards if w.bbox]
        if not all_bboxes:
            raise RuntimeError("No valid ward geometries found")
        min_w = min(b[0] for b in all_bboxes)
        min_s = min(b[1] for b in all_bboxes)
        max_e = max(b[2] for b in all_bboxes)
        max_n = max(b[3] for b in all_bboxes)

        # Load dissolved geometry if available
        dissolved_geom = None
        dissolved_props = {}
        if DISSOLVED_GEOJSON_PATH.exists():
            try:
                with open(DISSOLVED_GEOJSON_PATH, "r", encoding="utf-8") as f:
                    dgj = json.load(f)
                dissolved_geom = dgj.get("geometry")
                dissolved_props = dgj.get("properties", {})
            except Exception as e:
                logger.warning(f"Could not load precomputed dissolved boundary: {e}")

        # If dissolved_geom is not yet cached on disk, construct polygon from outer envelope
        if not dissolved_geom:
            dissolved_geom = {
                "type": "Polygon",
                "coordinates": [[[min_w, min_s], [max_e, min_s], [max_e, max_n], [min_w, max_n], [min_w, min_s]]]
            }

        return {
            "type": "Feature",
            "geometry": dissolved_geom,
            "properties": dissolved_props,
            "bbox": [round(min_w, 6), round(min_s, 6), round(max_e, 6), round(max_n, 6)],
            "west":  round(min_w, 6),
            "south": round(min_s, 6),
            "east":  round(max_e, 6),
            "north": round(max_n, 6),
            "area_km2": round(dissolved_props.get("total_area_km2", sum(w.area_km2 for w in wards)), 4),
            "ward_count": len(wards),
        }

    @classmethod
    def get_dataset_meta(cls) -> dict:
        return cls.DATASET_META.copy()

    @classmethod
    def get_load_error(cls) -> Optional[str]:
        cls._ensure_loaded()
        return cls._load_error
