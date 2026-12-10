# Malaysia Retail Trade Dashboard (Power BI)

A Power BI dashboard on **official Malaysian retail data** from the Department of Statistics Malaysia (DOSM), focused on the store categories a sports retailer competes in: sports & recreation goods, and clothing & footwear.

**Data:** DOSM, *Index of Wholesale & Retail Trade by MSIC group (3-digit)*, dataset `iowrt_3d` on [OpenDOSM](https://open.dosm.gov.my/data-catalogue/iowrt_3d), January 2018 to September 2026, licensed CC BY 4.0. Monthly sales value (RM million) and volume index (2015 = 100) for 20 wholesale, retail and motor-trade groups.

<!-- Add your screenshots here after building the dashboard:
![Page 1](images/dashboard_page1.png)
![Page 2](images/dashboard_page2.png)
-->

## Key findings
- **Sports & recreation goods have grown far slower than retail overall.** Sales rose 16.5% from 2019 to 2025, against 51% for all retail, so the category's share of retail fell from 5.5% to 4.2%.
- **Clothing, footwear & other goods kept pace with the market** (+47% from 2019 to 2025) and make up 21% of retail sales.
- **2026 so far:** sports & recreation sales are up 3.4% on the same months of 2025, about half the 6.8% growth of all retail.
- **Clothing growth in 2025 came largely from prices:** sales value rose 6.0% but volume only 2.7%. Sports growth was mostly real quantity (4.6% value vs 3.8% volume).
- **Non-store retail (including online) nearly doubled since 2019 (+92%)**, though in this survey it is still only about 1% of retail sales.
- **COVID-19 hit these categories hardest:** in 2020, sports and clothing sales fell about 12% and 11%, against 5% for all retail, with the low point in April 2020 (MCO).
- **December is the peak month:** for clothing in 7 of the 8 full years, and for sports & recreation in 6 of 8.

**What this suggests for a sports retailer:** the core sports-goods market is growing slowly, so growth is more likely to come from taking market share, from clothing and footwear (where the market is growing in line with retail), and from online channels.

![Growth index](images/preview_growth_index.png)
![Sports share](images/preview_sports_share.png)
_Preview charts made in Python to check the figures before building the dashboard._

## How it was built
| Step | Where |
|---|---|
| Data checks: no duplicates or missing values; every group covers the same 105 months; calculated year-on-year growth matches DOSM's published growth figures (largest difference 0.008 percentage points) | `scripts/prepare_powerbi_data.py` |
| Star schema: `fact_trade` (monthly sales and volume) with `dim_group` (MSIC names, sector, focus flag) and a daily `dim_date` (with Hari Raya months flagged) | `data/powerbi/` |
| DAX measures: year-on-year and year-to-date growth, share of retail, a 2019 = 100 growth index, value vs. volume growth, measure-driven conditional colours | `dax/measures.dax` |
| The Power BI report (2 pages) | `retail_dashboard.pbix` |

## Run the data preparation
```
pip install pandas matplotlib
python scripts/prepare_powerbi_data.py
```
Then open `retail_dashboard.pbix` in Power BI Desktop (free). The data is saved inside the file.

## Limitations
- DOSM groups are broader than one retailer's business. Group 476 (cultural & recreation goods) also includes books, music and toys; group 477 (other goods in specialised stores) also includes pharmacies, cosmetics and jewellery. They are the closest official categories.
- Sales are in current prices, so they include inflation; the volume index shows quantity.
- Non-store retail (group 479) is DOSM's category for retail not in stores or markets; it may not capture all online shopping.

---
Muhammad Afiq Hakimi Johari · Final-year BIT (Business Intelligence & Analytics), IIUM
