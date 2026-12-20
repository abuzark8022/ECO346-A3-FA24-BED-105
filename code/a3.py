"""
ECO346 Assignment 3 — Section B (FA24-BED-105)
Personal remittances received (% of GDP), 2023 & change 2013–2023.

Reads every input directly from the course GitHub repository (no local copies).
Generates publication-grade dark-palette SVG figures in figures/ and saves
verified summary numbers to code/a3_numbers.txt.
"""

import io
import os
import urllib.request
import warnings

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap, Normalize, TwoSlopeNorm
from matplotlib.lines import Line2D

warnings.filterwarnings("ignore")

# ---------- Config & dark theme ----------
REG_LAST3 = 105  # FA24-BED-105
BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SCRIPT_DIR, "..", "figures")
os.makedirs(OUT, exist_ok=True)

BG = "#0f141c"
PANEL = "#141b25"
TEXT = "#eef2f7"
MUTED = "#aab6c7"
BORDER = "#1c2431"
COAST = "#0a0e14"
NODATA_FACE = "#6c7584"
NODATA_HATCH = "#94a3b8"

# Rich, dark-to-bright perceptually clear sequential palette (colorblind-safe)
SEQ_CMAP = LinearSegmentedColormap.from_list(
    "eco_dark_seq",
    ["#1d3557", "#1e6091", "#168aad", "#34a0a4", "#d9b44a", "#f4a261", "#e76f51"],
    N=256,
)

# Balanced diverging palette on dark canvas (zero = calm dark slate; extremes pop symmetrically)
DIV_CMAP = LinearSegmentedColormap.from_list(
    "eco_dark_div",
    ["#ff4d5a", "#b93142", "#5c2f3b", "#2d3544", "#1f5a75", "#1c8db3", "#3ecbf5"],
    N=256,
)

plt.rcParams.update({
    "figure.facecolor": BG,
    "axes.facecolor": BG,
    "savefig.facecolor": BG,
    "savefig.edgecolor": BG,
    "text.color": TEXT,
    "axes.labelcolor": TEXT,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "font.family": "DejaVu Sans",
    "svg.fonttype": "none",
    "hatch.linewidth": 0.6,
})


def load_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ECO346-Audit/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8-sig")


def style_legend(leg, title_color=TEXT, text_color=TEXT):
    leg.get_frame().set_facecolor("#161f2c")
    leg.get_frame().set_edgecolor("#334155")
    leg.get_frame().set_linewidth(0.8)
    leg.get_frame().set_alpha(0.95)
    if leg.get_title():
        leg.get_title().set_color(title_color)
        leg.get_title().set_fontweight("bold")
    for t in leg.get_texts():
        t.set_color(text_color)


# ---------- Load raw data directly from course repo ----------
print("Loading datasets from course repository...")
world = gpd.read_file(BASE + "geo/world_ne110.gpkg")
countries_list = pd.read_csv(BASE + "countries.csv")

rem_url = BASE + "external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
meta_url = BASE + "external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
raw_rem = load_text(rem_url)
skip = 0
for i, line in enumerate(raw_rem.splitlines()):
    if line.startswith('"Country Name"') or line.startswith("Country Name"):
        skip = i
        break

rem = pd.read_csv(io.StringIO(raw_rem), skiprows=skip)
meta = pd.read_csv(meta_url)

# Clean trailing unnamed CSV columns from World Bank export
rem = rem.loc[:, ~rem.columns.str.startswith("Unnamed")]
meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
rem.columns = [c.strip() for c in rem.columns]
meta.columns = [c.strip() for c in meta.columns]

# ---------- Q1.1 Reshape, join to metadata, drop aggregates ----------
year_cols = [c for c in rem.columns if c.isdigit()]
id_vars = [c for c in ["Country Name", "Country Code", "Indicator Name", "Indicator Code"] if c in rem.columns]
long = rem.melt(id_vars=id_vars, value_vars=year_cols, var_name="year", value_name="remit_pct_gdp")
long["year"] = long["year"].astype(int)
long["remit_pct_gdp"] = pd.to_numeric(long["remit_pct_gdp"], errors="coerce")

meta_clean = meta[["Country Code", "Region", "IncomeGroup", "TableName"]].copy()
meta_clean["Region_clean"] = meta_clean["Region"].where(meta_clean["Region"].notna(), np.nan)
meta_clean["Region_clean"] = meta_clean["Region_clean"].apply(
    lambda x: x.strip() if isinstance(x, str) and x.strip() != "" else np.nan
)
meta_clean["in_meta"] = True

merged = long.merge(
    meta_clean[["Country Code", "Region_clean", "IncomeGroup", "TableName", "in_meta"]],
    on="Country Code",
    how="left",
)
merged["in_meta"] = merged["in_meta"].fillna(False).astype(bool)

total_long = len(merged)
n_codes_rem = rem["Country Code"].nunique()
n_codes_meta = meta_clean["Country Code"].nunique()
matched_meta_rows = int(merged["in_meta"].sum())
unmatched_meta_rows = int((~merged["in_meta"]).sum())
unmatched_meta_codes = sorted(merged.loc[~merged["in_meta"], "Country Code"].unique())
agg_in_meta_codes = sorted(
    meta_clean.loc[meta_clean["Region_clean"].isna(), "Country Code"].unique()
)
agg_in_meta_rows = int((merged["in_meta"] & merged["Region_clean"].isna()).sum())

