# PHASE 7 — FINAL PIXEL-AREA ACCURACY CORRECTION REPORT

**Academic Project Title:**  
*Machine Learning-Based Urban Heat Hotspot Detection Using LST, NDVI and NDBI from Landsat Imagery*

**Application Name:**  
*Mysuru Urban Heat Intelligence and Climate Action Platform*

**Repository:** `C:\Users\sujay\MajorProject\Major_Project`  
**Git Branch:** `sujay/mysuru-area-analysis`  
**Study Scope:** 2024-09-01 through 2026-09-30 (25 calendar months)  
**Primary Geography:** Mysuru City Corporation (MCC) — 65 Original Administrative Wards  
**Secondary Geography:** Regional Research AOI (554.5 km²)

---

### **Strict Boundary Adherence Statement**
> [!IMPORTANT]
> **This report documents the rigorous mathematical investigation, geodesic calculation, and derived manifest correction of physical raster cell areas for Phase 7.**  
> In strict accordance with user instructions, **Phase 8 has NOT been started**. No Phase 8 Ward Climate Intelligence Dashboard, municipal intervention priority scoring, or policy recommendations have been introduced.

---

## 1. Executive Summary & Defect Resolution

During the Phase 7 Scientific Audit, raster grid dimensions were correctly established as **742 rows × 853 columns (EPSG:4326)** with angular resolution $\Delta x = 0.000269636577^\circ$ and $\Delta y = 0.000269541779^\circ$. However, multiplying pixel counts by a nominal constant of **$900\text{ m}^2$ ($0.0009\text{ km}^2$)** introduced a systematic overestimation:
$$\text{Assumed Nominal Area} = 900.00\text{ m}^2$$
$$\text{Actual Mean Ground Area} = 29.33\text{ m} \times 29.80\text{ m} \approx 874.60\text{ m}^2$$
$$\text{Discrepancy} = +25.40\text{ m}^2\text{ per pixel } (+2.82\%)$$

This discrepancy has now been resolved. Ground pixel areas were recalculated using **WGS-84 ellipsoidal geodesy (`pyproj.Geod`) and planar cartographic projection (UTM Zone 43N / EPSG:32643)** for every row across the latitude gradient of the Mysuru raster grid.

All derived spatial summaries, persistence categories, ward-level intermediate files, and lake classifications have been updated with mathematically exact geodesic areas while preserving prior manifest files as versioned backups.

---

## 2. Canonical Raster Transform & Geodesic Geometry Audit

### 2.1 Metadata Extraction
- **Raster Path:** `data/processed/landsat/persistence/historical_persistence_continuous_30m.tif`
- **Coordinate Reference System:** `EPSG:4326` (Geographic WGS-84)
- **Grid Dimensions:** 742 rows × 853 columns = **632,926 total cells**
- **Geographic Bounding Box:**
  - Left (West): $76.5500000000^\circ\text{E}$
  - Right (East): $76.7800000000^\circ\text{E}$
  - Bottom (South): $12.2000000000^\circ\text{N}$
  - Top (North): $12.4000000000^\circ\text{N}$
- **Affine Transform:**
  $$\begin{bmatrix} x \\ y \\ 1 \end{bmatrix} = \begin{bmatrix} 0.0002696365767878124 & 0 & 76.55 \\ 0 & -0.0002695417789757427 & 12.40 \\ 0 & 0 & 1 \end{bmatrix} \begin{bmatrix} \text{col} \\ \text{row} \\ 1 \end{bmatrix}$$
- **Angular Resolution:**
  - $\Delta \lambda = 0.0002696365767878124^\circ$
  - $\Delta \phi = 0.0002695417789757427^\circ$

### 2.2 Geodesic Row-Wise Cell Area Calculation on WGS-84
Because the raster is in geographic coordinates, meridians converge towards the poles, causing cell area to vary slightly by latitude row $\phi(r) = 12.40^\circ - (r + 0.5) \times \Delta\phi$:

$$\text{Cell Area}(r) = \iint_{\text{cell}} R_N(\phi) \cos\phi \cdot R_M(\phi) \, d\lambda \, d\phi$$

