# Sales Data Analysis Using Python

**Internship:** Codomax Internship — Week 2  
**Author:** A. Nivas Ahamed

## Project overview

This project combines three monthly sample sales CSV files, cleans and validates
the data, calculates sales metrics, and creates summary tables, charts, and a
plain-text business report. The included datasets are illustrative examples and
do not represent real business transactions.

## Objectives

- Practice importing and combining multiple CSV files with Pandas.
- Demonstrate missing-value handling, duplicate removal, and data validation.
- Analyze revenue, product sales, monthly performance, and city performance.
- Export reusable reports and visualizations for business review.

## Technologies used

- Python
- Pandas
- NumPy
- Matplotlib
- Python standard library (`os`, `glob`)

## Project features

- Automatically discovers CSV files in `data/` and combines them.
- Normalizes column names, reports missing cells, labels missing products/cities
  as `Unknown`, and excludes duplicate or unusable transactions.
- Validates dates, positive whole-number quantities, and positive prices.
- Calculates revenue as `quantity × price` and summarizes monthly, product, and
  city performance.
- Reports total revenue, cleaned transaction count (used as orders because the
  sample data has no order ID), average order value, and leading product/city.
- Creates five PNG charts and CSV/text reports in `output/`.

## Folder structure

```text
Sales-Data-Analysis/
├── data/
│   ├── sales_january.csv
│   ├── sales_february.csv
│   └── sales_march.csv
├── output/                         # Generated reports and charts
├── sales_analysis.py
├── requirements.txt
├── README.md
├── .gitignore
└── LICENSE
```

## Installation

Python 3.10 or newer is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Execution

Run from the project root:

```powershell
python sales_analysis.py
```

The script reads every `*.csv` file in `data/`, then creates `output/` if
needed and writes the generated files listed below.

## Sample output descriptions

CSV reports:

- `cleaned_sales_data.csv` — validated transactions and calculated sales.
- `monthly_sales.csv` — revenue, units, and transaction count by month.
- `product_sales.csv` — units, revenue, and transaction count by product.
- `city_sales.csv` — revenue, units, and transaction count by city.
- `business_summary.csv` — headline metrics and data-cleaning counts.
- `sales_report.txt` — readable findings and the cleaning summary.

Charts:

- `monthly_sales_trend.png` — revenue trend by month.
- `top_10_selling_products.png` — ten leading products by units sold.
- `city_wise_sales.png` — revenue by city.
- `product_wise_revenue.png` — revenue for the ten highest-revenue products.
- `sales_distribution.png` — share of revenue by city.

## Business insights

The generated text report identifies the highest-revenue month, best-selling
product by units, highest-revenue product, and top-performing city. It also
includes total revenue, transaction count, and average order value. These values
are calculated at execution time from the included sample data; no results are
claimed in advance.

## Conclusion

This project provides a reproducible beginner-friendly workflow for turning
monthly sales CSV files into cleaned data, metrics, and visual reports. Replace
the sample CSVs with consistently structured sales data to analyze another
period.