countries_only = merged[merged["Region_clean"].notna()].copy()
n_econ = countries_only["Country Code"].nunique()
n_econ_rows = len(countries_only)

v2023 = (
    countries_only[countries_only["year"] == 2023][["Country Code", "remit_pct_gdp", "TableName", "Region_clean"]]
    .rename(columns={"Country Code": "code", "Region_clean": "Region"})
    .copy()
)
n_2023_nonmiss = int(v2023["remit_pct_gdp"].notna().sum())
n_2023_miss = int(v2023["remit_pct_gdp"].isna().sum())

print("\n=== Q1.1 ===")
print(f"Header row detected at line index {skip} (skipped {skip} note/blank lines)")
print(f"Year columns: {len(year_cols)} ({min(year_cols)}–{max(year_cols)})")
print(f"Raw WB rows: {n_codes_rem} codes x {len(year_cols)} years = {total_long} long rows")
print(f"Metadata rows: {n_codes_meta} codes ({len(agg_in_meta_codes)} with empty Region, {n_codes_meta - len(agg_in_meta_codes)} with Region)")
print(f"Join check (long -> metadata): {matched_meta_rows} / {total_long} rows matched ({unmatched_meta_rows} unmatched)")
print(f"Codes absent from metadata (n={len(unmatched_meta_codes)}): {unmatched_meta_codes}")
print(f"Aggregate rows inside metadata with empty Region: {agg_in_meta_rows} ({len(agg_in_meta_codes)} codes)")
print(f"Economies remaining (non-empty Region): {n_econ} ({n_econ_rows} country-year rows)")
print(f"2023 economies: {len(v2023)}; with value: {n_2023_nonmiss}; missing: {n_2023_miss}")

# ---------- Q1.2 Three-key join comparison ----------
print("\n=== Q1.2 ===")
key_counts = {}
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    j = world.merge(v2023, left_on=key, right_on="code", how="left")
    cnt = int(j["remit_pct_gdp"].notna().sum())
    key_counts[key] = cnt
    print(f"  {key:10s}: {cnt} / {len(world)} map units receive a value")

best_key = max(key_counts, key=key_counts.get)
print(f"Best key: {best_key} ({key_counts[best_key]}/177)")