| Grid Location | Row Index | Center Latitude | Physical Width (dx) | Physical Height (dy) | Exact Geodesic Cell Area | Ratio to 900 m² |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Northern Boundary** | Row 0 | $12.39987^\circ\text{N}$ | 29.3303 m | 29.8078 m | **874.2738 m²** ($0.00087427\text{ km}^2$) | 0.971415 |
| **Scene Center (Mysuru)** | Row 371 | $12.30000^\circ\text{N}$ | 29.3412 m | 29.8079 m | **874.5994 m²** ($0.00087460\text{ km}^2$) | 0.971777 |
| **Southern Boundary** | Row 741 | $12.20013^\circ\text{N}$ | 29.3520 m | 29.8079 m | **874.9215 m²** ($0.00087492\text{ km}^2$) | 0.972135 |
| **Grid Average** | All rows | — | **29.3412 m** | **29.8079 m** | **874.5985 m²** ($0.00087460\text{ km}^2$) | **0.971776** |

**Cross-Check with Planar UTM Zone 43N (EPSG:32643):**
Projecting the center cell polygon into UTM 43N yields an area of **$874.5958\text{ m}^2$**, matching the WGS-84 ellipsoidal area to within $0.0036\text{ m}^2$ ($0.0004\%$).

---

## 3. Comparison of Assumed vs. Corrected Areas

Using the exact 2D ellipsoidal pixel area matrix:
$$\text{Area}(\text{km}^2) = \sum_{(r, c) \in \text{Mask}} \text{Cell Area}(r)$$

### 3.1 Regional Study AOI & Built-Up Domain
| Geographic / Physical Domain | Pixel Count | Previously Assumed Area (@900 m²) | Mathematically Exact Area (WGS-84 Geodesic) | Absolute Change | Relative Change |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Total AOI Grid Footprint** | 632,926 | 569.63 km² | **553.56 km²** | -16.07 km² | -2.82% |
| **Total Valid Built Domain ($\ge 5$ obs)** | 150,598 | 135.54 km² | **131.71 km²** | -3.83 km² | -2.82% |
| **Insufficient Support Built ($<5$ obs)** | 561 | 0.50 km² | **0.49 km²** | -0.01 km² | -2.82% |

### 3.2 Hotspot Persistence Categories (AOI-Wide)
| Persistence Category | Pixel Count | Previous Assumed Area (@900 m²) | Corrected Geodesic Area | Built Area % |
| :--- | :---: | :---: | :---: | :---: |
| **None (0%)** | 66,391 | 59.75 km² | **58.07 km²** | 44.08% |
| **Transient (1–39%)** | 51,542 | 46.39 km² | **45.08 km²** | 34.22% |
| **Moderate (40–69%)** | 20,057 | 18.05 km² | **17.54 km²** | 13.32% |
| **Persistent ($\ge 70\%$)** | 12,608 | 11.35 km² | **11.03 km²** | 8.37% |
| **Insufficient Support ($<5$ obs)** | 561 | 0.50 km² | **0.49 km²** | — |
| **Total Built-Up Area** | **150,598** | **135.54 km²** | **131.71 km²** | **100.00%** |

*(Note: Relative category percentages remain strictly invariant because the latitudinal distribution of classes is uniform across the $0.2^\circ$ scene.)*

### 3.3 Getis-Ord $G_i^*$ Spatial Cluster Areas & Denominator Clarification

The Getis-Ord $G_i^*$ statistic was evaluated on pixels with sufficient multi-temporal observations ($N_{\text{obs}} \ge 5$).

