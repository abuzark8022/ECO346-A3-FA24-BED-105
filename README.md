# ECO346 Assignment 3 — Section B (FA24-BED-105)

**Student:** FA24-BED-105 (d3 = ((105-1) mod 217) + 1 = 105)  
**Focus country (row 105 of `countries.csv`):** St. Kitts and Nevis (KNA, Latin America & Caribbean, HIC)  
**Language:** Python (`code/a3.py`)  
**Data (read directly from course repo):** `geo/world_ne110.gpkg`, `external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv`, `external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv`, `countries.csv` (and `wdi_multi.csv` for bonus context).

## How to run
```bash
pip install pandas geopandas matplotlib pyogrio mapclassify shapely pyproj
python code/a3.py
```
Outputs figures to `figures/` and prints the numbers reported below.

## Q1. From a raw World Bank file to a world map

### Q1.1 Reshape, drop aggregates, join check
- The raw WB CSV has 4 metadata/note lines before the header (skipped by detecting the `Country Name` header row). Reshaped wide (year columns 1960–2025) to long (`country-year`).
- Joined to country metadata on `Country Code`. **Join check:** 14,322 of 17,556 long rows matched a metadata row; 3,234 rows (49 codes, e.g. AFE, AFW, ARB, EAS…) had no metadata row — these are the regional/income aggregates that are absent from the metadata country list. After keeping only rows whose metadata `Region` is non-empty (dropping aggregates), **217 economies remain**.
- **2023:** 217 economy rows; **174 have a value**, 43 are missing.

### Q1.2 Join 2023 values to the world map (177 map units)
| Join key   | Map units matched (of 177) |
|------------|---------------------------:|
| ISO_A3     | 141 |
| ISO_A3_EH  | 143 |
| ADM0_A3    | 142 |

**Best key:** `ISO_A3_EH` (143 matches).

### Q1.3 Anti-joins, recovery, explanation
- **Anti-join 1 (map units with no 2023 value, on ISO_A3_EH):** 34 map units (e.g. Western Sahara, Antarctica, Greenland, Puerto Rico, French Guiana territories listed as countries, Somaliland, Northern Cyprus, Kosovo, several countries with missing 2023 WB values such as Somalia/Cuba/Venezuela/Djibouti/etc., and South Sudan whose WB code is `SSD` but the map’s ADM0_A3 is `SDS` while ISO_A3_EH is `SSD`—see note).
- **Anti-join 2 (2023 data values with no map unit on ISO_A3_EH):** 31 codes — mostly small states/territories not represented as separate polygons in Natural Earth 110m (ABW, AND, ATG, BMU, COM, CPV, CUW, CYM, DMA, FRO, GRD, HKG, KIR, KNA, LCA, MAC, MDV, MHL, MLT, MUS, NRU, PLW, SMR, STP, SXM, SYC, TON, TUV, VCT, WSM) plus **XKX (Kosovo, 17.509%)**.
- **Recovered unit (recoded):** Kosovo. The map has `ISO_A3 = -99`, `ISO_A3_EH = -99`, `ADM0_A3 = KOS`, but the WB uses code `XKX`. Recoding Kosovo’s `ISO_A3_EH` to `XKX` recovers it. **Final map units with a value: 144 / 177.**

**Why ISO_A3 misses two large countries, and why many units still have no value (≤80 words):**  
`ISO_A3` is `-99` for France and Norway in Natural Earth (sovereignty/administrative coding quirk), while `ISO_A3_EH`/`ADM0_A3` hold their real codes (`FRA`, `NOR`), so the ISO_A3 join drops them despite WB data existing. Many units remain unmatched because (i) WB reports no 2023 value for some countries (e.g., Eritrea, Yemen, North Korea) and (ii) numerous map units are territories or microstates either absent from WB country series or not separate NE 110m polygons (e.g., Greenland, Puerto Rico, small island states).

### Q1.4 Focus country (St. Kitts and Nevis, KNA)
- **2023 value:** 3.5231% of GDP (personal remittances received). 
- **Map unit after join:** No. St. Kitts and Nevis is not a separate polygon in the Natural Earth 110m world map (it appears in the anti-join as a valued WB economy with no map unit), so it cannot be shown on this map.

### Q1.5 Map
See `figures/q1_remittances_2023_equal_earth.svg` (Equal Earth, EPSG:8857; Antarctica excluded; sequential YlGnBu palette; no data = gray hatched).

## Q2. Projections change what a map says

### Q2.1 Continent share of total area (excluding Antarctica), % (1 d.p.)
| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) |
|-----------|-------------------------:|------------------------:|
| Africa | 10.2 | 22.2 |
| Asia | 14.4 | 23.1 |
| Europe | 31.1 | 17.1 |
| North America | 34.6 | 18.1 |
| Oceania | 3.3 | 6.3 |
| Seven seas (open ocean) | 0.0 | 0.0 |
| South America | 6.4 | 13.2 |

### Q2.2 Maps
See `figures/q2_projection_comparison.svg` (Equal Earth left, Web Mercator right; same color scale).

### Q2.3 Interpretation (≤100 words)
A choropleth should use an equal-area projection (here Equal Earth). Web Mercator inflates area away from the equator: Europe appears as 31.1% of (non-Antarctica) land area but is only 17.1% on Equal Earth, while Africa shrinks from 22.2% (Equal Earth) to just 10.2% on Mercator. Because a choropleth colors whole polygons, that area distortion makes high-latitude regions look more dominant and tropical regions look smaller than they are, biasing visual judgment of where remittance burdens concentrate. Equal Earth preserves relative areas, so colored regions carry the correct visual weight.

## Q3. Mapping change

### Q3.1 Change in remittances (pp of GDP, 2023 minus 2013)
- Countries with values in both 2013 and 2023 (data): **167**.
- Map units with a change (after Kosovo recode): **141**. Map units showing a fall: **57**.
- **Largest rise:** Nicaragua (NIC), **+16.3389 pp** (2013 = 9.8452, 2023 = 26.1841).
- **Largest fall:** Armenia (ARM), **−13.3152 pp** (2013 = 19.7114, 2023 = 6.3962).
- **Focus country (St. Kitts and Nevis, KNA):** **+1.1743 pp** (2013 = 2.3488, 2023 = 3.5231). (Note: KNA has no NE 110m polygon, so it cannot appear on the map even though its change is computed.)

### Q3.2 Map
See `figures/q3_remittances_change_2013_2023.svg` (diverging RdBu_r, midpoint = 0, symmetric limits ±16.34 pp; Equal Earth EPSG:8857; no data gray).

### Q3.3 Interpretation (≤80 words)
The midpoint must be zero because zero separates increases from decreases; placing it elsewhere would color some declines as increases (or vice versa) and misread direction. If the two sides are not the same length, the same color intensity represents different magnitudes on each side (e.g., a +5 pp rise could look as strong as a −15 pp fall), exaggerating one direction and making the map visually misleading.

## Bonus
Not submitted (bonus optional; core figures/numbers provided). A Dorling cartogram sized by 2023 population would resize small populous/high-remittance countries and shrink large sparsely populated ones, revealing the people-weighted remittance burden that the equal-area choropleth hides (where large low-remittance territories dominate visually).