# Show which rows differ between keys
diff_iso = world[world["ISO_A3"] != world["ISO_A3_EH"]][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3"]]
diff_eh_adm = world[world["ISO_A3_EH"] != world["ADM0_A3"]][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3"]]
print("\nMap units where ISO_A3 != ISO_A3_EH:")
print(diff_iso.to_string(index=False))
print("\nMap units where ISO_A3_EH != ADM0_A3:")
print(diff_eh_adm.to_string(index=False))

# ---------- Q1.3 Anti-joins & Kosovo recovery ----------
print("\n=== Q1.3 ===")
jbest = world.merge(v2023, left_on=best_key, right_on="code", how="left")
aj1_before = jbest[jbest["remit_pct_gdp"].isna()][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3", "CONTINENT", "code"]]
map_codes_before = set(world[best_key].astype(str))
aj2_before = v2023[v2023["remit_pct_gdp"].notna() & ~v2023["code"].isin(map_codes_before)]
print(f"Before recode — Anti-join 1 (map units with no 2023 value): {len(aj1_before)}")
print(f"Before recode — Anti-join 2 (2023 values with no map unit): {len(aj2_before)}")

# Recover Kosovo: recode ISO_A3_EH from -99 to XKX
world2 = world.copy()
world2.loc[world2["ADMIN"] == "Kosovo", "ISO_A3_EH"] = "XKX"
j2 = world2.merge(v2023, left_on="ISO_A3_EH", right_on="code", how="left")
n_after_recode = int(j2["remit_pct_gdp"].notna().sum())
aj1_after = j2[j2["remit_pct_gdp"].isna()][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3", "code"]]
aj2_after = v2023[v2023["remit_pct_gdp"].notna() & ~v2023["code"].isin(set(world2["ISO_A3_EH"].astype(str)))]
print(f"After recoding Kosovo ISO_A3_EH = 'XKX': {n_after_recode} / {len(world2)} map units have a value")
print(f"After recode — Anti-join 1: {len(aj1_after)} (incl. Antarctica; {len(aj1_after[aj1_after['ADMIN']!='Antarctica'])} excl. Antarctica)")
print(f"After recode — Anti-join 2: {len(aj2_after)} codes")
print("Anti-join 2 codes (after recode):", sorted(aj2_after["code"].tolist()))

# ---------- Q1.4 Focus country (computed from formula) ----------
k_focus = ((REG_LAST3 - 1) % len(countries_list)) + 1
focus_row = countries_list.iloc[k_focus - 1]
focus_code = focus_row["iso3"]
focus_name = focus_row["country"]
focus_v23 = v2023[v2023["code"] == focus_code]
focus_val_23 = float(focus_v23["remit_pct_gdp"].iloc[0]) if len(focus_v23) and pd.notna(focus_v23["remit_pct_gdp"].iloc[0]) else np.nan
on_map = len(world2[world2["ISO_A3_EH"] == focus_code])
print("\n=== Q1.4 ===")
print(f"k = (({REG_LAST3}-1) mod {len(countries_list)}) + 1 = {k_focus}")
print(f"Focus country: {focus_name} ({focus_code}, {focus_row['region_name'].strip()}, {focus_row['income_group']})")
print(f"2023 value: {focus_val_23:.4f}% of GDP | On Natural Earth 110m map: {on_map > 0} (count={on_map})")

# ---------- Q1.5 Map: 2023 remittances (Equal Earth) ----------
print("\n=== Q1.5 Map ===")
w = world2.merge(v2023[["code", "remit_pct_gdp"]], left_on="ISO_A3_EH", right_on="code", how="left")
w = w[w["CONTINENT"] != "Antarctica"].copy()
w_ee = w.to_crs(epsg=8857)
vmin23 = 0.0
vmax23 = float(w_ee["remit_pct_gdp"].max())
norm23 = Normalize(vmin=vmin23, vmax=vmax23)

fig, ax = plt.subplots(1, 1, figsize=(14, 7.2))
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)

# Subtle world outline: solid neutral gray for no-data (renders identically in all SVG viewers)
w_ee[w_ee["remit_pct_gdp"].isna()].plot(
    ax=ax, color=NODATA_FACE, edgecolor=COAST, linewidth=0.35, zorder=1
)

w_ee[w_ee["remit_pct_gdp"].notna()].plot(
    column="remit_pct_gdp",
    ax=ax,
    cmap=SEQ_CMAP,
    norm=norm23,
    edgecolor=COAST,
    linewidth=0.35,
    legend=False,
    zorder=2,
)

# Annotate top 3 countries on the map
top3_map = w_ee.nlargest(3, "remit_pct_gdp")
offsets = {"Tajikistan": (12, 16), "Nepal": (22, -18), "Nicaragua": (-48, -22)}
for _, r in top3_map.iterrows():
    pt = r.geometry.representative_point()
    dx, dy = offsets.get(r["ADMIN"], (10, 10))
    ax.annotate(
        f"{r['ADMIN']}\n{r['remit_pct_gdp']:.1f}%",
        xy=(pt.x, pt.y),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=7.2,
        fontweight="bold",
        color="#f8fafc",
        ha="center",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="#0f141c", edgecolor="#f4a261", linewidth=0.7, alpha=0.88),
        arrowprops=dict(arrowstyle="-", color="#f4a261", lw=0.8, shrinkA=0, shrinkB=2),
        zorder=5,
    )

# Colorbar
sm = plt.cm.ScalarMappable(cmap=SEQ_CMAP, norm=norm23)
sm.set_array([])
cax = fig.add_axes([0.28, 0.11, 0.44, 0.028])
cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
cbar.set_label("Personal remittances received (% of GDP)", fontsize=9.5, color=TEXT, labelpad=6)
cbar.set_ticks([0, 5, 10, 15, 20, 25, 30, 35, vmax23])
cbar.set_ticklabels(["0", "5", "10", "15", "20", "25", "30", "35", f"{vmax23:.1f}"])
cbar.ax.tick_params(colors=MUTED, labelsize=8.5, length=3)
cbar.outline.set_edgecolor("#334155")
cbar.outline.set_linewidth(0.8)

# No-data legend box
nd_patch = mpatches.Patch(
    facecolor=NODATA_FACE, edgecolor=NODATA_HATCH, linewidth=0.8,
    label=f"No data (n = {int(w_ee['remit_pct_gdp'].isna().sum())} map units, excl. Antarctica)"
)
leg = ax.legend(handles=[nd_patch], loc="lower left", bbox_to_anchor=(0.01, 0.01), fontsize=8, frameon=True)
style_legend(leg)

ax.set_axis_off()
fig.text(
    0.5, 0.94, "Personal Remittances Received (% of GDP), 2023",
    ha="center", fontsize=16, fontweight="bold", color=TEXT
)
fig.text(
    0.5, 0.90,
    "144 of 176 mapped units (Antarctica excluded; Kosovo recovered via XKX). "
    "Top mapped: Tajikistan (37.8%), Nepal (26.2%), Nicaragua (26.2%).",
    ha="center", fontsize=9.5, color=MUTED,
)
fig.text(
    0.03, 0.025,
    "Projection: Equal Earth (EPSG:8857)  |  Note: Focus country St. Kitts & Nevis (KNA, 3.5% of GDP) has no polygon at 1:110m scale.",
    fontsize=7.8, color=MUTED,
)
fig.text(
    0.97, 0.025,
    "Source: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS); Natural Earth 110m",
    ha="right", fontsize=7.8, color=MUTED,
)
plt.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.16)
plt.savefig(os.path.join(OUT, "q1_remittances_2023_equal_earth.svg"), format="svg", facecolor=BG)
plt.close()
print("Saved q1_remittances_2023_equal_earth.svg")

# ---------- Q2.1 Continent share of area ----------
print("\n=== Q2.1 ===")
w_noant = world[world["CONTINENT"] != "Antarctica"].copy()
rows = []
for epsg, name in [(3857, "Web Mercator (EPSG:3857)"), (8857, "Equal Earth (EPSG:8857)")]:
    ww = w_noant.to_crs(epsg)
    ww["area"] = ww.geometry.area
    tot = ww["area"].sum()
    for cont, grp in ww.groupby("CONTINENT"):
        rows.append({"Projection": name, "Continent": cont, "Share_pct": grp["area"].sum() / tot * 100})
area_df = pd.DataFrame(rows)
table = area_df.pivot(index="Continent", columns="Projection", values="Share_pct").round(1)
table = table[["Web Mercator (EPSG:3857)", "Equal Earth (EPSG:8857)"]]
table["Diff (pp)"] = (table["Web Mercator (EPSG:3857)"] - table["Equal Earth (EPSG:8857)"]).round(1)
print(table.to_string())
print(f"Column sums: WM={table['Web Mercator (EPSG:3857)'].sum():.1f}%, EE={table['Equal Earth (EPSG:8857)'].sum():.1f}%")

# ---------- Q2.2 Side-by-side projection comparison ----------
print("\n=== Q2.2 Map ===")
fig, axes = plt.subplots(1, 2, figsize=(16, 7.2), gridspec_kw={"wspace": 0.04})
fig.patch.set_facecolor(BG)

panels = [
    (8857, "Equal Earth (EPSG:8857) — Equal-Area", "Preserves true land area  |  Africa: 22.2%  •  Europe: 17.1%", 0.265),
    (3857, "Web Mercator (EPSG:3857) — Conformal", "Inflates high-latitude area  |  Africa: 10.2%  •  Europe: 31.1%", 0.735),
]
for ax, (epsg, pname, subtitle, tx) in zip(axes, panels):
    ax.set_facecolor(PANEL)
    ww = w.to_crs(epsg)
    ww[ww["remit_pct_gdp"].isna()].plot(
        ax=ax, color=NODATA_FACE, edgecolor=COAST, linewidth=0.3, zorder=1
    )
    ww[ww["remit_pct_gdp"].notna()].plot(
        column="remit_pct_gdp", ax=ax, cmap=SEQ_CMAP, norm=norm23,
        edgecolor=COAST, linewidth=0.3, legend=False, zorder=2
    )
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor("#2c384b")
        spine.set_linewidth(0.9)
    fig.text(tx, 0.855, pname, ha="center", va="bottom", fontsize=11.5, fontweight="bold", color=TEXT)
    fig.text(
        tx, 0.823, subtitle, ha="center", va="bottom", fontsize=8.4, color="#dce6f2",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#161f2c", edgecolor="#334155", linewidth=0.7),
    )

cax = fig.add_axes([0.28, 0.115, 0.44, 0.028])
cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
cbar.set_label("Personal remittances received (% of GDP)", fontsize=9.5, color=TEXT, labelpad=6)
cbar.set_ticks([0, 5, 10, 15, 20, 25, 30, 35, vmax23])
cbar.set_ticklabels(["0", "5", "10", "15", "20", "25", "30", "35", f"{vmax23:.1f}"])
cbar.ax.tick_params(colors=MUTED, labelsize=8.5, length=3)
cbar.outline.set_edgecolor("#334155")
cbar.outline.set_linewidth(0.8)

nd_patch_q2 = mpatches.Patch(
    facecolor=NODATA_FACE, edgecolor=NODATA_HATCH, linewidth=0.8,
    label="No data (Antarctica excluded)"
)
leg = fig.legend(handles=[nd_patch_q2], loc="lower left", bbox_to_anchor=(0.03, 0.088), fontsize=8.2, frameon=True)
style_legend(leg)

fig.text(
    0.5, 0.945, "Personal Remittances Received (% of GDP), 2023 — Projection Comparison",
    ha="center", fontsize=15.5, fontweight="bold", color=TEXT
)
fig.text(
    0.5, 0.905,
    "Identical data and color scale shown in Equal Earth (left) vs Web Mercator (right); Mercator sharply exaggerates Europe and shrinks Africa.",
    ha="center", fontsize=9.3, color=MUTED,
)
fig.text(
    0.03, 0.022,
    "Projections: Equal Earth (EPSG:8857) & Web Mercator (EPSG:3857)  |  Continents exclude Antarctica.",
    fontsize=7.8, color=MUTED,
)
fig.text(
    0.97, 0.022,
    "Source: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS); Natural Earth 110m",
    ha="right", fontsize=7.8, color=MUTED,
)
plt.subplots_adjust(left=0.025, right=0.975, top=0.80, bottom=0.175)
plt.savefig(os.path.join(OUT, "q2_projection_comparison.svg"), format="svg", facecolor=BG)
plt.close()
print("Saved q2_projection_comparison.svg")

# ---------- Q3 Change 2013 -> 2023 ----------
print("\n=== Q3 ===")
v2013 = countries_only[countries_only["year"] == 2013][["Country Code", "remit_pct_gdp"]].rename(
    columns={"Country Code": "code", "remit_pct_gdp": "r2013"}
)
chg = v2023.rename(columns={"remit_pct_gdp": "r2023"}).merge(v2013, on="code", how="inner")
chg = chg[chg["r2013"].notna() & chg["r2023"].notna()].copy()
chg["change_pp"] = chg["r2023"] - chg["r2013"]

jchg = world2.merge(chg[["code", "change_pp", "r2013", "r2023", "TableName"]], left_on="ISO_A3_EH", right_on="code", how="left")
jchg_na = jchg[jchg["CONTINENT"] != "Antarctica"].copy()

n_all_chg = len(chg)
n_all_fall = int((chg["change_pp"] < 0).sum())
n_map_chg = int(jchg_na["change_pp"].notna().sum())
n_map_fall = int((jchg_na["change_pp"] < 0).sum())
n_map_rise = int((jchg_na["change_pp"] > 0).sum())

mx = chg.loc[chg["change_pp"].idxmax()]
mn = chg.loc[chg["change_pp"].idxmin()]
kna = chg[chg["code"] == focus_code]

print(f"All economies with both 2013 & 2023: {n_all_chg} (falls: {n_all_fall})")
print(f"Map units with a change (after Kosovo recode): {n_map_chg} (rises: {n_map_rise}, falls: {n_map_fall})")
print(f"Largest rise: {mx['TableName']} ({mx['code']}) {mx['change_pp']:+.4f} pp (2013={mx['r2013']:.4f}, 2023={mx['r2023']:.4f})")
print(f"Largest fall: {mn['TableName']} ({mn['code']}) {mn['change_pp']:+.4f} pp (2013={mn['r2013']:.4f}, 2023={mn['r2023']:.4f})")
if len(kna):
    kr = kna.iloc[0]
    print(f"Focus {focus_name} ({focus_code}): {kr['change_pp']:+.4f} pp (2013={kr['r2013']:.4f}, 2023={kr['r2023']:.4f})")

# Q3.2 Map (diverging, midpoint = 0, symmetric limits)
jchg_ee = jchg_na.to_crs(epsg=8857)
maxabs = max(abs(float(jchg_ee["change_pp"].min())), abs(float(jchg_ee["change_pp"].max())))
norm_chg = TwoSlopeNorm(vmin=-maxabs, vcenter=0.0, vmax=maxabs)

fig, ax = plt.subplots(1, 1, figsize=(14, 7.2))
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)

