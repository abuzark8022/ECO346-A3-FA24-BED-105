# ECO346 Assignment 3 — World Remittances Map (Fall 2026)

| Field | Value |
|---|---|
| **Student** | `FA24-BED-105` (Section B) |
| **Instructor** | Dr. Rafi Amir-ud-Din — ECO346, Data Visualization Techniques for Economists |
| **Focus Country Formula** | `k = ((105 − 1) mod 217) + 1 = 105` |
| **Focus Country** | **St. Kitts and Nevis** (`KNA` — Latin America & Caribbean, HIC) |
| **Language** | Python (`code/a3.py`) |
| **Output Format** | Dark-palette, publication-grade SVG figures in `figures/` |

> **Data Integrity:** All input datasets are read **directly** from `https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/` with no local copies stored in this repository.

## Repository Structure

```text
ECO346-A3-FA24-BED-105/
├── code/
│   ├── a3.py                               # Full analysis & figure-generation script
│   └── a3_numbers.txt                      # Verified summary statistics from latest run
├── figures/
│   ├── q1_remittances_2023_equal_earth.svg # Q1.5 world choropleth (Equal Earth)
│   ├── q2_projection_comparison.svg        # Q2.2 Equal Earth vs. Web Mercator
│   ├── q3_remittances_change_2013_2023.svg # Q3.2 diverging change map (2013–2023)
│   └── bonus_dorling_cartogram.svg         # Bonus population Dorling cartogram
└── README.md
```

## How to Reproduce

```bash
pip install pandas geopandas matplotlib pyogrio mapclassify shapely pyproj
python code/a3.py
```

Datasets fetched at runtime:
- `geo/world_ne110.gpkg` (177 Natural Earth 1:110m map units)
- `external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv`
- `external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv`
- `countries.csv` (217 economies used to determine focus country)
- `wdi_multi.csv` (2023 population for the bonus Dorling cartogram)

---

## Q1. From a Raw World Bank File to a World Map

### Q1.1 Reshape, Metadata Join Check, and Aggregate Removal

- The raw World Bank CSV has **4 metadata/note lines** above the header row (skipped dynamically by locating `"Country Name"`).
- Reshaping year columns **1960–2025 (66 years)** across **266 codes** produces **17,556 country-year rows**.
- **Metadata join check:** Joining the long table to `Metadata_Country_...csv` (**265 codes**) matches **17,490 / 17,556 rows** (`265 × 66`). Only **1 code** (`INX`, 66 rows) is absent from metadata. Inside the metadata table, **48 codes** (e.g., `AFE`, `AFW`, `ARB`, `EAS`, `HIC`, …; **3,168 rows**) have an empty `Region` and are regional/income aggregates.
- Dropping `INX` and the 48 empty-`Region` aggregates (**49 codes / 3,234 rows** total) leaves **217 economies** (**14,322 country-year rows**).
- **2023 coverage:** Of the **217 economies**, **174 have a value** and **43 are missing**.

### Q1.2 Three-Key Join Comparison (177 Map Units)

| Join Key | Map Units Matched (of 177) | Why It Differs |
|---|---:|---|
| `ISO_A3` | **141** | Codes **France** and **Norway** as `-99`, dropping both |
| `ISO_A3_EH` | **143** | **Best key** — restores `FRA`, `NOR`, and matches **Palestine** (`PSE`) |
| `ADM0_A3` | **142** | Restores `FRA`/`NOR` but codes Palestine as `PSX` (misses `PSE`) |

### Q1.3 Anti-Joins, Kosovo Recovery, and Explanation

- **Before recoding (`ISO_A3_EH`):**
  - Anti-join 1 (map units with no 2023 value): **34** map units
  - Anti-join 2 (2023 WB values with no map unit): **31** codes (30 small states/territories + `XKX` Kosovo)
- **Recovered map unit:** **Kosovo** (`ADMIN = "Kosovo"` has `ISO_A3 = -99`, `ISO_A3_EH = -99`, `ADM0_A3 = KOS`), while the World Bank uses `XKX` (**17.5090%** in 2023). Recoding Kosovo's `ISO_A3_EH` from `-99` to `XKX` recovers it.
- **Final map units with a 2023 value:** **144 / 177** (**144 / 176** after excluding Antarctica).
- **After recoding:**
  - Anti-join 1: **33** map units including Antarctica (**32** excluding Antarctica) — e.g., WB missing 2023 values (`SOM`, `ERI`, `YEM`, `PRK`, `CUB`, `SSD`, `AFG`, `IRN`, `SYR`, `TKM`, `LBY`, `VNM`, `MMR`, `NZL`, `ARE`, `BRN`, `GRL`, `PRI`, etc.) and territories absent from WB (`ESH`, `FLK`, `ATF`, `TWN`, `CYN`, `SOL`).
  - Anti-join 2: **30** small economies with WB values that have no polygon at Natural Earth 1:110m scale: `ABW`, `AND`, `ATG`, `BMU`, `COM`, `CPV`, `CUW`, `CYM`, `DMA`, `FRO`, `GRD`, `HKG`, `KIR`, `KNA`, `LCA`, `MAC`, `MDV`, `MHL`, `MLT`, `MUS`, `NRU`, `PLW`, `SMR`, `STP`, `SXM`, `SYC`, `TON`, `TUV`, `VCT`, `WSM`.

**Why `ISO_A3` misses two large countries, and why many map units still have no value (≤80 words):**

