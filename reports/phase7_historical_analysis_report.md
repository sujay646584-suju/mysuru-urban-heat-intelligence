# PHASE 7 — MASTER IMPLEMENTATION & SCIENTIFIC VALIDATION REPORT (AUDITED & CORRECTED)

**Academic Project Title:**  
*Machine Learning-Based Urban Heat Hotspot Detection Using LST, NDVI and NDBI from Landsat Imagery*

**Application Name:**  
*Mysuru Urban Heat Intelligence and Climate Action Platform*

**Repository:** `C:\Users\sujay\MajorProject\Major_Project`  
**Git Branch:** `sujay/mysuru-area-analysis`  
**Study Period:** 2024-09-01 through 2026-09-30 (25 calendar months)  
**Primary Geography:** Mysuru City Corporation (MCC) — 65 Validated Administrative Wards (86.32 km²)  
**Secondary Geography:** Regional Research AOI (554.5 km²)

---

## 1. Executive Summary & Project Identity

Phase 7 of the Mysuru Urban Heat Intelligence and Climate Action Platform has been fully executed, scientifically audited, and mathematically verified.

Key verified milestones:
1. **Historical Spatial & Thermal Dynamics:** Analyzed 25 representative monthly Landsat-8/9 Tier-1 scenes across 2024–2026. Exactly 23 dates yielded valid cloud-free observations over Mysuru, demonstrating strong physical consistency ($r_{\text{LST, NDVI}} = -0.584$, $r_{\text{LST, NDBI}} = +0.726$).
2. **Thermal Hotspot Identification & Persistence:** Extracted single-date 80th-percentile hotspots on the valid built-up mask ($150,598\text{ pixels}$ / $135.54\text{ km}^2$), continuous frequency grids, categorical persistence classifications ($11.35\text{ km}^2$ persistent hotspots across the AOI; $2.488\text{ km}^2$ within MCC), and localized Getis-Ord $G_i^*$ spatial clusters.
3. **Random Forest Temporal Transferability Validation:** Evaluated the locked 2023 Random Forest model across **2,649,186 valid test pixel-observations** without retraining or weight modifications. Model integrity was verified before and after execution:
   - **SHA-256 Checksum:** `4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280` (**100% UNTOUCHED MATCH**).
   - **Overall Historical Accuracy:** **71.72%**
   - **Overall Precision:** **37.54%** | **Overall Recall:** **62.36%** | **F1-Score:** **0.4687**
   - **ROC-AUC:** **0.7424** | **PR-AUC:** **0.4336** | **Brier Score:** **0.2141**
   - **Scientific Assessment:** Re-evaluated as **moderate, exploratory temporal transferability** with seasonal concept drift and false positives, evaluated against single-date LST proxy labels.
4. **Exploratory Land-Cover & Lake Dynamics:** Investigated inter-annual spectral index shifts and tracked Mysuru water bodies. **Kukkarahalli Lake** yielded clean satellite classification (18.90 ha wet / 17.91 ha dry), showing radiometric surface temperature contrast of $2.5^\circ\text{C}$ to $5.7^\circ\text{C}$ lower than adjacent built-up areas.
5. **Intermediate Ward Summary (Phase 8 Bridge):** Computed intermediate spatial metrics across all 65 MCC administrative wards (86.32 km² total area, 2,758 persistent hotspot pixels / 2.488 km², $G_i^*$ 99% cluster density, and distance to IMD reference station) without starting Phase 8.

---

## 2. Pre-Flight Scene Reconciliation

- **Discovered Catalog:** 184 total scenes across Path 144 (92 in Row 51 covering the Mysuru AOI; 92 in Row 52 south of the AOI).
- **Representative Monthly Scenes Selected:** Exactly 25 scenes (one Tier-1 scene per calendar month from 2024-09 to 2026-09).
- **Date Audit (2025-05-16 vs. 2025-05-08):** Scene `LC08_L2SP_144051_20250516_02_T1` had 29.99% cloud cover and was rejected in Phase 5 in favor of `LC09_L2SP_144051_20250508_02_T1` (5.73% cloud). All Phase 7 spatial analyses strictly utilize `2025-05-08`.
- **Valid Observation Dates:** Exactly 23 out of 25 monthly dates contained cloud-free pixels over Mysuru. Two heavy monsoon dates (`2025-08-04` and `2026-08-23`) had 100% cloud obstruction and were correctly recorded as zero-valid scenes.

---