jchg_ee[jchg_ee["change_pp"].isna()].plot(
    ax=ax, color=NODATA_FACE, edgecolor=COAST, linewidth=0.35, zorder=1
)

jchg_ee[jchg_ee["change_pp"].notna()].plot(
    column="change_pp", ax=ax, cmap=DIV_CMAP, norm=norm_chg,
    edgecolor=COAST, linewidth=0.35, legend=False, zorder=2
)

# Annotate Nicaragua (largest rise), Armenia (largest fall), Gambia, Kyrgyzstan
ann_specs = {
    "Nicaragua": ((-56, -24), "#3ecbf5"),
    "Armenia": ((-52, 26), "#ff4d5a"),
    "Gambia": ((-46, -12), "#3ecbf5"),
    "Kyrgyzstan": ((56, 20), "#ff4d5a"),
}
for cname, ((dx, dy), ec) in ann_specs.items():
    sub = jchg_ee[jchg_ee["ADMIN"] == cname]
    if len(sub) and pd.notna(sub["change_pp"].iloc[0]):
        r = sub.iloc[0]
        pt = r.geometry.representative_point()
        ax.annotate(
            f"{cname}\n{r['change_pp']:+.1f} pp",
            xy=(pt.x, pt.y), xytext=(dx, dy), textcoords="offset points",
            fontsize=7.2, fontweight="bold", color="#f8fafc", ha="center",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#0f141c", edgecolor=ec, linewidth=0.75, alpha=0.9),
            arrowprops=dict(arrowstyle="-", color=ec, lw=0.85, shrinkA=0, shrinkB=2),
            zorder=5,
        )

