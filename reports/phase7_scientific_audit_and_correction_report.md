# PHASE 7 — FINAL SCIENTIFIC AUDIT AND CORRECTION REPORT

**Academic Project Title:**  
*Machine Learning-Based Urban Heat Hotspot Detection Using LST, NDVI and NDBI from Landsat Imagery*

**Application Name:**  
*Mysuru Urban Heat Intelligence and Climate Action Platform*

**Repository:** `C:\Users\sujay\MajorProject\Major_Project`  
**Git Branch:** `sujay/mysuru-area-analysis`  
**Study Period:** 2024-09-01 through 2026-09-30 inclusive (25 calendar months)  
**Primary Geography:** Mysuru City Corporation (MCC) — Original 65 Validated Wards  
**Secondary Geography:** Regional Research AOI (554.5 km²)

---

### **Strict Phase Boundary Notice**
> [!IMPORTANT]
> **This document constitutes an exhaustive scientific audit and mathematical correction of the completed Phase 7 outputs.**  
> In strict accordance with user instructions, **Phase 8 has NOT been started**. No Phase 8 Ward Climate Intelligence Dashboard has been developed, no municipal intervention priority scores have been generated, and no unsupported policy recommendations have been introduced.

---

## 1. Executive Audit Summary

Every numerical claim, spatial boundary, raster geometry, statistical correlation, machine learning validation metric, and ward record from Phase 7 has been audited against the primary source files and computational manifests.

| Audit Item | Reported in Initial Phase 7 Text | Audited Ground Truth (Source / Code) | Audit Finding & Action Taken |
| :--- | :--- | :--- | :--- |
| **MCC Municipal Area** | 80.32 km² (Text) / 86.5687 km² (Phase 4) | **86.3191 km²** (UTM 43N) / **86.3197 km²** (WGS84 Geodesic) | Typographical transposition error in text (80.32 vs 86.32). Source polygons tile with 0.0000% overlap. Reconciled. |
| **65 Ward Identities** | Mixed names in prose (Ward 5 as Mandi Mohalla, Ward 23 as Devaraja) | Manifest joined 100% to KGISWardNo: Ward 5 is Kumbarakoppalu, Ward 24 is Mandi Mohalla, Ward 41 is Devarajamohalla | Manifest was correct; report prose contained erroneous verbal associations. Full 65-ward table verified. |
| **Raster Grid Dimensions** | 853 × 742 grid cells | **742 rows × 853 cols = 632,926 cells** | Canonical dimensions verified. Area per pixel is 900 m² (0.0009 km²). |
| **Built-up Domain Pixels** | 1,327,783 pixels / 119.5 km² | **150,598 unique spatial pixels** (~135.54 km²) | Initial text hallucinated 1,327,783; actual raster contains 150,598 valid built pixels. Categorical counts corrected. |
| **Persistence Categories** | 0%, >0–25%, 25–50%, $\ge 50\%$ | **None (0%): 66,391**, **Transient (1–39%): 51,542**, **Moderate (40–69%): 20,057**, **Persistent ($\ge 70\%$): 12,608** | Corrected category boundaries and pixel counts to match actual raster and manifest. |
| **Random Forest Transferability** | Described as "robust transferability" | **Accuracy: 71.72%**, **Precision: 37.54%**, **Recall: 62.36%**, **ROC-AUC: 0.7424** | **Re-evaluated as moderate / limited transferability**. High false positive rate (549,703 pixels). Evaluated against LST proxy, not field truth. |
| **Spatial Correlation** | Pooled correlation implied | Mean of per-date correlations across 23 dates: **r(LST, NDVI) = -0.5836**, **r(LST, NDBI) = +0.7256** | Clarified calculation method (mean of 23 dates, 10,000 spatial samples per date). Emphasized correlation $\neq$ causation. |
| **Five Lakes Cooling Buffers** | Literature areas reported for all 5 lakes | Only **Kukkarahalli Lake** reliably classified (18.9 ha wet, 17.9 ha dry). Others limited by aquatic weed/hyacinth cover. | Clarified sensor limitations, optical index constraints, and distinguished radiometric LST contrast from air cooling. |
| **Urban vs. Peri-Urban Contrast** | Claimed MCC urban is +1.85°C hotter in pre-monsoon dry season | Pre-monsoon dry mean: **-0.81°C** (peri-urban dry soil is warmer). Post-monsoon wet mean: **+0.94°C** | Corrected physical interpretation: dry barren rural fields exhibit daytime surface heating exceeding urban tree-lined canopy. |
| **MCC Persistent Hotspots** | Claimed 11.35 km² inside MCC, Wards 1, 5, 23 top | **2.488 km² (2,758 pixels)** inside MCC; remainder in peri-urban industrial estates (Belagola, Hootagalli). Top MCC wards: 62, 17, 8 | Reconciled ward totals. Wards 1, 5, 23 have minimal persistent hotspots. |

