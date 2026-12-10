"""
Prepare DOSM wholesale & retail trade data for the Power BI dashboard.

Input : data/raw/iowrt_3d.csv  (DOSM, Index of Wholesale & Retail Trade by 3-digit MSIC group,
                                https://open.dosm.gov.my/data-catalogue/iowrt_3d, CC BY 4.0)
Output: data/powerbi/fact_trade.csv, dim_group.csv, dim_date.csv
        images/preview_*.png (charts used to check the figures before building in Power BI)

Run:  python scripts/prepare_powerbi_data.py
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT, IMG = ROOT / "data" / "raw" / "iowrt_3d.csv", ROOT / "data" / "powerbi", ROOT / "images"
OUT.mkdir(parents=True, exist_ok=True); IMG.mkdir(exist_ok=True)

raw = pd.read_csv(RAW, parse_dates=["date"])

# ---------- checks ----------
assert set(raw["series"]) == {"abs", "growth_yoy", "growth_mom"}, "unexpected series values"
abs_ = raw[raw["series"] == "abs"].copy()
assert not abs_.duplicated(["date", "group"]).any(), "duplicate date/group rows"
assert abs_[["sales", "volume"]].notna().all().all(), "missing values"
months = abs_.groupby("group")["date"].nunique()
assert months.nunique() == 1, "groups cover different numbers of months"

# check: year-on-year growth calculated from 'abs' matches DOSM's own growth_yoy series
s = abs_.pivot(index="date", columns="group", values="sales")
calc = (s / s.shift(12) - 1) * 100
dosm = raw[raw["series"] == "growth_yoy"].pivot(index="date", columns="group", values="sales")
max_diff = (calc.loc[dosm.index] - dosm).abs().max().max()
assert max_diff < 0.01, f"YoY check failed (max diff {max_diff})"

# ---------- fact table ----------
fact = abs_.rename(columns={"sales": "sales_rm_mil", "volume": "volume_index"})[
    ["date", "group", "sales_rm_mil", "volume_index"]].sort_values(["date", "group"])
fact.to_csv(OUT / "fact_trade.csv", index=False, date_format="%Y-%m-%d")

# ---------- group dimension (MSIC 2008, 3-digit) ----------
groups = [
    (451, "Sale of motor vehicles", "Motor vehicles", "Motor vehicles"),
    (452, "Maintenance and repair of motor vehicles", "Vehicle repair", "Motor vehicles"),
    (453, "Sale of motor vehicle parts and accessories", "Vehicle parts", "Motor vehicles"),
    (454, "Sale, maintenance and repair of motorcycles and related parts", "Motorcycles", "Motor vehicles"),
    (461, "Wholesale on a fee or contract basis", "Wholesale on fee/contract", "Wholesale"),
    (462, "Wholesale of agricultural raw materials and live animals", "Agricultural wholesale", "Wholesale"),
    (463, "Wholesale of food, beverages and tobacco", "Food wholesale", "Wholesale"),
    (464, "Wholesale of household goods", "Household goods wholesale", "Wholesale"),
    (465, "Wholesale of machinery, equipment and supplies", "Machinery wholesale", "Wholesale"),
    (466, "Other specialised wholesale", "Other specialised wholesale", "Wholesale"),
    (469, "Non-specialised wholesale trade", "Non-specialised wholesale", "Wholesale"),
    (471, "Retail sale in non-specialised stores", "Department & general stores", "Retail"),
    (472, "Retail sale of food, beverages and tobacco in specialised stores", "Food & beverage stores", "Retail"),
    (473, "Retail sale of automotive fuel in specialised stores", "Fuel stations", "Retail"),
    (474, "Retail sale of information and communications equipment in specialised stores", "ICT equipment stores", "Retail"),
    (475, "Retail sale of other household equipment in specialised stores", "Household equipment stores", "Retail"),
    (476, "Retail sale of cultural and recreation goods in specialised stores", "Sports & recreation goods", "Retail"),
    (477, "Retail sale of other goods in specialised stores", "Clothing, footwear & other goods", "Retail"),
    (478, "Retail sale via stalls and markets", "Stalls & markets", "Retail"),
    (479, "Retail trade not in stores, stalls or markets", "Non-store retail (incl. online)", "Retail"),
]
dim_group = pd.DataFrame(groups, columns=["group", "group_name", "short_name", "sector"])
dim_group["focus"] = dim_group["group"].map({476: "Sports-related", 477: "Sports-related", 479: "Online benchmark"}).fillna("Other")
assert set(dim_group["group"]) == set(fact["group"]), "group list does not match the data"
dim_group.to_csv(OUT / "dim_group.csv", index=False)

# ---------- date dimension (daily, full years, as Power BI time intelligence expects) ----------
dates = pd.date_range("2018-01-01", "2026-12-31", freq="D")
raya = {  # Hari Raya Aidilfitri, first day
    2018: "2018-06-15", 2019: "2019-06-05", 2020: "2020-05-24", 2021: "2021-05-13", 2022: "2022-05-02",
    2023: "2023-04-22", 2024: "2024-04-10", 2025: "2025-03-31", 2026: "2026-03-20"}
raya_months = {pd.Timestamp(v).strftime("%Y-%m") for v in raya.values()}
dim_date = pd.DataFrame({"date": dates})
dim_date["year"] = dim_date["date"].dt.year
dim_date["quarter"] = "Q" + dim_date["date"].dt.quarter.astype(str)
dim_date["month_no"] = dim_date["date"].dt.month
dim_date["month_name"] = dim_date["date"].dt.strftime("%b")
dim_date["year_month"] = dim_date["date"].dt.strftime("%Y-%m")
dim_date["year_month_sort"] = dim_date["year"] * 100 + dim_date["month_no"]
dim_date["is_raya_month"] = dim_date["year_month"].isin(raya_months).map({True: "Yes", False: "No"})
dim_date.to_csv(OUT / "dim_date.csv", index=False, date_format="%Y-%m-%d")

# ---------- check values for the build guide ----------
f = fact.merge(dim_group, on="group")
r = f[f["sector"] == "Retail"].assign(year=lambda d: d["date"].dt.year, m=lambda d: d["date"].dt.month)
ytd = r[r["m"] <= 9].groupby("year")["sales_rm_mil"].sum()
yr = r.pivot_table(index="year", columns="group", values="sales_rm_mil", aggfunc="sum")
share25 = (yr.loc[2025] / yr.loc[2025].sum() * 100).round(1)
print("CHECK VALUES")
print(f"Retail sales Jan-Sep 2026: RM{ytd[2026]:,.0f} mil; YTD YoY: {100*(ytd[2026]/ytd[2025]-1):.1f}%")
for g in (476, 477, 479):
    gy = r[(r.group == g) & (r.m <= 9)].groupby("year")["sales_rm_mil"].sum()
    print(f"  {g}: YTD 2026 RM{gy[2026]:,.0f} mil, YTD YoY {100*(gy[2026]/gy[2025]-1):.1f}%, "
          f"share of retail 2025 {share25[g]}%, sales 2025 vs 2019 {100*(yr.loc[2025,g]/yr.loc[2019,g]-1):+.1f}%")
print(f"  All retail: 2025 vs 2019 {100*(yr.loc[2025].sum()/yr.loc[2019].sum()-1):+.1f}%")
print(f"YoY check vs DOSM growth_yoy: max difference {max_diff:.4f} points")

# ---------- preview charts ----------
BLUE, ORANGE, AQUA, GREY, MUTED = "#257de0", "#f47230", "#00b894", "#8c8c8c", "#666666"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#eeeeee", "axes.axisbelow": True, "font.size": 10,
                     "axes.titleweight": "bold", "axes.labelcolor": MUTED, "axes.edgecolor": "#bbbbbb"})
annual = r.groupby(["year", "group"])["sales_rm_mil"].sum().unstack()
annual = annual.loc[2018:2025]
idx = annual[[476, 477, 479]].div(annual.loc[2019, [476, 477, 479]]) * 100
idx["all"] = annual.sum(axis=1) / annual.loc[2019].sum() * 100
fig, ax = plt.subplots(figsize=(8, 3.8))
for col, c, lbl in [("all", GREY, "All retail"), (479, AQUA, "Non-store retail (incl. online)"),
                    (477, ORANGE, "Clothing, footwear & other goods"), (476, BLUE, "Sports & recreation goods")]:
    ax.plot(idx.index, idx[col], color=c, lw=2, marker="o", ms=4)
    ax.annotate(f"{lbl} ({idx[col].iloc[-1]:.0f})", (idx.index[-1], idx[col].iloc[-1]),
                xytext=(6, 0), textcoords="offset points", va="center", fontsize=8, color=MUTED)
ax.axhline(100, color="#bbbbbb", lw=1)
ax.set_title("Annual retail sales value, indexed (2019 = 100)", loc="left")
ax.set_xlim(2017.7, 2028.4); ax.set_xticks(range(2018, 2026))
fig.text(0.99, 0.01, "Source: DOSM, iowrt_3d (CC BY 4.0)", ha="right", fontsize=7, color=MUTED)
fig.tight_layout(); fig.savefig(IMG / "preview_growth_index.png", dpi=150)

sh = (annual.div(annual.sum(axis=1), axis=0) * 100)[[476, 477, 479]]
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.plot(sh.index, sh[476], color=BLUE, lw=2, marker="o", ms=4)
for y in (2018, 2025):
    ax.annotate(f"{sh.loc[y, 476]:.1f}%", (y, sh.loc[y, 476]), xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=8, color=MUTED)
ax.set_ylim(0, 7); ax.set_title("Sports & recreation goods: share of all retail sales (%)", loc="left")
fig.text(0.99, 0.01, "Source: DOSM, iowrt_3d (CC BY 4.0)", ha="right", fontsize=7, color=MUTED)
fig.tight_layout(); fig.savefig(IMG / "preview_sports_share.png", dpi=150)
print("Saved Power BI tables to", OUT)