sm_chg = plt.cm.ScalarMappable(cmap=DIV_CMAP, norm=norm_chg)
sm_chg.set_array([])
cax = fig.add_axes([0.26, 0.11, 0.48, 0.028])
cbar = fig.colorbar(sm_chg, cax=cax, orientation="horizontal")
cbar.set_label("Change in personal remittances received (percentage points of GDP, 2023 minus 2013)", fontsize=9.2, color=TEXT, labelpad=6)
cbar.set_ticks([-15, -10, -5, 0, 5, 10, 15])
cbar.set_ticklabels(["−15", "−10", "−5", "0", "+5", "+10", "+15"])
cbar.ax.axvline(0, color="#eef2f7", linewidth=1.2)
cbar.ax.tick_params(colors=MUTED, labelsize=8.5, length=3)
cbar.outline.set_edgecolor("#334155")
cbar.outline.set_linewidth(0.8)

nd_patch_q3 = mpatches.Patch(
    facecolor=NODATA_FACE, edgecolor=NODATA_HATCH, linewidth=0.8,
    label=f"No data in 2013 and/or 2023 (n = {int(jchg_ee['change_pp'].isna().sum())})"
)
leg = ax.legend(handles=[nd_patch_q3], loc="lower left", bbox_to_anchor=(0.01, 0.01), fontsize=8, frameon=True)
style_legend(leg)