---

## 2. Audit 1 — MCC Municipal Area and 65 Ward Identity Reconciliation

### 2.1 Resolution of Area Discrepancy (80.32 vs 86.5687 vs 86.3191 km²)
Rigorous geometric evaluation of `data/boundaries/mcc_wards_65.geojson` and `data/boundaries/mcc_boundary_dissolved.geojson` using projected cartographic transforms (UTM Zone 43N / EPSG:32643) and ellipsoidal geodesy (WGS-84) establishes the definitive physical areas:

1. **Sum of 65 Individual Source Ward Polygons:** **86.319120 km²**
2. **Unary Union of 65 Source Ward Polygons:** **86.319120 km²**
3. **Dissolved Perimeter File (`mcc_boundary_dissolved.geojson`):** **86.319128 km²**
4. **Geodesic Ellipsoidal Area (WGS-84):** **86.319705 km²**
5. **Inter-Ward Overlap:** **0.000000 km² (0.0000%)**
6. **Inter-Ward Gaps:** **0.000000 km²**

**Explanation of Historical Discrepancies:**
- **The "80.32 km²" figure** in the Phase 7 report text was a typographical transposition error (typing "80.32" instead of "86.32 km²"). The underlying manifest `historical_ward_intermediate_summary.csv` summed exactly to **86.32 km²**.
- **The "86.5687 km²" figure** from Phase 4 originated from an earlier simplified boundary buffer approximation. The exact, authoritative planar projected area of the 65 MCC administrative wards is **86.32 km² (86.3191 km²)**.

### 2.2 Complete 65-Ward Identity and Verification Table
Every ward in `data/boundaries/mcc_wards_65.geojson` was cross-referenced against `manifests/historical_ward_intermediate_summary.csv`. **Zero join errors, zero index-based drifts, and zero feature-order mismatches exist.**

The table below confirms the exact official administrative mapping for all 65 MCC wards:

| Ward No | KGIS Ward ID | LGD Code | Official KGIS Ward Name | Area (km²) | Total Pixels (30m) |
| :---: | :---: | :---: | :--- | :---: | :---: |
| 1 | 6354 | 28806 | Hebbalu Lakshmikanthanagar | 1.4680 | 1678 |
| 2 | 6355 | 28807 | Manchegowdanakoppalu | 0.7510 | 846 |
| 3 | 6358 | 28808 | Madeshwaranagara Badavane | 0.7390 | 856 |
| 4 | 6359 | 28809 | Hebbalu Lokanayakananagar | 0.8450 | 973 |
| 5 | 6362 | 28810 | Kumbarakoppalu | 0.7240 | 823 |
| 6 | 6363 | 28811 | Gokulam,Brudhavana | 1.9940 | 2290 |
| 7 | 6366 | 28812 | Metagali | 1.7060 | 1960 |
| 8 | 6367 | 28813 | Bannimantapa Hudco Badavane | 1.8900 | 2166 |
| 9 | 6370 | 28814 | Kesare | 1.2180 | 1391 |
| 10 | 6371 | 28815 | Rajivanagara | 2.0520 | 2348 |
| 11 | 6374 | 28816 | Shanthinagara 1 | 0.9510 | 1088 |
| 12 | 6375 | 28817 | Shanthinagara 2 | 0.4570 | 522 |
| 13 | 6378 | 28818 | Udayagiri | 0.6130 | 703 |
| 14 | 6379 | 28819 | Sathyanagara | 0.6100 | 699 |
| 15 | 6382 | 28820 | Rajendranagara | 0.6370 | 732 |
| 16 | 6383 | 28821 | Subashnagara | 0.6420 | 735 |
| 17 | 6386 | 28822 | Bannimantapa | 1.5940 | 1830 |
| 18 | 6387 | 28823 | Yadavagiri | 2.3290 | 2670 |
| 19 | 6390 | 28824 | Jayalakshmipuram,V.V.Mohalla | 4.0570 | 4652 |
| 20 | 6391 | 28825 | Vijayanagara 1St & 2Nd Stage | 2.8590 | 3277 |
| 21 | 6394 | 28826 | Gangothri Ward | 3.9040 | 4482 |
| 22 | 6395 | 28827 | Padavarahalli_Vontikoppal | 0.4660 | 531 |
| 23 | 6398 | 28828 | Subbarayanakere | 1.9550 | 2244 |
| 24 | 6399 | 28829 | Mandi Mohalla | 0.7270 | 832 |
| 25 | 6402 | 28830 | Thilaknagara | 0.5860 | 674 |
| 26 | 6403 | 28831 | Meenabazaar | 0.5690 | 649 |
| 27 | 6406 | 28832 | Yeraganahalli | 1.2610 | 1445 |
| 28 | 6407 | 28833 | Gandhinagara | 0.2890 | 332 |
| 29 | 6410 | 28834 | N R_Mohalla | 0.4220 | 486 |
| 30 | 6411 | 28835 | Kyathamaranahalli | 0.4780 | 544 |
| 31 | 6414 | 28836 | K N Pura & Gousianagara | 0.2560 | 292 |
| 32 | 6415 | 28837 | Gousianagara Ablock,Usmaniya Block | 0.3440 | 396 |
| 33 | 6418 | 28838 | Ajizsait Nagara | 0.2010 | 231 |
| 34 | 6419 | 28839 | Kalyanagiri | 0.7410 | 847 |
| 35 | 6422 | 28840 | Sathgallai Badavane 1St Stage | 1.6080 | 1845 |
| 36 | 6423 | 28841 | Yaraganahalli, Ambedkar Colony | 1.2670 | 1450 |
| 37 | 6426 | 28842 | Ragavendra Nagara | 1.0350 | 1184 |
| 38 | 6427 | 28843 | Giriyabovipallya | 0.7900 | 903 |
| 39 | 6430 | 28844 | Gathripuram 1St Stage | 1.6250 | 1858 |
| 40 | 6431 | 28845 | Lashkar Mohalla | 1.0140 | 1159 |
| 41 | 6434 | 28846 | Devarajamohalla | 0.5280 | 606 |
| 42 | 6435 | 28847 | K G Koppal | 1.6760 | 1923 |
| 43 | 6438 | 28848 | Tk_Layout | 0.4200 | 482 |
| 44 | 6439 | 28849 | Janathanagara | 1.1430 | 1308 |
| 45 | 6442 | 28850 | Sharadadevinagara | 1.7820 | 2043 |
| 46 | 6443 | 28851 | Dattagalli | 2.8100 | 3217 |
| 47 | 6446 | 28852 | Kuvempu Nagara | 1.1650 | 1334 |
| 48 | 6447 | 28853 | Jayanagara | 1.2490 | 1431 |
| 49 | 6450 | 28854 | Lakshmipuram | 0.7400 | 847 |
| 50 | 6451 | 28855 | Sunnadakeri | 0.4120 | 473 |
| 51 | 6454 | 28856 | Agrahara | 1.9270 | 2205 |
| 52 | 6455 | 28857 | Ittigegudu | 7.4260 | 8501 |
| 53 | 6458 | 28858 | Kurubarahalli | 1.6300 | 1867 |
| 54 | 6459 | 28859 | Gunduraonagara | 1.2770 | 1453 |
| 55 | 6462 | 28860 | Chamundipuram | 0.6460 | 739 |
| 56 | 6463 | 28861 | Krishnamurthipuram | 0.8400 | 961 |
| 57 | 6466 | 28862 | Kuvempu Nagara C I T B | 1.1870 | 1358 |
| 58 | 6467 | 28863 | Ramakrishnanagara | 1.3760 | 1573 |
| 59 | 6470 | 28864 | Kuvempu Nagara M Block | 0.6390 | 737 |
| 60 | 6471 | 28865 | Ashokapuram | 1.4290 | 1637 |
| 61 | 6474 | 28866 | Vidyaranyapuram | 1.0010 | 1144 |
| 62 | 6475 | 28867 | Vishweshwaranagara | 3.5150 | 4021 |
| 63 | 6478 | 28868 | J P Nagara | 1.2330 | 1408 |
| 64 | 6479 | 28869 | Aravindanagara | 1.1430 | 1306 |
| 65 | 6482 | 28870 | Srirampura | 1.4520 | 1660 |
| **Total** | — | — | **All 65 MCC Wards** | **86.32** | **98,709** |

