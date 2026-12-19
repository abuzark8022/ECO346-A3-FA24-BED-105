import io, os, urllib.request, warnings
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import TwoSlopeNorm

warnings.filterwarnings("ignore")
BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
OUT = os.path.join(os.path.dirname(__file__), "..", "figures")
os.makedirs(OUT, exist_ok=True)

def read_csv_url(url, **kw):
    return pd.read_csv(url, **kw)

# ---------- Load data ----------
world = gpd.read_file(BASE + "geo/world_ne110.gpkg")

# remittances raw (has note lines above header)
rem_url = BASE + "external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
meta_url = BASE + "external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
# find header row
raw = urllib.request.urlopen(rem_url).read().decode("utf-8-sig")
skip = 0
for i, line in enumerate(raw.splitlines()):
    if line.startswith('"Country Name"') or line.startswith('Country Name'):
        skip = i
        break
rem = pd.read_csv(io.StringIO(raw), skiprows=skip)
meta = read_csv_url(meta_url)
rem.columns = [c.strip() for c in rem.columns]
meta.columns = [c.strip() for c in meta.columns]

year_cols = [c for c in rem.columns if c.strip().isdigit()]
id_vars = [c for c in ["Country Name", "Country Code", "Indicator Name", "Indicator Code"] if c in rem.columns]
long = rem.melt(id_vars=id_vars, value_vars=year_cols, var_name="year", value_name="remit_pct_gdp")
long["year"] = long["year"].astype(int)
long["remit_pct_gdp"] = pd.to_numeric(long["remit_pct_gdp"], errors="coerce")

meta2 = meta[["Country Code", "Region", "IncomeGroup", "TableName"]].copy()
meta2["Region"] = meta2["Region"].astype(str).str.strip()
meta2["is_agg"] = meta2["Region"].isin(["", "nan", "NaN", "None"])

merged = long.merge(meta2[["Country Code", "Region", "IncomeGroup", "TableName", "is_agg"]],
                    on="Country Code", how="left")
# Q1.1 checks
total_long = len(merged)
matched_meta = merged["Region"].notna().sum()
unmatched_meta = merged["Region"].isna().sum()
unmatched_codes = sorted(merged.loc[merged["Region"].isna(), "Country Code"].unique())
print("=== Q1.1 ===")
print(f"Long rows: {total_long}")
print(f"Matched to metadata: {matched_meta}; unmatched (no meta row): {unmatched_meta}")
print(f"Unmatched codes (n={len(unmatched_codes)}): {unmatched_codes[:10]} ...")

countries_only = merged[(merged["is_agg"] == False) & (merged["Region"].notna())].copy()
n_econ = countries_only["Country Code"].nunique()
v2023 = countries_only[countries_only["year"] == 2023][["Country Code", "remit_pct_gdp", "TableName"]].rename(
    columns={"Country Code": "code"})
n_2023 = len(v2023)
n_2023_nonmiss = v2023["remit_pct_gdp"].notna().sum()
n_2023_miss = v2023["remit_pct_gdp"].isna().sum()
print(f"Economies remaining (non-aggregate): {n_econ}")
print(f"2023 rows: {n_2023}; with value: {n_2023_nonmiss}; missing: {n_2023_miss}")

# Q1.2 join 3 ways
print("\n=== Q1.2 ===")
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    j = world.merge(v2023, left_on=key, right_on="code", how="left")
    print(f"{key}: {j['remit_pct_gdp'].notna().sum()} of {len(world)} map units matched")

# Q1.3 best key = ISO_A3_EH, anti-joins, recover Kosovo
print("\n=== Q1.3 ===")
best_key = "ISO_A3_EH"
jbest = world.merge(v2023, left_on=best_key, right_on="code", how="left")
map_unmatched = jbest[jbest["remit_pct_gdp"].isna()][["ADMIN", "ISO_A3", "ISO_A3_EH", "ADM0_A3", "CONTINENT"]]
print(f"Map units with no value (best key {best_key}): {len(map_unmatched)}")
# anti-join 1: map units with no 2023 data
print("Anti-join 1 (map units with no 2023 value):")
print(map_unmatched.to_string(index=False))
# anti-join 2: data with value but no map unit
map_codes = set(world[best_key].astype(str))
data_unmatched = v2023[(v2023["remit_pct_gdp"].notna()) & (~v2023["code"].isin(map_codes))]
print(f"\nAnti-join 2 (2023 values with no map unit on {best_key}): {len(data_unmatched)}")
print(data_unmatched.to_string(index=False))