In Natural Earth 110m, `ISO_A3` records `-99` for France and Norway because of sovereignty and administrative coding conventions, whereas `ISO_A3_EH` and `ADM0_A3` supply their real codes (`FRA`, `NOR`). Consequently, joining on `ISO_A3` drops both despite valid World Bank values. Many other units remain gray because the World Bank lacks 2023 observations for several countries (e.g., Eritrea, Yemen, North Korea, South Sudan), or because territories and microstates are absent from the World Bank dataset or Natural Earth 110m polygons.

### Q1.4 Focus Country: St. Kitts and Nevis (`KNA`)

- **2023 value:** **3.5231%** of GDP (`3.523087`).
- **Map unit after join:** **No.** St. Kitts and Nevis is too small to appear as a separate polygon in the Natural Earth 1:110m world map, so it falls into the unmatched data anti-join even though it has a valid 2023 World Bank value.

### Q1.5 Equal Earth World Map (2023)

Top 3 **mapped** economies: **Tajikistan** (37.8%), **Nepal** (26.2%), **Nicaragua** (26.2%).  
*(Note: Including unmapped microstates, **Tonga** leads overall at 42.8%.)*

![Personal remittances received (% of GDP), 2023 — Equal Earth](figures/q1_remittances_2023_equal_earth.svg)

---

## Q2. Projections Change What a Map Says

### Q2.1 Continent Share of Total Land Area (Excluding Antarctica)

| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) | Distortion (WM − EE, pp) |
|---|---:|---:|---:|
| Africa | 10.2% | 22.2% | −12.0 pp |
| Asia | 14.4% | 23.1% | −8.7 pp |
| Europe | 31.1% | 17.1% | +14.0 pp |
| North America | 34.6% | 18.1% | +16.5 pp |
| Oceania | 3.3% | 6.3% | −3.0 pp |
| Seven seas (open ocean) | 0.0% | 0.0% | 0.0 pp |
| South America | 6.4% | 13.2% | −6.8 pp |
| **Total** | **100.0%** | **100.0%** | **0.0 pp** |

### Q2.2 Side-by-Side Projection Comparison

![Projection comparison: Equal Earth vs Web Mercator, 2023 remittances](figures/q2_projection_comparison.svg)

### Q2.3 Which Projection Should a Choropleth Use? (≤100 words)

A choropleth map must use an equal-area projection such as Equal Earth (EPSG:8857). Web Mercator severely inflates area toward the poles: Europe swells to **31.1%** of non-Antarctic land area even though its true share is **17.1%**, while Africa shrinks from **22.2%** to just **10.2%**. Because choropleths shade entire polygons, readers naturally read painted area as visual importance. Mercator therefore exaggerates high-latitude regions and understates tropical economies where remittance dependence is actually concentrated. Equal Earth preserves relative areas accurately, ensuring every colored country receives its proper visual weight.

---

## Q3. Mapping Change (2013 to 2023)

### Q3.1 Key Statistics (2023 minus 2013, percentage points of GDP)

| Metric | Value |
|---|---|
| All economies with both 2013 and 2023 values | **167** (72 falls, 95 rises) |
| **Map units with a change** (after Kosovo recode) | **141** (84 rises, **57 falls**) |
| **Largest rise** (overall & on map) | **Nicaragua (`NIC`)**: **+16.3389 pp** (2013: 9.8452% → 2023: 26.1841%) |
| **Largest fall** (overall & on map) | **Armenia (`ARM`)**: **−13.3152 pp** (2013: 19.7114% → 2023: 6.3962%) |
| **Focus country (`KNA`, St. Kitts and Nevis)** | **+1.1743 pp** (2013: 2.3488% → 2023: 3.5231%) *(no NE 110m polygon)* |

### Q3.2 Diverging Change Map (Midpoint = 0, Symmetric Limits ±16.34 pp)

![Change in personal remittances received (pp of GDP), 2013 to 2023](figures/q3_remittances_change_2013_2023.svg)

### Q3.3 Why Zero Must Be the Midpoint and Both Sides Equal (≤80 words)

Zero must be the midpoint because it marks the boundary between increases and decreases; centering anywhere else miscolors some declines as gains (or vice versa), distorting the sign of change. Both halves of the diverging scale must have equal length so equal color intensity represents equal magnitude in either direction. Asymmetric limits make a smaller move on the shorter side appear just as dramatic as a much larger move on the longer side, biasing visual comparisons.

---

## Bonus: Population Dorling Cartogram (2023)

Plotted **170 mapped economies** with 2023 population from `wdi_multi.csv` (**144** with 2023 remittance data, **26** shown in gray as no remittance data). Circle area is strictly proportional to 2023 population.

![Population Dorling cartogram of personal remittances received, 2023](figures/bonus_dorling_cartogram.svg)

**What it shows that the Q1 map hides (≤80 words):**

Sizing each country by population reveals how many people actually live under each remittance share, rather than how much land a country occupies. Giant populous economies dominate—India (3.4%), Pakistan (7.9%), Bangladesh (5.0%), and the Philippines (8.9%) become unmistakable—while large sparsely populated territories like Canada, Russia, and Australia shrink dramatically. Meanwhile, tiny high-remittance countries like Tajikistan (37.8%) and Nepal (26.2%) remain visible as bright small circles, highlighting that extreme GDP shares occur in comparatively small populations.