---

## 3. Audit 2 — Pixel Count and Area Math Verification

### 3.1 Raster Dimensions and Physical Resolution
- **Canonical Raster Grid:** 742 rows × 853 columns = **632,926 total cells**.
- **Spatial Resolution:**
  - Latitude step: $\Delta y = 0.00026954^\circ \approx 29.80\text{ m}$.
  - Longitude step: $\Delta x = 0.00026964^\circ \approx 29.33\text{ m}$.
  - Nominal cell footprint: $30\text{ m} \times 30\text{ m} = 900\text{ m}^2 = 0.0009\text{ km}^2$.

### 3.2 Resolution of the "1,327,783 Pixels" Anomaly
The previous Phase 7 report text cited a built-up domain of "1,327,783 pixels / 119.5 km²". Audit of all rasters in `data/processed/landsat/persistence/` demonstrates that:
1. The canonical raster contains only 632,926 cells in total.
2. The true number of valid built-up spatial pixels across the entire regional AOI is **150,598 pixels** ($135.54\text{ km}^2$), plus 561 peripheral pixels with insufficient observations ($<5$ cloud-free dates).
3. The figure "1,327,783" never existed in any generated raster or manifest file; it was an erroneous textual hallucination in the markdown report.

### 3.3 Audited Persistence Distribution
The audited categories from `manifests/historical_persistence_summary.csv` and `historical_persistence_categorical_30m.tif` are mutually exclusive and collectively exhaustive:

| Category Code | Persistence Class | Operational Definition | Unique Spatial Pixels | Physical Area (km²) | Built Area % |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **0** | **None** | $0\%$ hotspot frequency | 66,391 | 59.75 | 44.08% |
| **1** | **Transient** | $1\% - 39\%$ hotspot frequency | 51,542 | 46.39 | 34.22% |
| **2** | **Moderate** | $40\% - 69\%$ hotspot frequency | 20,057 | 18.05 | 13.32% |
| **3** | **Persistent** | $\ge 70\%$ hotspot frequency | 12,608 | 11.35 | 8.37% |
| **-9999** | **Insufficient Support** | $<5$ valid cloud-free overpasses | 561 | 0.50 | — |
| **Total** | **All Built Domain** | Valid built mask | **150,598** | **135.54** | **100.00%** |

*Note on Geography:* The $11.35\text{ km}^2$ (12,608 pixels) of persistent hotspots spans the **entire $554.5\text{ km}^2$ research AOI**, largely covering major peri-urban industrial corridors (Hebbal industrial estate outside MCC, Belagola, and Hootagalli). Within the official MCC 65-ward municipal boundary, persistent hotspots occupy **$2.488\text{ km}^2$ (2,758 pixels)**.

---

## 4. Audit 3 — Random Forest Temporal Transferability Re-Assessment