## 3. Historical Spatial Statistics & Physical Correlations

### 3.1 Spatial Correlation Analysis
- **LST vs. NDVI:** Average Pearson $r = -0.5836$ (negative correlation; vegetative cooling).
- **LST vs. NDBI:** Average Pearson $r = +0.7256$ (positive correlation; impervious surface heating).
- **NDVI vs. NDBI:** Average Pearson $r = -0.8354$ (strong inverse spectral relationship).
- **Methodology:** Unweighted mean of per-date Pearson correlations across 23 dates, evaluated on 10,000 sampled valid pixels per date. Spatial autocorrelation is present. Correlation does not establish causation.

### 3.2 Urban vs. Peri-Urban Seasonal Thermal Dynamics
- **Pre-Monsoon Dry Season (Summer):** MCC urban surface temperature is **$0.81^\circ\text{C}$ lower** than surrounding peri-urban lands on average. In peak dry months, peri-urban un-irrigated dry fallow fields heat up significantly more than urban tree-shaded residential canopies.
- **Post-Monsoon Wet Season (Autumn):** MCC urban surface temperature is **$0.94^\circ\text{C}$ higher** than surrounding peri-urban lands on average (up to $+2.42^\circ\text{C}$ in October) as rural croplands remain green and evaporatively cooled.

---

## 4. Hotspot Identification, Persistence & Spatial Clustering

### 4.1 Single-Date Hotspots
- Defined as pixels exceeding the 80th percentile of LST within the valid built-up mask ($150,598\text{ pixels}$).
- Binary hotspot masks generated for all 23 valid dates in `data/processed/landsat/hotspots/hotspot_YYYY-MM-DD.tif`.

### 4.2 Hotspot Persistence (Historical Frequency)
Hotspot persistence was quantified pixel-by-pixel as:
$$\text{Persistence (\%)} = \frac{N_{\text{hotspot}}}{N_{\text{valid}}} \times 100$$

**Audited Categorical Breakdown:**
| Category Code | Category | Range | Pixel Count | Area (km²) | Built Area % |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **0** | **None** | $0\%$ | 66,391 | 59.75 | 44.08% |
| **1** | **Transient** | $1\% - 39\%$ | 51,542 | 46.39 | 34.22% |
| **2** | **Moderate** | $40\% - 69\%$ | 20,057 | 18.05 | 13.32% |
| **3** | **Persistent** | $\ge 70\%$ | 12,608 | 11.35 | 8.37% |
| **-9999** | **Insufficient Support** | $<5\text{ obs}$ | 561 | 0.50 | — |
| **Total** | **All Built Domain** | — | **150,598** | **135.54** | **100.00%** |

### 4.3 Getis-Ord $G_i^*$ Spatial Clustering
- Computed using a $5\times5$ window (`pad_w=2`) on multi-temporal mean LST for pixels with $\ge 5$ observations ($550,769\text{ pixels}$ / $481.68\text{ km}^2$).
- Generated raster: `data/processed/landsat/clusters/historical_gi_star_clusters_30m.tif`.
- Asymptotic significance thresholds ($Z \ge +2.58$, nominal $p < 0.01$) are exploratory indicators of spatial clustering without multiple-testing / FDR adjustment.
- **Unclassified / NoData Cells (82,157 cells / 71.88 km², 12.98% of raster):** Excluded because they had $<5$ valid satellite observations across the 25 monthly dates (mean observations = $0.01$). Specifically, 47,612 cells lie in the southern rows and western columns outside the descending orbital swath boundary of Landsat Path 144 / Row 51, and 34,545 cells represent deep water bodies or cloud/shadow masks.

| Cluster Category | Code | Pixel Count | Exact Area (km²) | % of Valid $G_i^*$ Domain (550,769 px) | % of Full Raster Grid (632,926 px) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Hotspot 99% ($p < 0.01$)** | +3 | 176,053 | **153.97** | **31.97%** | **27.81%** |
| **Hotspot 95% ($p < 0.05$)** | +2 | 30,037 | **26.27** | **5.45%** | **4.75%** |
| **Hotspot 90% ($p < 0.10$)** | +1 | 15,328 | **13.41** | **2.78%** | **2.42%** |
| **Not Significant** | 0 | 150,472 | **131.60** | **27.32%** | **23.77%** |
| **Coldspot 90% ($p < 0.10$)** | -1 | 11,398 | **9.97** | **2.07%** | **1.80%** |
| **Coldspot 95% ($p < 0.05$)** | -2 | 21,062 | **18.42** | **3.82%** | **3.33%** |
| **Coldspot 99% ($p < 0.01$)** | -3 | 146,419 | **128.04** | **26.58%** | **23.13%** |
| **Subtotal (Valid Gi* Domain)** | — | **550,769** | **481.68** | **100.00%** | **87.02%** |
| **Unclassified ($<5$ obs)** | -9999 | **82,157** | **71.88** | *(Excluded)* | **12.98%** |
| **Total Full Canonical Grid** | — | **632,926** | **553.56** | — | **100.00%** |