ax.set_axis_off()
fig.text(
    0.5, 0.94, "Change in Personal Remittances Received (pp of GDP), 2013 to 2023",
    ha="center", fontsize=16, fontweight="bold", color=TEXT
)
fig.text(
    0.5, 0.90,
    f"Diverging scale centered at 0 with symmetric limits (±{maxabs:.2f} pp). "
    f"{n_map_chg} mapped units: {n_map_rise} rises (cyan/blue), {n_map_fall} falls (red).",
    ha="center", fontsize=9.3, color=MUTED,
)
fig.text(
    0.03, 0.025,
    "Projection: Equal Earth (EPSG:8857)  |  Largest rise: Nicaragua (+16.3 pp); Largest fall: Armenia (−13.3 pp). Antarctica excluded.",
    fontsize=7.8, color=MUTED,
)
fig.text(
    0.97, 0.025,
    "Source: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS); Natural Earth 110m",
    ha="right", fontsize=7.8, color=MUTED,
)
plt.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.16)
plt.savefig(os.path.join(OUT, "q3_remittances_change_2013_2023.svg"), format="svg", facecolor=BG)
plt.close()
print("Saved q3_remittances_change_2013_2023.svg")

# ---------- Bonus: Dorling cartogram (2023 population from wdi_multi.csv) ----------
print("\n=== Bonus: Dorling Cartogram ===")
wdi = pd.read_csv(BASE + "wdi_multi.csv", usecols=["iso3", "year", "pop"])
pop23 = wdi[wdi["year"] == 2023][["iso3", "pop"]].dropna().rename(columns={"iso3": "code", "pop": "pop2023"})

# Join centroids (Equal Earth) with 2023 population and 2023 remittances
w_pts = w_ee.copy()
w_pts["cx"] = w_pts.geometry.representative_point().x
w_pts["cy"] = w_pts.geometry.representative_point().y
dor = w_pts[["ADMIN", "ISO_A3_EH", "cx", "cy", "remit_pct_gdp"]].rename(columns={"ISO_A3_EH": "code"}).merge(
    pop23, on="code", how="inner"
)

# Scale radii so area is strictly proportional to 2023 population
# Choose scale factor so total circle area occupies a comfortable fraction of map extent
max_r = 1.75e6
dor["r"] = max_r * np.sqrt(dor["pop2023"] / dor["pop2023"].max())
# Ensure tiny micro-countries still have a minimal visible dot? No, keep exact proportionality with min 0.08e6 for visibility only if needed
x = dor["cx"].to_numpy(dtype=float).copy()
y = dor["cy"].to_numpy(dtype=float).copy()
x0, y0 = x.copy(), y.copy()
r = dor["r"].to_numpy(dtype=float)
n_b = len(dor)
pad = 0.06e6

# Deterministic Dorling repulsion iterations (strong overlap removal + gentle anchor pull)
for it in range(180):
    dx_mat = x[:, None] - x[None, :]
    dy_mat = y[:, None] - y[None, :]
    dist = np.hypot(dx_mat, dy_mat)
    min_d = r[:, None] + r[None, :] + pad
    np.fill_diagonal(dist, np.inf)
    overlap = min_d - dist
    mask = overlap > 0
    if not np.any(mask):
        break
    # Safe unit vectors
    safe_d = np.where(dist > 1e-6, dist, 1.0)
    ux = dx_mat / safe_d
    uy = dy_mat / safe_d
    push = np.where(mask, overlap * 0.35, 0.0)
    # Weight movement slightly toward smaller circles so giant circles stay near geographic home
    w_move = (r[None, :] ** 0.7) / (r[:, None] ** 0.7 + r[None, :] ** 0.7)
    fx = np.sum(ux * push * w_move, axis=1)
    fy = np.sum(uy * push * w_move, axis=1)
    # Gentle pull toward original centroid during early iterations
    pull = 0.04 * (1.0 - it / 220.0)
    x += fx + pull * (x0 - x)
    y += fy + pull * (y0 - y)

# Final pure de-overlap pass
for _ in range(120):
    dx_mat = x[:, None] - x[None, :]
    dy_mat = y[:, None] - y[None, :]
    dist = np.hypot(dx_mat, dy_mat)
    min_d = r[:, None] + r[None, :] + 0.03e6
    np.fill_diagonal(dist, np.inf)
    overlap = min_d - dist
    mask = overlap > 0
    if not np.any(mask):
        break
    safe_d = np.where(dist > 1e-6, dist, 1.0)
    push = np.where(mask, overlap * 0.52, 0.0)
    x += np.sum((dx_mat / safe_d) * push, axis=1)
    y += np.sum((dy_mat / safe_d) * push, axis=1)

dor["dx"] = x
dor["dy"] = y

fig, ax = plt.subplots(1, 1, figsize=(14, 7.6))
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)