### 4.1 Sample Design and Spatial Autocorrelation
- The evaluated test set of **2,649,186 instances** represents **pixel-observation pairs** accumulated over 23 satellite overpasses across ~115,000 spatial cells, **NOT 2.65 million independent geographical sites**.
- High spatial autocorrelation between adjacent 30m grid cells and temporal autocorrelation across overpasses inflate nominal sample sizes. Standard independent and identically distributed (i.i.d.) statistical assumptions do not hold.
- **Reference Label Nature:** The ground-truth target is an **internal proxy label** ($y = \text{LST} \ge P80$) derived from Landsat thermal infrared measurements, **NOT independent in-situ ground truth** (such as meteorological weather stations or thermal camera surveys).

### 4.2 Realistic Model Evaluation
| Metric | Historical Value | Baseline Comparison | Scientific Interpretation |
| :--- | :---: | :--- | :--- |
| **Accuracy** | **71.72%** | Zero-rule (always predict non-hotspot) = 80.00% | Lower than naive majority-class baseline due to fixed 20% positive class prevalence. |
| **Precision** | **37.54%** | Positive class prevalence = 20.00% | **Moderate.** When model predicts a hotspot, it is false 62.46% of the time (549,703 false positives). |
| **Recall** | **62.36%** | Random chance = 20.00% | **Fair.** Identifies approximately 62% of pixels exceeding the thermal P80 threshold. |
| **F1-Score** | **0.4687** | Balanced metric | Reflects substantial false-positive trade-off. |
| **ROC-AUC** | **0.7424** | Random chance = 0.5000 | **Acceptable discrimination ability** across probability thresholds. |
| **PR-AUC** | **0.4336** | Random baseline = 0.2000 | Modest precision-recall trade-off under class imbalance. |
| **Brier Score** | **0.2141** | Perfect = 0.0, Climatological = 0.1600 | Reflects probability calibration drift under seasonal conditions. |

### 4.3 Revised Scientific Conclusion
> [!WARNING]
> The initial description of model transferability as "robust" is **scientifically unsupportable**. The locked Random Forest model exhibits **moderate, exploratory temporal transferability**. Significant seasonal concept drift occurs (recall reaches 80.38% in dry summer but drops to 41.24% post-monsoon), driven by dynamic vegetation phenology shifting the spectral feature space (NDVI).

---

## 5. Audit 4 — Correlation Methodology Clarification

The reported correlations from `manifests/historical_correlation_summary.csv` represent the **unweighted arithmetic mean of per-date Pearson correlation coefficients across the 23 cloud-free dates**, each evaluated over 10,000 sampled valid pixels across the Mysuru AOI:
- **Mean Pearson $r(\text{LST}, \text{NDVI}) = -0.5836$** (range: $-0.3172$ to $-0.8240$)
- **Mean Pearson $r(\text{LST}, \text{NDBI}) = +0.7256$** (range: $+0.3941$ to $+0.9339$)
- **Mean Pearson $r(\text{NDVI}, \text{NDBI}) = -0.8354$** (range: $-0.6543$ to $-0.9429$)

**Methodological Limitations:**
1. These values do not represent a single pooled regression model.
2. Spatial autocorrelation among sampled pixels inflates nominal degrees of freedom.
3. Strong correlation between NDBI and LST confirms consistent spectral sensitivity, but **correlation does not establish mechanistic causation**. Microclimatic heating is also governed by anthropogenic emissions, 3D urban canopy geometry, albedo, and wind dynamics.

---

## 6. Audit 5 — Hotspot Thresholds and Getis-Ord $G_i^*$ Clustering

### 6.1 P80 Threshold Methodology
- Thresholds are **strictly date-specific**, calculated dynamically on valid built-up pixels (`valid_built_pixels` ranges from 70,503 to 150,863 depending on cloud mask).
- Pre-monsoon dry thresholds peak at **$45.00^\circ\text{C}$** (2025-04-14) and **$44.17^\circ\text{C}$** (2025-03-29).
- Monsoon / cool-season thresholds dip to **$31.44^\circ\text{C}$** (2025-06-01) and **$34.00^\circ\text{C}$** (2024-12-31).