# recover Kosovo: recode ISO_A3_EH -99 -> XKX for Kosovo
world2 = world.copy()
world2.loc[world2["ADMIN"] == "Kosovo", "ISO_A3_EH"] = "XKX"
j2 = world2.merge(v2023, left_on="ISO_A3_EH", right_on="code", how="left")
print(f"\nAfter recoding Kosovo ISO_A3_EH to XKX: {j2['remit_pct_gdp'].notna().sum()} of {len(world2)} map units have a value")

# Q1.4 focus country
print("\n=== Q1.4 ===")
focus_code = "KNA"
focus = v2023[v2023["code"] == focus_code]
print(focus.to_string(index=False))
on_map = world2[world2["ISO_A3_EH"] == focus_code]
print(f"KNA on map after join: {len(on_map)} (Natural Earth 110m has no separate St. Kitts and Nevis polygon)")

# Q1.5 map 2023
print("\n=== Q1.5 map ===")
w = world2.merge(v2023[["code", "remit_pct_gdp"]], left_on="ISO_A3_EH", right_on="code", how="left")
w = w[w["CONTINENT"] != "Antarctica"].copy()
w_ee = w.to_crs(epsg=8857)

fig, ax = plt.subplots(1, 1, figsize=(13, 6.5))
w_ee.plot(column="remit_pct_gdp", ax=ax, cmap="YlGnBu", legend=True,
          legend_kwds={"label": "Personal remittances received (% of GDP)", "shrink": 0.6},
          missing_kwds={"color": "#d9d9d9", "edgecolor": "#999999", "hatch": "///"})
ax.set_title("Personal remittances received (% of GDP), 2023\nSource: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS); Natural Earth boundaries", fontsize=11)
ax.set_axis_off()
ax.annotate("Projection: Equal Earth (EPSG:8857)", xy=(0.01, 0.02), xycoords="axes fraction", fontsize=8, color="#333333")
ax.annotate("No data shown in gray (hatched)", xy=(0.01, 0.06), xycoords="axes fraction", fontsize=8, color="#333333")
plt.tight_layout()
plt.savefig(os.path.join(OUT, "q1_remittances_2023_equal_earth.svg"), format="svg")
plt.close()
print("saved q1_remittances_2023_equal_earth.svg")

# Q2
print("\n=== Q2 ===")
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
print(table.to_string())
print(f"\nAfrica WebMercator={table.loc['Africa','Web Mercator (EPSG:3857)']} EqualEarth={table.loc['Africa','Equal Earth (EPSG:8857)']}")
print(f"Europe WebMercator={table.loc['Europe','Web Mercator (EPSG:3857)']} EqualEarth={table.loc['Europe','Equal Earth (EPSG:8857)']}")

# Q2 map side by side
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
for ax, (epsg, pname) in zip(axes, [(8857, "Equal Earth (EPSG:8857)"), (3857, "Web Mercator (EPSG:3857)")]):
    ww = w.to_crs(epsg)
    ww.plot(column="remit_pct_gdp", ax=ax, cmap="YlGnBu", legend=False,
            missing_kwds={"color": "#d9d9d9", "edgecolor": "#999999", "hatch": "///"},
            vmin=w_ee["remit_pct_gdp"].min(), vmax=w_ee["remit_pct_gdp"].max())
    ax.set_title(pname, fontsize=10)
    ax.set_axis_off()
    ax.annotate(f"Projection: {pname}", xy=(0.01, 0.02), xycoords="axes fraction", fontsize=7)
sm = plt.cm.ScalarMappable(cmap="YlGnBu", norm=plt.Normalize(vmin=w_ee["remit_pct_gdp"].min(), vmax=w_ee["remit_pct_gdp"].max()))
sm._A = []
cbar = fig.colorbar(sm, ax=axes, orientation="horizontal", fraction=0.05, pad=0.08, shrink=0.6)
cbar.set_label("Personal remittances received (% of GDP)")
fig.suptitle("Personal remittances received (% of GDP), 2023 — projection comparison\nSource: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS); Natural Earth boundaries. No data in gray.", fontsize=11)
plt.tight_layout(rect=[0, 0.05, 1, 0.95])
plt.savefig(os.path.join(OUT, "q2_projection_comparison.svg"), format="svg")
plt.close()
print("saved q2_projection_comparison.svg")

# Q3 change
print("\n=== Q3 ===")
v2013 = countries_only[countries_only["year"] == 2013][["Country Code", "remit_pct_gdp"]].rename(
    columns={"Country Code": "code", "remit_pct_gdp": "r2013"})
v23 = v2023.rename(columns={"remit_pct_gdp": "r2023"})
chg = v23.merge(v2013, on="code", how="inner")
chg = chg[chg["r2013"].notna() & chg["r2023"].notna()].copy()
chg["change_pp"] = chg["r2023"] - chg["r2013"]
print(f"Countries with both 2013 and 2023: {len(chg)}")