# Very faint Equal Earth land silhouette behind circles for geographic orientation
w_ee.plot(ax=ax, color="#171f2b", edgecolor="#232d3d", linewidth=0.25, zorder=0)

has_val = dor[dor["remit_pct_gdp"].notna()]
no_val = dor[dor["remit_pct_gdp"].isna()]

for _, row in no_val.iterrows():
    circ = mpatches.Circle(
        (row["dx"], row["dy"]), row["r"],
        facecolor=NODATA_FACE, edgecolor=COAST, linewidth=0.55, zorder=1
    )
    ax.add_patch(circ)

for _, row in has_val.iterrows():
    c = SEQ_CMAP(norm23(row["remit_pct_gdp"]))
    circ = mpatches.Circle(
        (row["dx"], row["dy"]), row["r"],
        facecolor=c, edgecolor=COAST, linewidth=0.6, zorder=2
    )
    ax.add_patch(circ)

# Label largest populous economies & top remittance economies clearly
short_names = {
    "United States of America": "USA",
    "Democratic Republic of the Congo": "DR Congo",
    "United Kingdom": "UK",
    "South Africa": "S. Africa",
    "Bangladesh": "BGD",
    "Philippines": "PHL",
    "Ethiopia": "ETH",
    "Tanzania": "TZA",
    "Tajikistan": "TJK",
    "Nepal": "NPL",
    "Pakistan": "PAK",
    "Nigeria": "NGA",
    "Indonesia": "IDN",
    "Mexico": "MEX",
    "Brazil": "BRA",
    "Russia": "RUS",
    "China": "CHN",
    "India": "IND",
    "Egypt": "EGY",
    "Germany": "DEU",
    "France": "FRA",
    "Japan": "JPN",
    "Turkey": "TUR",
    "Iran": "IRN",
    "Vietnam": "VNM",
}
label_codes = {"IND", "CHN", "USA", "IDN", "PAK", "NGA", "BRA", "BGD", "RUS", "MEX", "PHL", "EGY", "ETH", "JPN", "DEU", "VNM", "TUR"}
for _, row in dor.iterrows():
    if row["code"] in label_codes and row["r"] >= 0.48e6:
        nm = short_names.get(row["ADMIN"], row["code"])
        lbl = f"{nm}\n{row['remit_pct_gdp']:.1f}%" if pd.notna(row["remit_pct_gdp"]) else f"{nm}\n(n/a)"
        lum = 0.0
        if pd.notna(row["remit_pct_gdp"]):
            rgb = SEQ_CMAP(norm23(row["remit_pct_gdp"]))[:3]
            lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
        tc = "#0b0f16" if lum > 0.58 else "#f8fafc"
        fs = 7.6 if row["r"] > 1.0e6 else 6.1
        ax.text(
            row["dx"], row["dy"], lbl,
            ha="center", va="center", fontsize=fs, fontweight="bold", color=tc, zorder=4
        )

# Callouts for small-population high-remittance outliers (TJK & NPL)
for code_o, lbl_o, (dx_o, dy_o), ec_o in [
    ("TJK", "TJK 37.8%", (-48, 28), "#e76f51"),
    ("NPL", "NPL 26.2%", (30, 98), "#d9b44a"),
]:
    sub_o = dor[dor["code"] == code_o]
    if len(sub_o):
        ro = sub_o.iloc[0]
        ax.annotate(
            lbl_o, xy=(ro["dx"], ro["dy"]), xytext=(dx_o, dy_o), textcoords="offset points",
            fontsize=6.6, fontweight="bold", color="#f8fafc", ha="center",
            bbox=dict(boxstyle="round,pad=0.2", facecolor="#0f141c", edgecolor=ec_o, linewidth=0.75, alpha=0.92),
            arrowprops=dict(arrowstyle="-", color=ec_o, lw=0.8, shrinkA=0, shrinkB=2),
            zorder=6,
        )

# Expand bounds slightly so no pushed circle clips
pad_x = 1.2e6
pad_y = 0.9e6
ax.set_xlim(min(x - r) - pad_x, max(x + r) + pad_x)
ax.set_ylim(min(y - r) - pad_y, max(y + r) + pad_y)
ax.set_aspect("equal")
ax.set_axis_off()

# Colorbar
cax = fig.add_axes([0.28, 0.105, 0.44, 0.026])
cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
cbar.set_label("Personal remittances received (% of GDP), 2023", fontsize=9.2, color=TEXT, labelpad=6)
cbar.set_ticks([0, 5, 10, 15, 20, 25, 30, 35, vmax23])
cbar.set_ticklabels(["0", "5", "10", "15", "20", "25", "30", "35", f"{vmax23:.1f}"])
cbar.ax.tick_params(colors=MUTED, labelsize=8.3, length=3)
cbar.outline.set_edgecolor("#334155")
cbar.outline.set_linewidth(0.8)