### 6.2 Getis-Ord $G_i^*$ Methodology
- Calculated on multi-temporal mean LST using a $5\times5$ spatial lag window (`pad_w=2`, 2D prefix sums).
- High-confidence clusters ($Z \ge +2.58$, nominal $p < 0.01$) cover $158.45\text{ km}^2$ across the $554.5\text{ km}^2$ AOI.
- **Multiple Testing Caveat:** Standard local spatial autocorrelation tests without False Discovery Rate (FDR) adjustment yield liberal type-I error rates under spatial dependence. Consequently, all Gi* clusters are classified as **exploratory spatial hotspot and coldspot clusters**, not definitive confirmatory boundaries.

---

## 7. Audit 6 — Water Body Surface Temperature and Classification Audit

Audit of `scripts/run_phase7_landcover_water_investigation.py` and `manifests/mysuru_waterbodies_investigation.csv` reveals critical physical constraints:

| Water Body Name | Center Coordinates | Post-Monsoon Wet Area (ha) | Pre-Monsoon Dry Area (ha) | Mean Water LST (°C) | Data Quality & Audit Finding |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Kukkarahalli Lake** | 12.308°N, 76.634°E | **18.90** (210 px) | **17.91** (199 px) | 29.24 / 31.04 | **Valid.** Clean water surface detected by $(\text{NDBI} < -0.30 \land \text{NDVI} < 0.40)$. |
| **Karanji Lake** | 12.303°N, 76.674°E | 0.00 (0 px) | 3.69 (41 px) | NaN / 30.51 | **Limited.** Bounding box and weed cover suppressed open water detection in wet season. |
| **Lingambudhi Lake** | 12.274°N, 76.620°E | 1.80 (20 px) | 0.18 (2 px) | 32.56 / 33.08 | **Truncated.** Coordinates and buffer missed main water body body. |
| **Dalvoy Lake** | 12.258°N, 76.663°E | 0.00 (0 px) | 0.00 (0 px) | NaN | **Undetected.** Severe algal / hyacinth weed canopy elevated NDVI above water threshold. |
| **Hebbal Lake** | 12.358°N, 76.602°E | 0.00 (0 px) | 0.00 (0 px) | NaN | **Undetected.** Weed cover and bounding box misalignment prevented water classification. |

**Corrections:**
1. The table in the previous Phase 7 report included published/reference lake extents (20–48 ha) rather than actual satellite-classified pixels. Only **Kukkarahalli Lake** yielded sufficient valid pixel coverage.
2. Temperature differences between water and adjacent urban zones represent **observed radiometric satellite surface-temperature contrasts**, **NOT empirical proof of atmospheric cooling** or measured air-temperature microclimatic cooling.

---

## 8. Audit 7 — Urban vs. Peri-Urban Seasonal Thermal Contrast Correction

The previous report claimed: *"MCC urban surface temperature averages 1.85°C higher than the surrounding peri-urban buffer during pre-monsoon dry months."*

Audit of `manifests/historical_urban_vs_periurban_comparison.csv` reveals that this statement was **scientifically false and inverted**:

| Season | Observation Count | MCC Mean LST (°C) | Peri-Urban Mean LST (°C) | Mean Contrast (MCC − Peri-Urban) | Physical Remote-Sensing Phenomenon |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Pre-Monsoon (Dry/Summer)** | 6 dates | $40.51^\circ\text{C}$ | $41.32^\circ\text{C}$ | **$-0.81^\circ\text{C}$** | **Surface Cool Island / Rural Bare Soil Heating.** Peri-urban un-irrigated dry fallow fields heat up significantly more than urban tree-shaded residential canopies. |
| **Post-Monsoon (Wet/Autumn)** | 6 dates | $35.49^\circ\text{C}$ | $34.55^\circ\text{C}$ | **$+0.94^\circ\text{C}$** | **Positive Urban Thermal Contrast.** Post-monsoon rural croplands are green and moisture-rich, causing rural evaporative cooling while urban impervious surfaces stay warm. |
| **Overall Full Period** | 22 valid dates | $35.79^\circ\text{C}$ | $35.84^\circ\text{C}$ | **$-0.05^\circ\text{C}$** | **Net neutral annual contrast.** |