---

## 5. Locked Random Forest Temporal Transferability Validation

- Model Path: `models/random_forest_final_step10_8.joblib`
- SHA256: `4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280` (**UNTOUCHED**)
- Evaluated on **2,649,186 pixel-observations** across 23 dates.
- Accuracy: **71.72%** | Precision: **37.54%** | Recall: **62.36%** | F1: **0.4687** | ROC-AUC: **0.7424** | PR-AUC: **0.4336** | Brier Score: **0.2141**
- **Scientific Re-Assessment:** Re-classified as **moderate, exploratory temporal transferability**. Precision of 37.54% indicates that ~62% of predicted hotspots are false alarms relative to the P80 proxy label. Seasonal vegetation changes induce noticeable concept drift.

---

## 6. Urban Water Bodies & Thermal Buffers

- **Kukkarahalli Lake:** Successfully classified by Landsat optical-thermal bands:
  - Post-monsoon wet area: **18.90 ha** (210 pixels), mean LST $29.24^\circ\text{C}$
  - Pre-monsoon dry area: **17.91 ha** (199 pixels), mean LST $31.04^\circ\text{C}$
  - Seasonal retention ratio: 0.95
- **Other Lakes (Karanji, Lingambudhi, Dalvoy, Hebbal):** Delineation restricted by dense macrophyte / water hyacinth weed cover and coordinate windowing, preventing automated open-water classification by simple spectral index thresholds.
- Observed thermal contrasts reflect radiometric surface temperature differences, not proven atmospheric air cooling.

---

## 7. Intermediate Ward-Level Summary (Phase 8 Bridge)

- **Total Municipal Area:** **86.32 km² (86.3191 km²)** across all 65 MCC administrative wards.
- **Persistent Hotspot Area within MCC:** **2.488 km² (2,758 pixels)**.
- **Top MCC Wards by Persistent Hotspot Area:**
  1. Ward 62 (Vishweshwaranagara): $0.286\text{ km}^2$ ($7.91\%$ of ward)
  2. Ward 17 (Bannimantapa): $0.248\text{ km}^2$ ($15.08\%$ of ward)
  3. Ward 8 (Bannimantapa Hudco Badavane): $0.216\text{ km}^2$ ($11.08\%$ of ward)
  4. Ward 18 (Yadavagiri): $0.164\text{ km}^2$ ($6.82\%$ of ward)
  5. Ward 33 (Ajizsait Nagara): $0.159\text{ km}^2$ ($76.62\%$ of ward)
  6. Ward 32 (Gousianagara Ablock, Usmaniya Block): $0.154\text{ km}^2$ ($43.18\%$ of ward)
- Wards 1, 5, 23 exhibit minimal persistent hotspots ($0.00$ to $0.03\text{ km}^2$).
- Verified in `manifests/historical_ward_intermediate_summary.csv`.

---

## 8. Test Verification & Code Integrity

- **Backend Pytest:** 49 / 49 tests passed (100% pass rate).
- **TypeScript:** `npx tsc --noEmit` exited with code 0 (zero errors).
- **Frontend Build:** `npm run build` completed cleanly (dist/ built, code 0).
- **Locked Checksums:**
  - Model `models/random_forest_final_step10_8.joblib`: `4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280` (VERIFIED)
  - Wards `data/boundaries/mcc_wards_65.geojson`: `03caa3e1b6dbe1ef626c1f064c13d586776439655fc017acb90540063562e855` (VERIFIED)
  - Dissolved `data/boundaries/mcc_boundary_dissolved.geojson`: `837764f79532edceb3b125d0ca6d964038de55528d617371463057957991db79` (VERIFIED)

---

## 9. Boundary Statement

Phase 7 is audited, corrected, and verified.
- **Phase 8 is NOT started.**
- No Phase 8 ward dashboards, municipal intervention priority scores, or unsupported recommendations have been introduced.