jchg = world2.merge(chg[["code", "change_pp", "r2013", "r2023", "TableName"]], left_on="ISO_A3_EH", right_on="code", how="left")
jchg_na = jchg[jchg["CONTINENT"] != "Antarctica"]
n_map_change = jchg_na["change_pp"].notna().sum()
n_fall = (jchg_na["change_pp"] < 0).sum()
print(f"Map units with a change: {n_map_change}")
print(f"Map units showing a fall: {n_fall}")
mx = chg.loc[chg["change_pp"].idxmax()]
mn = chg.loc[chg["change_pp"].idxmin()]
print(f"Largest rise: {mx['TableName']} ({mx['code']}) {mx['change_pp']:.4f} pp (2013={mx['r2013']:.4f}, 2023={mx['r2023']:.4f})")
print(f"Largest fall: {mn['TableName']} ({mn['code']}) {mn['change_pp']:.4f} pp (2013={mn['r2013']:.4f}, 2023={mn['r2023']:.4f})")
kna = chg[chg["code"] == "KNA"]
if len(kna):
    r = kna.iloc[0]
    print(f"Focus KNA: change={r['change_pp']:.4f} pp (2013={r['r2013']:.4f}, 2023={r['r2023']:.4f})")
else:
    print("Focus KNA: no change can be computed")

# map change
jchg_ee = jchg_na.to_crs(epsg=8857)
maxabs = max(abs(jchg_ee["change_pp"].min(skipna=True)), abs(jchg_ee["change_pp"].max(skipna=True)))
norm = TwoSlopeNorm(vmin=-maxabs, vcenter=0, vmax=maxabs)
fig, ax = plt.subplots(1, 1, figsize=(13, 6.5))
jchg_ee.plot(column="change_pp", ax=ax, cmap="RdBu_r", norm=norm, legend=True,
             legend_kwds={"label": "Change in remittances (percentage points of GDP), 2023 minus 2013", "shrink": 0.6},
             missing_kwds={"color": "#d9d9d9", "edgecolor": "#999999", "hatch": "///"})
ax.set_title("Change in personal remittances received (pp of GDP), 2023 minus 2013\nSource: World Bank WDI (BX.TRF.PWKR.DT.GD.ZS); Natural Earth boundaries", fontsize=11)
ax.set_axis_off()
ax.annotate("Projection: Equal Earth (EPSG:8857). No data in gray. Diverging scale centered at 0, symmetric limits.", xy=(0.01, 0.02), xycoords="axes fraction", fontsize=7, color="#333333")
plt.tight_layout()
plt.savefig(os.path.join(OUT, "q3_remittances_change_2013_2023.svg"), format="svg")
plt.close()
print("saved q3_remittances_change_2013_2023.svg")

# Save key numbers
with open(os.path.join(OUT, "..", "code", "a3_numbers.txt"), "w", encoding="utf-8") as f:
    f.write("A3 numbers\n")
    f.write(f"Economies remaining: {n_econ}\n")
    f.write(f"2023 with value: {n_2023_nonmiss}, missing: {n_2023_miss}\n")
    f.write(f"ISO_A3 matched: {world.merge(v2023,left_on='ISO_A3',right_on='code',how='left')['remit_pct_gdp'].notna().sum()}/177\n")
    f.write(f"ISO_A3_EH matched: {world.merge(v2023,left_on='ISO_A3_EH',right_on='code',how='left')['remit_pct_gdp'].notna().sum()}/177\n")
    f.write(f"ADM0_A3 matched: {world.merge(v2023,left_on='ADM0_A3',right_on='code',how='left')['remit_pct_gdp'].notna().sum()}/177\n")
    f.write(f"After Kosovo recode (ISO_A3_EH): {j2['remit_pct_gdp'].notna().sum()}/177\n")
    f.write(f"Focus KNA 2023: {focus.iloc[0]['remit_pct_gdp'] if len(focus) else 'NA'}; on map: {len(on_map)}\n")
    f.write("Area table:\n"+table.to_string()+"\n")
    f.write(f"Change both years: {len(chg)}; map units with change: {n_map_change}; falls: {n_fall}\n")
    f.write(f"Largest rise: {mx['TableName']} ({mx['code']}) {mx['change_pp']}\n")
    f.write(f"Largest fall: {mn['TableName']} ({mn['code']}) {mn['change_pp']}\n")
    f.write(f"KNA change: {kna.iloc[0]['change_pp'] if len(kna) else 'NA'}\n")
print("saved numbers")