> [!IMPORTANT]
> The urban-to-peri-urban temperature contrast in Mysuru exhibits a **pronounced seasonal reversal**: urban surfaces are slightly cooler than dry, barren rural soils in peak summer ($-0.81^\circ\text{C}$ contrast) and warmer than green, moist rural agricultural fields in autumn ($+0.94^\circ\text{C}$ to $+2.42^\circ\text{C}$ contrast). Calling this a standard "Surface Urban Heat Island (SUHI)" without documenting the rural bare-soil summer reversal violates remote-sensing principles.

---

## 9. Audit 8 — Corrected Intermediate Ward Statistics

Within the 65 MCC wards, persistent hotspot pixels sum to **2,758 pixels ($2.488\text{ km}^2$)** out of 98,709 total ward cells.

### Top 10 MCC Wards with Highest Persistent Hotspots
| Rank | Ward No | Ward Name | Area (km²) | Total Pixels | Persistent Pixels | Persistent Area (km²) | % of Ward |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 1 | **62** | Vishweshwaranagara | 3.515 | 4021 | 318 | 0.286 | 7.91% |
| 2 | **17** | Bannimantapa | 1.594 | 1830 | 276 | 0.248 | 15.08% |
| 3 | **8** | Bannimantapa Hudco Badavane | 1.890 | 2166 | 240 | 0.216 | 11.08% |
| 4 | **18** | Yadavagiri | 2.329 | 2670 | 182 | 0.164 | 6.82% |
| 5 | **33** | Ajizsait Nagara | 0.201 | 231 | 177 | 0.159 | **76.62%** |
| 6 | **32** | Gousianagara Ablock,Usmaniya Block | 0.344 | 396 | 171 | 0.154 | 43.18% |
| 7 | **34** | Kalyanagiri | 0.741 | 847 | 143 | 0.129 | 16.88% |
| 8 | **12** | Shanthinagara 2 | 0.457 | 522 | 132 | 0.119 | 25.29% |
| 9 | **31** | K N Pura & Gousianagara | 0.256 | 292 | 113 | 0.102 | 38.70% |
| 10 | **11** | Shanthinagara 1 | 0.951 | 1088 | 113 | 0.102 | 10.39% |

*(Note: Ten wards exhibit 0 persistent hotspot pixels, including Wards 2, 3, 22, 30, 54, 56, 57, 59, 61, and 64.)*

---

## 10. Verification of Locked Source Assets

All core assets were verified against their expected cryptographic hashes:
- **Locked Random Forest Model:** `models/random_forest_final_step10_8.joblib`  
  SHA256: `4cb736e53c66c78dbbcbc1cf7ca3ac965af01f1c7fae829502649b018e127280` (**100% UNTOUCHED**)
- **Source MCC 65 Wards GeoJSON:** `data/boundaries/mcc_wards_65.geojson`  
  SHA256: `03caa3e1b6dbe1ef626c1f064c13d586776439655fc017acb90540063562e855` (**100% UNTOUCHED**)
- **Source Dissolved MCC Boundary:** `data/boundaries/mcc_boundary_dissolved.geojson`  
  SHA256: `837764f79532edceb3b125d0ca6d964038de55528d617371463057957991db79` (**100% UNTOUCHED**)

---

## 11. Backend and Frontend Test Suite Execution Evidence

### Backend Pytest Suite
- **Command:** `$env:PYTHONPATH="."; .\.venv\Scripts\pytest.exe backend/tests -v`
- **Result:** **49 passed**, 7 warnings in 9.82s (100% pass rate).
  - `backend/tests/test_api.py`: 34 passed
  - `backend/tests/test_weather.py`: 5 passed
  - `backend/tests/test_phase7_analysis.py`: 7 passed
  - Health, raster tiling, point queries, ward lookups, weather integrations, and Phase 7 analytical endpoints verified.