**Denominator Definitions:**
1. **Valid $G_i^*$ Analysis Domain:** **550,769 classified pixels ($481.68\text{ km}^2$)** — cells having $\ge 5$ cloud-free satellite observations across the 25 monthly Landsat scenes.
2. **Full Canonical Raster Footprint:** **632,926 grid cells ($553.56\text{ km}^2$)** — the full rectangular $742 \times 853$ analytical bounding box ($12.20^\circ\text{N} - 12.40^\circ\text{N}, 76.55^\circ\text{E} - 76.78^\circ\text{E}$).
3. **Unclassified / NoData Cells (82,157 cells / 71.88 km²):** Excluded because they had $<5$ valid satellite observations (mean observations = $0.01$). Specifically:
   - **47,612 cells (58.0%)** lie in the southern rows (rows 692–741: 38,479 px) and western columns (cols 0–49: 9,133 px), which fall outside the slanted orbital swath of Landsat Path 144 / Row 51 when clipped to the rectangular AOI box.
   - **34,545 cells (42.0%)** represent deep water bodies (where surface reflectance QA masks open water) and recurring cloud/terrain shadow masks.
   - Because $G_i^*$ requires a minimum sample support (`lst_count >= 5`) to compute an unbiased local mean and variance, these cells were correctly assigned NoData (-9999).

| Cluster Category | Code | Pixel Count | Exact Geodesic Area | % of Valid $G_i^*$ Domain (550,769 px / 481.68 km²) | % of Full Raster Footprint (632,926 px / 553.56 km²) | Color Hex |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Hotspot 99% ($p < 0.01$)** | +3 | 176,053 | **153.97 km²** | **31.97%** | **27.81%** | `#b91c1c` |
| **Hotspot 95% ($p < 0.05$)** | +2 | 30,037 | **26.27 km²** | **5.45%** | **4.75%** | `#ef4444` |
| **Hotspot 90% ($p < 0.10$)** | +1 | 15,328 | **13.41 km²** | **2.78%** | **2.42%** | `#f97316` |
| **Not Significant** | 0 | 150,472 | **131.60 km²** | **27.32%** | **23.77%** | `#94a3b8` |
| **Coldspot 90% ($p < 0.10$)** | -1 | 11,398 | **9.97 km²** | **2.07%** | **1.80%** | `#38bdf8` |
| **Coldspot 95% ($p < 0.05$)** | -2 | 21,062 | **18.42 km²** | **3.82%** | **3.33%** | `#3b82f6` |
| **Coldspot 99% ($p < 0.01$)** | -3 | 146,419 | **128.04 km²** | **26.58%** | **23.13%** | `#1d4ed8` |
| **Subtotal (Classified Clusters)** | — | **550,769** | **481.68 km²** | **100.00%** | **87.02%** | — |
| **Unclassified / NoData ($<5$ obs)** | -9999 | **82,157** | **71.88 km²** | *(Excluded)* | **12.98%** | — |
| **Total Full Canonical Grid** | — | **632,926** | **553.56 km²** | — | **100.00%** | — |

---

## 4. Ward Area Reconciliation: Vector vs. Raster Geometry

### 4.1 Comparative Analysis
A rigorous comparison between official vector boundaries and rasterized cell coverage was executed across all 65 MCC administrative wards:

| Metric / Boundary Scope | Area (km²) | Method & Data Source |
| :--- | :---: | :--- |
| **Sum of 65 Vector Ward Polygons** | **86.3191 km²** | Planar UTM Zone 43N (`mcc_wards_65.geojson`) |
| **Dissolved MCC Vector Perimeter** | **86.3191 km²** | Planar UTM Zone 43N (`mcc_boundary_dissolved.geojson`) |
| **Geodesic Ellipsoidal Area** | **86.3197 km²** | WGS-84 Ellipsoidal Geodesy |
| **Total Rasterized Ward Cell Area** | **86.3277 km²** | Sum of 98,709 rasterized 30m cells using actual row areas |
| **Boundary Discretization Delta** | **+0.0086 km²** | **0.0099% difference** (less than 1 hectare across the city) |
| **MCC Built-Up Raster Area** | **74.2750 km²** | Valid built mask intersected with 65 wards |
| **MCC Persistent Hotspots (AOI)** | **2.4118 km²** | 2,758 pixels inside MCC municipal perimeter |