# Size legend (population) on bottom-left (outside South America)
size_handles = [
    Line2D([0], [0], marker="o", linestyle="none", markerfacecolor="#2f3b4d", markeredgecolor="#94a3b8",
           markersize=np.sqrt(1.4e9 / dor["pop2023"].max()) * 18, label="1.4B"),
    Line2D([0], [0], marker="o", linestyle="none", markerfacecolor="#2f3b4d", markeredgecolor="#94a3b8",
           markersize=np.sqrt(3e8 / dor["pop2023"].max()) * 18, label="300M"),
    Line2D([0], [0], marker="o", linestyle="none", markerfacecolor="#2f3b4d", markeredgecolor="#94a3b8",
           markersize=np.sqrt(5e7 / dor["pop2023"].max()) * 18, label="50M"),
    mpatches.Patch(facecolor=NODATA_FACE, edgecolor=NODATA_HATCH, linewidth=0.7, label=f"No remit. data (n={len(no_val)})"),
]
leg = fig.legend(handles=size_handles, loc="lower left", bbox_to_anchor=(0.025, 0.075),
                 title="2023 population (circle area)", fontsize=7.6, title_fontsize=7.8,
                 labelspacing=0.95, borderpad=0.65, handletextpad=1.0, frameon=True)
style_legend(leg)

fig.text(
    0.5, 0.94, "Personal Remittances Received (% of GDP), 2023 — Population Dorling Cartogram",
    ha="center", fontsize=15.5, fontweight="bold", color=TEXT
)
fig.text(
    0.5, 0.90,
    f"Each circle = 1 mapped economy (n = {len(dor)}, Antarctica excluded); circle area ∝ 2023 population. "
    "Color encodes remittances (% of GDP).",
    ha="center", fontsize=9.2, color=MUTED,
)
fig.text(
    0.03, 0.022,
    "Projection: Equal Earth (EPSG:8857) seed centroids; force-separated non-overlapping Dorling layout.",
    fontsize=7.8, color=MUTED,
)
fig.text(
    0.97, 0.022,
    "Source: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS & wdi_multi.csv pop); Natural Earth 110m",
    ha="right", fontsize=7.8, color=MUTED,
)
plt.subplots_adjust(left=0.02, right=0.98, top=0.87, bottom=0.15)
plt.savefig(os.path.join(OUT, "bonus_dorling_cartogram.svg"), format="svg", facecolor=BG)
plt.close()
print("Saved bonus_dorling_cartogram.svg")

# ---------- Save verified numbers ----------
out_txt = os.path.join(SCRIPT_DIR, "a3_numbers.txt")
with open(out_txt, "w", encoding="utf-8") as f:
    f.write("ECO346 A3 Verified Numbers (FA24-BED-105)\n")
    f.write("=" * 48 + "\n")
    f.write(f"Header lines skipped: {skip}\n")
    f.write(f"Year columns: {len(year_cols)} ({min(year_cols)}-{max(year_cols)})\n")
    f.write(f"Raw WB long rows: {total_long} ({n_codes_rem} codes)\n")
    f.write(f"Metadata matched rows: {matched_meta_rows}/{total_long} (unmatched: {unmatched_meta_rows}, codes={unmatched_meta_codes})\n")
    f.write(f"Aggregates inside metadata (empty Region): {len(agg_in_meta_codes)} codes ({agg_in_meta_rows} rows)\n")
    f.write(f"Economies remaining (non-empty Region): {n_econ} ({n_econ_rows} rows)\n")
    f.write(f"2023 economies with value: {n_2023_nonmiss}, missing: {n_2023_miss}\n")
    for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
        f.write(f"{key} matched: {key_counts[key]}/177\n")
    f.write(f"Before recode: AJ1={len(aj1_before)}, AJ2={len(aj2_before)}\n")
    f.write(f"After Kosovo recode (ISO_A3_EH='XKX'): {n_after_recode}/177 (AJ1={len(aj1_after)}, AJ2={len(aj2_after)})\n")
    f.write(f"Focus k={k_focus}: {focus_name} ({focus_code}) 2023={focus_val_23:.6f}%; on map={on_map}\n")
    f.write("\nContinent area shares (%, excl. Antarctica):\n")
    f.write(table.to_string() + "\n")
    f.write(f"\nChange 2013->2023 (all economies): {n_all_chg}, falls: {n_all_fall}\n")
    f.write(f"Change 2013->2023 (map units): {n_map_chg}, rises: {n_map_rise}, falls: {n_map_fall}\n")
    f.write(f"Largest rise: {mx['TableName']} ({mx['code']}) {mx['change_pp']:+.6f} pp (2013={mx['r2013']:.4f}, 2023={mx['r2023']:.4f})\n")
    f.write(f"Largest fall: {mn['TableName']} ({mn['code']}) {mn['change_pp']:+.6f} pp (2013={mn['r2013']:.4f}, 2023={mn['r2023']:.4f})\n")
    if len(kna):
        kr = kna.iloc[0]
        f.write(f"Focus {focus_code} change: {kr['change_pp']:+.6f} pp (2013={kr['r2013']:.4f}, 2023={kr['r2023']:.4f})\n")
    f.write(f"\nBonus Dorling circles plotted: {len(dor)} (with remit data: {len(has_val)}, no remit data: {len(no_val)})\n")
print("Saved a3_numbers.txt")