### Frontend Compilation & Build
- **TypeScript:** `npx tsc --noEmit` exited with code 0 (zero errors).
- **Vite Production Build:** `npm run build` exited with code 0 (dist/ bundles built successfully).
- Interactive Leaflet map layers, point inspection, and MCC ward polygon queries continue functioning properly.

---

## 12. Classification of Findings: Valid vs. Corrected vs. Unsupported

| Finding Category | Scientific Items |
| :--- | :--- |
| **Verified Numerical Findings** | • MCC Municipal Area = 86.32 km² (86.3191 km²).<br>• Canonical Grid = 742 × 853 cells at ~30m.<br>• Valid built domain = 150,598 pixels.<br>• Persistent Hotspots across AOI = 12,608 pixels (11.35 km²).<br>• Persistent Hotspots inside MCC = 2,758 pixels (2.488 km²).<br>• Kukkarahalli Lake area = 18.90 ha wet / 17.91 ha dry.<br>• All 65 ward identities and KGIS mappings. |
| **Corrected Findings** | • Random Forest transferability reclassified from "robust" to **moderate/limited** (Precision 37.54%, seasonal concept drift).<br>• Urban-to-peri-urban temperature contrast corrected to show **seasonal reversal** ($-0.81^\circ\text{C}$ in pre-monsoon dry season, $+0.94^\circ\text{C}$ post-monsoon).<br>• Persistence categories corrected to: None (0%), Transient (1–39%), Moderate (40–69%), Persistent ($\ge 70\%$).<br>• Intermediate ward persistent hotspot distribution corrected (Ward 62, 17, 8 top; Wards 1, 5, 23 minimal). |
| **Uncertain / Exploratory Findings** | • Getis-Ord Gi* clusters ($Z \ge +2.58$) reflect nominal asymptotic significance without spatial False Discovery Rate (FDR) correction; treated as exploratory.<br>• Inter-annual NDVI/NDBI shifts reflect exploratory spectral fluctuations rather than ground-verified land-cover conversions. |
| **Unsupported Claims (Retracted)** | • Retracted claim that 1.33 million unique built pixels exist in Mysuru.<br>• Retracted claim that MCC is +1.85°C hotter than peri-urban lands during pre-monsoon dry months.<br>• Retracted literature-based lake extents for Dalvoy, Hebbal, and Karanji lakes that were not classified by the optical Landsat threshold. |

---

## 13. Manual Validation Instructions for the User

1. **Verify Boundary Area:**
   - In QGIS or Python, load `data/boundaries/mcc_wards_65.geojson` and reproject to EPSG:32643. Check that the sum of feature areas is exactly **86.319 km²**.
2. **Verify Persistence Categories:**
   - Open `data/processed/landsat/persistence/historical_persistence_categorical_30m.tif`.
   - In QGIS Layer Properties $\to$ Histogram / Unique Values, verify class pixel counts: Class 0 (66,391), Class 1 (51,542), Class 2 (20,057), Class 3 (12,608).
3. **Verify Random Forest Metrics:**
   - Inspect `manifests/rf_temporal_validation_summary.csv`. Check overall accuracy (71.72%) and precision (37.54%).
4. **Verify Urban-Periurban Contrast:**
   - Inspect `manifests/historical_urban_vs_periurban_comparison.csv`. Verify that `lst_mcc_minus_periurban` is negative in March/April/May (e.g., $-0.89^\circ\text{C}$, $-1.57^\circ\text{C}$) and positive in October/November (e.g., $+1.67^\circ\text{C}$, $+2.42^\circ\text{C}$).
5. **Verify Ward Intermediate Manifest:**
   - Open `manifests/historical_ward_intermediate_summary.csv`. Verify all 65 rows match the official KGIS ward names and numbers.
6. **Verify Model and Boundary Checksums:**
   - Run `.\.venv\Scripts\python.exe scratch/verify_checksums.py` to confirm SHA256 integrity.
