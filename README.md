# Sales Data Analysis Using Python

**Internship:** Codomax Internship — Week 2  
**Author:** A. Nivas Ahamed

## Project overview

This project combines three monthly sample sales CSV files, cleans and validates
the data, calculates sales metrics, and creates summary tables, charts, and a
plain-text business report. The included datasets are illustrative examples and
do not represent real business transactions. Each monthly CSV contains 50
generated transactions plus clearly explained missing-value and duplicate
examples; generation is reproducible with a fixed random seed.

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
- Recreates all three sample datasets using `scripts/generate_sample_data.py`
  with the default seed `2026`.
- Normalizes column names, reports missing cells, labels missing products/cities
  as `Unknown`, and excludes duplicate or unusable transactions.
- Validates dates, positive whole-number quantities, and positive prices.
- Calculates revenue as `quantity × price` and summarizes monthly, product, and
  city performance.
- Reports total revenue, cleaned transaction count (used as orders because the
  sample data has no order ID), average order value, and leading product/city.
- Creates five PNG charts and CSV/text reports in `output/`.
- Provides reusable analysis and chart functions, covered by Python's built-in
  `unittest` framework.

## Folder structure

```text
Sales-Data-Analysis/
├── data/
│   ├── sales_january.csv
│   ├── sales_february.csv
│   └── sales_march.csv
├── output/                         # Generated reports and charts
├── scripts/
│   └── generate_sample_data.py     # Seeded sample-data generator
├── tests/
│   └── test_sales_analysis.py      # Automated unit and integration tests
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
needed and writes the generated files listed below. The generator below
recreates the CSVs with the same seed; its monthly quantity ranges and price
factors produce different sales patterns:

```powershell
python scripts/generate_sample_data.py
```

Run the automated test suite from the project root:

```powershell
python -m unittest discover -s tests -v
```

## Sample output descriptions

CSV reports:

- `cleaned_sales_data.csv` — validated transactions and calculated sales.
- `monthly_sales.csv` — revenue, units, and transaction count by month.
- `product_sales.csv` — units, revenue, and transaction count by product.
- `product_revenue.csv` — revenue by product.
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
includes total revenue, transaction count, and average order value. Missing
product/city labels are kept as `Unknown`; rows with missing quantity or price
are counted and excluded. These values are calculated at execution time from
the included sample data; no results are claimed in advance.

## Conclusion

This project provides a reproducible beginner-friendly workflow for turning
monthly sales CSV files into cleaned data, metrics, and visual reports. Replace
the sample CSVs with consistently structured sales data to analyze another
period.