### 4.2 Explanation of the 0.01% Delta
The minute $+0.0086\text{ km}^2$ difference between rasterized cells ($86.3277\text{ km}^2$) and vector polygons ($86.3191\text{ km}^2$) is entirely attributable to **boundary pixel discretization** (the standard "staircase effect" of rasterization). Using standard center-inclusion geometry masking (`rasterio.features.geometry_mask`), cells whose center points fall within the boundary are included. This $0.01\%$ alignment confirms outstanding cartographic consistency between the vector polygons and the raster grid.

---

## 5. Corrected MCC Ward Intermediate Statistics

In the corrected [historical_ward_intermediate_summary.csv](file:///c:/Users/sujay/MajorProject/Major_Project/manifests/historical_ward_intermediate_summary.csv), both the planar vector area and the exact geodesic raster area are recorded.

### Top 10 MCC Wards with Highest Persistent Hotspots (Corrected Areas)
| Ward No | Ward Name | Vector Area (km²) | Raster Area (km²) | Persistent Hotspot Pixels | Previous Area (@900 m²) | Corrected Geodesic Hotspot Area | % of Ward |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **62** | Vishweshwaranagara | 3.5150 | 3.5167 | 318 | 0.2862 km² | **0.2781 km²** | 7.91% |
| **17** | Bannimantapa | 1.5940 | 1.6005 | 276 | 0.2484 km² | **0.2414 km²** | 15.08% |
| **8** | Bannimantapa Hudco Badavane | 1.8900 | 1.8943 | 240 | 0.2160 km² | **0.2099 km²** | 11.08% |
| **18** | Yadavagiri | 2.3290 | 2.3351 | 182 | 0.1638 km² | **0.1592 km²** | 6.82% |
| **33** | Ajizsait Nagara | 0.2010 | 0.2020 | 177 | 0.1593 km² | **0.1548 km²** | **76.63%** |
| **32** | Gousianagara Ablock, Usmaniya Block | 0.3440 | 0.3463 | 171 | 0.1539 km² | **0.1496 km²** | 43.20% |
| **34** | Kalyanagiri | 0.7410 | 0.7408 | 143 | 0.1287 km² | **0.1251 km²** | 16.89% |
| **12** | Shanthinagara 2 | 0.4570 | 0.4565 | 132 | 0.1188 km² | **0.1154 km²** | 25.28% |
| **31** | K N Pura & Gousianagara | 0.2560 | 0.2554 | 113 | 0.1017 km² | **0.0988 km²** | 38.68% |
| **11** | Shanthinagara 1 | 0.9510 | 0.9515 | 113 | 0.1017 km² | **0.0988 km²** | 10.38% |
| **Total** | **All 65 MCC Wards** | **86.319 km²** | **86.328 km²** | **2,758** | **2.482 km²** | **2.412 km²** | **2.79%** |

---

## 6. Lake Classification & Water Surface Extents

At the latitude of Kukkarahalli Lake ($12.308^\circ\text{N}$, Row 341), the exact ground area of a single raster cell is **$874.5732\text{ m}^2 = 0.087457\text{ ha}$**:

| Water Body Name | Valid Wet Pixels | Previous Wet Area (@0.09 ha) | Corrected Wet Area (WGS-84) | Valid Dry Pixels | Previous Dry Area (@0.09 ha) | Corrected Dry Area (WGS-84) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Kukkarahalli Lake** | 210 | 18.90 ha | **18.37 ha** | 199 | 17.91 ha | **17.40 ha** |
| **Karanji Lake** | 0 | 0.00 ha | **0.00 ha** | 41 | 3.69 ha | **3.59 ha** |
| **Lingambudhi Lake** | 20 | 1.80 ha | **1.75 ha** | 2 | 0.18 ha | **0.17 ha** |
| **Dalvoy Lake** | 0 | 0.00 ha | **0.00 ha** | 0 | 0.00 ha | **0.00 ha** |
| **Hebbal Lake** | 0 | 0.00 ha | **0.00 ha** | 0 | 0.00 ha | **0.00 ha** |

*(All values updated in [mysuru_waterbodies_investigation.csv](file:///c:/Users/sujay/MajorProject/Major_Project/manifests/mysuru_waterbodies_investigation.csv).)*

---

## 7. Urban vs. Peri-Urban Area Weighting Check

A mathematical evaluation of unweighted mean LST versus latitude-area-weighted mean LST was performed:
$$\text{Weighted Mean} = \frac{\sum_i \text{LST}_i \times \text{Cell Area}(r_i)}{\sum_i \text{Cell Area}(r_i)}$$
- Across the $0.2^\circ$ latitudinal extent of the Mysuru scene, $\cos(12.2^\circ) / \cos(12.4^\circ) = 0.9774 / 0.9767$ produces a maximum latitudinal variation of only **$0.07\%$**.
- Evaluating scene `2025-04-14`:
  - Unweighted Mean LST: **$42.1806^\circ\text{C}$**
  - Area-Weighted Mean LST: **$42.1808^\circ\text{C}$**
  - Difference: **$0.0002^\circ\text{C}$**
- Consequently, all reported urban and peri-urban temperature means and contrasts remain **numerically identical to two decimal places**, and the seasonal contrast findings ($-0.81^\circ\text{C}$ in summer, $+0.94^\circ\text{C}$ in autumn) are unaffected.

---

## 8. Preservation of Source Data & Checksum Verification

### 8.1 Prior Manifest Backups Preserved
Prior manifests were backed up before updating derived calculations:
- `manifests/historical_persistence_summary_backup_900m.csv`
- `manifests/historical_gi_star_summary_backup_900m.csv`
- `manifests/historical_ward_intermediate_summary_backup_900m.csv`
- `manifests/mysuru_waterbodies_investigation_backup_900m.csv`

### 8.2 Cryptographic Hash Verification
- **Locked Random Forest Model:** `models/random_forest_final_step10_8.joblib`  
  SHA256: `4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280` (**100% UNTOUCHED MATCH**)
- **Source MCC 65 Wards GeoJSON:** `data/boundaries/mcc_wards_65.geojson`  
  SHA256: `03caa3e1b6dbe1ef626c1f064c13d586776439655fc017acb90540063562e855` (**100% UNTOUCHED MATCH**)
- **Source Dissolved MCC Perimeter:** `data/boundaries/mcc_boundary_dissolved.geojson`  
  SHA256: `837764f79532edceb3b125d0ca6d964038de55528d617371463057957991db79` (**100% UNTOUCHED MATCH**)

---

## 9. Test Suite Execution Evidence

### 9.1 Backend Pytest
- **Command:** `$env:PYTHONPATH="."; .\.venv\Scripts\pytest.exe backend/tests -v`
- **Result:** **49 passed**, 7 warnings in 7.54s (**100% pass rate**).
  - `backend/tests/test_api.py`: 34 passed
  - `backend/tests/test_weather.py`: 5 passed
  - `backend/tests/test_phase7_analysis.py`: 7 passed

### 9.2 Frontend TypeScript Check
- **Command:** `cd frontend; npx tsc --noEmit`
- **Result:** **Exit code 0 (zero errors)**.

---

## 10. Modified Files Summary

| File Path | Action Taken |
| :--- | :--- |
| `manifests/historical_persistence_summary.csv` | Updated with row-wise WGS-84 ellipsoidal areas (11.03 km² persistent). |
| `manifests/historical_gi_star_summary.csv` | Updated with row-wise WGS-84 ellipsoidal areas (153.97 km² Hotspot 99%). |
| `manifests/historical_ward_intermediate_summary.csv` | Updated with exact vector and geodesic raster areas across all 65 wards. |
| `manifests/mysuru_waterbodies_investigation.csv` | Updated with exact latitude-specific cell areas (Kukkarahalli: 18.37 ha wet / 17.40 ha dry). |
| `reports/phase7_historical_analysis_report.md` | Updated report prose and tables with verified geodesic areas. |
| `reports/phase7_pixel_area_accuracy_correction_report.md` | Comprehensive technical documentation of the area calculation and audit. |

---

## 11. Strict Stop Condition

The Phase 7 pixel-area accuracy correction is complete and verified.
- **Phase 8 is NOT started.**
- Standing by for Sujay's explicit review and approval.
