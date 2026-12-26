"""Load, clean, analyze, and report on monthly sales data."""

import glob
import os
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"
REQUIRED_COLUMNS = ["order_date", "product", "quantity", "price", "city"]
CHART_FILENAMES = {
    "monthly": "monthly_sales_trend.png",
    "products": "top_10_selling_products.png",
    "cities": "city_wise_sales.png",
    "revenue": "product_wise_revenue.png",
    "distribution": "sales_distribution.png",
}


def _require_columns(data, required_columns, function_name):
    """Raise a readable error when an analysis input is missing columns."""
    missing_columns = sorted(set(required_columns) - set(data.columns))
    if missing_columns:
        raise ValueError(
            f"{function_name} requires columns: {', '.join(missing_columns)}"
        )


def _require_rows(data, function_name):
    if data.empty:
        raise ValueError(f"{function_name} requires at least one sales row.")


def load_sales_data(csv_file):
    """Read one CSV and normalize its column names."""
    csv_file = os.fspath(csv_file)
    if not os.path.isfile(csv_file):
        raise FileNotFoundError(f"Sales CSV file not found: {csv_file}")

    sales = pd.read_csv(csv_file)
    sales.columns = (
        sales.columns.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(r"\s+", "_", regex=True)
    )
    if sales.columns.duplicated().any():
        raise ValueError(f"CSV contains duplicate column names: {csv_file}")

    missing_columns = sorted(set(REQUIRED_COLUMNS) - set(sales.columns))
    if missing_columns:
        raise ValueError(
            f"{os.path.basename(csv_file)} is missing required columns: "
            f"{', '.join(missing_columns)}"
        )
    return sales[REQUIRED_COLUMNS]


def combine_csv_files(data_dir=DATA_DIR):
    """Load and concatenate every CSV file in a data directory."""
    data_dir = os.fspath(data_dir)
    csv_files = sorted(glob.glob(os.path.join(data_dir, "*.csv")))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files were found in {data_dir}")

    frames = [load_sales_data(csv_file) for csv_file in csv_files]
    return pd.concat(frames, ignore_index=True), csv_files


def clean_sales_data(sales):
    """Remove duplicates and invalid transactions, labeling missing categories."""
    _require_columns(sales, REQUIRED_COLUMNS, "clean_sales_data")
    sales = sales[REQUIRED_COLUMNS].copy()
    raw_rows = len(sales)
    missing_before = int(sales.isna().sum().sum())

    sales = sales.drop_duplicates().copy()
    duplicates_removed = raw_rows - len(sales)
    sales["order_date"] = pd.to_datetime(sales["order_date"], errors="coerce")
    sales["quantity"] = pd.to_numeric(sales["quantity"], errors="coerce")
    sales["price"] = pd.to_numeric(sales["price"], errors="coerce")

    for column in ("product", "city"):
        sales[column] = sales[column].fillna("Unknown").astype(str).str.strip()
        sales[column] = sales[column].replace("", "Unknown")

    valid_rows = (
        sales["order_date"].notna()
        & sales["quantity"].notna()
        & sales["price"].notna()
        & np.isfinite(sales["quantity"])
        & np.isfinite(sales["price"])
        & (sales["quantity"] > 0)
        & (sales["quantity"] % 1 == 0)
        & (sales["price"] > 0)
    )
    invalid_rows_removed = int((~valid_rows).sum())
    sales = sales.loc[valid_rows].copy()
    if sales.empty:
        raise ValueError("No valid sales rows remain after cleaning.")

    sales["quantity"] = sales["quantity"].astype(int)
    sales["month"] = sales["order_date"].dt.to_period("M").astype(str)
    cleaning_stats = {
        "raw_rows": raw_rows,
        "missing_cells_before_cleaning": missing_before,
        "duplicates_removed": duplicates_removed,
        "invalid_rows_removed": invalid_rows_removed,
        "cleaned_rows": len(sales),
        "unknown_products": int((sales["product"] == "Unknown").sum()),
        "unknown_cities": int((sales["city"] == "Unknown").sum()),
    }
    return sales, cleaning_stats


def calculate_total_sales(sales):
    """Return a copy of sales with revenue calculated as quantity times price."""
    _require_columns(sales, ["quantity", "price"], "calculate_total_sales")
    _require_rows(sales, "calculate_total_sales")
    result = sales.copy()
    result["quantity"] = pd.to_numeric(result["quantity"], errors="coerce")
    result["price"] = pd.to_numeric(result["price"], errors="coerce")
    valid_values = (
        result["quantity"].notna()
        & result["price"].notna()
        & np.isfinite(result["quantity"])
        & np.isfinite(result["price"])
        & (result["quantity"] > 0)
        & (result["quantity"] % 1 == 0)
        & (result["price"] > 0)
    )
    if not valid_values.all():
        raise ValueError("Quantity and price must be finite positive numbers.")
    result["sales"] = np.round(result["quantity"] * result["price"], 2)
    return result


def analyze_monthly_sales(sales):
    """Summarize revenue, units, and transaction count for each month."""
    _require_columns(sales, ["order_date", "quantity", "sales"], "analyze_monthly_sales")
    _require_rows(sales, "analyze_monthly_sales")
    result = sales.copy()
    result["order_date"] = pd.to_datetime(result["order_date"], errors="coerce")
    if result["order_date"].isna().any():
        raise ValueError("Monthly analysis requires valid order dates.")
    result["month"] = result["order_date"].dt.to_period("M").astype(str)
    return (
        result.groupby("month", as_index=False)
        .agg(
            sales=("sales", "sum"),
            quantity=("quantity", "sum"),
            orders=("sales", "size"),
        )
        .sort_values("month")
        .reset_index(drop=True)
    )


def analyze_top_products(sales, limit=10):
    """Rank products by units sold and return up to ``limit`` products."""
    _require_columns(sales, ["product", "quantity", "sales"], "analyze_top_products")
    _require_rows(sales, "analyze_top_products")
    if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
        raise ValueError("Product limit must be a positive integer.")
    product_totals = sales.groupby("product", as_index=False).agg(
        quantity=("quantity", "sum"),
        sales=("sales", "sum"),
        orders=("sales", "size"),
    )
    return (
        product_totals.sort_values(
            ["quantity", "product"], ascending=[False, True]
        )
        .head(limit)
        .reset_index(drop=True)
    )


def analyze_product_revenue(sales):
    """Summarize total revenue for each product."""
    _require_columns(sales, ["product", "sales"], "analyze_product_revenue")
    _require_rows(sales, "analyze_product_revenue")
    return (
        sales.groupby("product", as_index=False)
        .agg(sales=("sales", "sum"))
        .sort_values(["sales", "product"], ascending=[False, True])
        .reset_index(drop=True)
    )


def analyze_city_sales(sales):
    """Summarize revenue, units, and transaction count for each city."""
    _require_columns(sales, ["city", "quantity", "sales"], "analyze_city_sales")
    _require_rows(sales, "analyze_city_sales")
    return (
        sales.groupby("city", as_index=False)
        .agg(
            sales=("sales", "sum"),
            quantity=("quantity", "sum"),
            orders=("sales", "size"),
        )
        .sort_values(["sales", "city"], ascending=[False, True])
        .reset_index(drop=True)
    )


def calculate_business_insights(
    sales, monthly_sales, top_products, product_revenue, city_sales
):
    """Calculate headline revenue, order, product, city, and month findings."""
    _require_rows(sales, "calculate_business_insights")
    _require_columns(sales, ["sales"], "calculate_business_insights")
    for table, columns, name in (
        (monthly_sales, ["month", "sales"], "monthly_sales"),
        (top_products, ["product", "quantity"], "top_products"),
        (product_revenue, ["product", "sales"], "product_revenue"),
        (city_sales, ["city", "sales"], "city_sales"),
    ):
        _require_columns(table, columns, "calculate_business_insights")
        _require_rows(table, name)

    total_revenue = round(float(sales["sales"].sum()), 2)
    total_orders = len(sales)
    return {
        "total_revenue": total_revenue,
        "total_orders": total_orders,
        "average_order_value": round(total_revenue / total_orders, 2),
        "best_selling_product": top_products.iloc[0]["product"],
        "highest_revenue_product": product_revenue.iloc[0]["product"],
        "top_performing_city": city_sales.iloc[0]["city"],
        "highest_revenue_month": monthly_sales.loc[
            monthly_sales["sales"].idxmax(), "month"
        ],
    }


def _chart_output_path(output_dir, filename):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / filename


def generate_monthly_chart(monthly_sales, output_dir=OUTPUT_DIR):
    """Save and return the monthly revenue trend chart path."""
    _require_columns(monthly_sales, ["month", "sales"], "generate_monthly_chart")
    _require_rows(monthly_sales, "generate_monthly_chart")
    output_path = _chart_output_path(output_dir, CHART_FILENAMES["monthly"])
    figure, axis = plt.subplots(figsize=(9, 5))
    try:
        axis.plot(
            monthly_sales["month"],
            monthly_sales["sales"],
            marker="o",
            linewidth=2,
            color="#2471A3",
            label="Revenue",
        )
        axis.set_title("Monthly Sales Trend")
        axis.set_xlabel("Month")
        axis.set_ylabel("Revenue (INR)")
        axis.grid(axis="y", linestyle="--", alpha=0.4)
        axis.legend()
        figure.tight_layout()
        figure.savefig(output_path, dpi=160)
    finally:
        plt.close(figure)
    return str(output_path)


def generate_product_chart(top_products, output_dir=OUTPUT_DIR):
    """Save and return a bar chart of the top products by units sold."""
    _require_columns(top_products, ["product", "quantity"], "generate_product_chart")
    _require_rows(top_products, "generate_product_chart")
    output_path = _chart_output_path(output_dir, CHART_FILENAMES["products"])
    products = top_products.nlargest(10, "quantity").sort_values("quantity")
    figure, axis = plt.subplots(figsize=(9, 6))
    try:
        axis.barh(products["product"], products["quantity"], color="#2E86C1")
        axis.set_title("Top 10 Selling Products by Quantity")
        axis.set_xlabel("Units Sold")
        axis.set_ylabel("Product")
        figure.tight_layout()
        figure.savefig(output_path, dpi=160)
    finally:
        plt.close(figure)
    return str(output_path)


def generate_city_chart(city_sales, output_dir=OUTPUT_DIR):
    """Save and return a bar chart of revenue by city."""
    _require_columns(city_sales, ["city", "sales"], "generate_city_chart")
    _require_rows(city_sales, "generate_city_chart")
    output_path = _chart_output_path(output_dir, CHART_FILENAMES["cities"])
    figure, axis = plt.subplots(figsize=(9, 5))
    try:
        axis.bar(city_sales["city"], city_sales["sales"], color="#17A589")
        axis.set_title("City-wise Sales Revenue")
        axis.set_xlabel("City")
        axis.set_ylabel("Revenue (INR)")
        axis.tick_params(axis="x", rotation=25)
        figure.tight_layout()
        figure.savefig(output_path, dpi=160)
    finally:
        plt.close(figure)
    return str(output_path)


def generate_revenue_chart(product_revenue, output_dir=OUTPUT_DIR):
    """Save and return a bar chart of revenue by product."""
    _require_columns(product_revenue, ["product", "sales"], "generate_revenue_chart")
    _require_rows(product_revenue, "generate_revenue_chart")
    output_path = _chart_output_path(output_dir, CHART_FILENAMES["revenue"])
    products = product_revenue.nlargest(10, "sales").sort_values("sales")
    figure, axis = plt.subplots(figsize=(9, 6))
    try:
        axis.barh(products["product"], products["sales"], color="#AF7AC5")
        axis.set_title("Product-wise Revenue (Top 10)")
        axis.set_xlabel("Revenue (INR)")
        axis.set_ylabel("Product")
        figure.tight_layout()
        figure.savefig(output_path, dpi=160)
    finally:
        plt.close(figure)
    return str(output_path)


def generate_sales_distribution_chart(city_sales, output_dir=OUTPUT_DIR):
    """Save and return a pie chart of revenue distribution across cities."""
    _require_columns(
        city_sales, ["city", "sales"], "generate_sales_distribution_chart"
    )
    _require_rows(city_sales, "generate_sales_distribution_chart")
    if (city_sales["sales"] < 0).any() or city_sales["sales"].sum() <= 0:
        raise ValueError("Sales distribution requires positive total revenue.")
    output_path = _chart_output_path(output_dir, CHART_FILENAMES["distribution"])
    figure, axis = plt.subplots(figsize=(8, 7))
    try:
        axis.pie(
            city_sales["sales"],
            labels=city_sales["city"],
            autopct="%1.1f%%",
            startangle=90,
            counterclock=False,
        )
        axis.set_title("Sales Revenue Distribution by City")
        axis.axis("equal")
        figure.tight_layout()
        figure.savefig(output_path, dpi=160)
    finally:
        plt.close(figure)
    return str(output_path)


def save_analysis_reports(
    sales,
    monthly_sales,
    top_products,
    product_revenue,
    city_sales,
    business_insights,
    cleaning_stats,
    output_dir=OUTPUT_DIR,
):
    """Save analysis tables and the human-readable findings report."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    sales_to_save = sales.copy()
    sales_to_save["order_date"] = pd.to_datetime(
        sales_to_save["order_date"]
    ).dt.strftime("%Y-%m-%d")
    reports = {
        "cleaned_sales_data.csv": sales_to_save,
        "monthly_sales.csv": monthly_sales,
        "product_sales.csv": top_products,
        "product_revenue.csv": product_revenue,
        "city_sales.csv": city_sales,
        "business_summary.csv": pd.DataFrame(
            [
                {"metric": key, "value": value}
                for key, value in business_insights.items()
            ]
            + [
                {"metric": key, "value": value}
                for key, value in cleaning_stats.items()
            ]
        ),
    }
    report_paths = []
    for filename, report in reports.items():
        report_path = output_dir / filename
        report.to_csv(report_path, index=False)
        report_paths.append(str(report_path))

    report_lines = [
        "SALES DATA ANALYSIS REPORT",
        "=" * 28,
        "",
        "Data cleaning",
        f"Rows loaded: {cleaning_stats['raw_rows']}",
        "Missing cells identified: "
        f"{cleaning_stats['missing_cells_before_cleaning']}",
        f"Duplicate rows removed: {cleaning_stats['duplicates_removed']}",
        f"Invalid rows removed: {cleaning_stats['invalid_rows_removed']}",
        f"Valid rows analyzed: {cleaning_stats['cleaned_rows']}",
        f"Missing product labels retained as Unknown: "
        f"{cleaning_stats['unknown_products']}",
        f"Missing city labels retained as Unknown: "
        f"{cleaning_stats['unknown_cities']}",
        "",
        "Business findings",
        f"Total revenue: INR {business_insights['total_revenue']:,.2f}",
        f"Total orders (cleaned transaction rows): "
        f"{business_insights['total_orders']:,}",
        f"Average order value: "
        f"INR {business_insights['average_order_value']:,.2f}",
        f"Best-selling product by units: "
        f"{business_insights['best_selling_product']}",
        f"Highest-revenue product: "
        f"{business_insights['highest_revenue_product']}",
        f"Top-performing city by revenue: "
        f"{business_insights['top_performing_city']}",
        f"Highest-revenue month: "
        f"{business_insights['highest_revenue_month']}",
        "",
        "Results use illustrative, seeded sample data and are not real business "
        "results.",
    ]
    text_report_path = output_dir / "sales_report.txt"
    text_report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    report_paths.append(str(text_report_path))
    return report_paths


def main(data_dir=DATA_DIR, output_dir=OUTPUT_DIR):
    """Run the complete sales-analysis workflow and return its results."""
    raw_sales, csv_files = combine_csv_files(data_dir)
    cleaned_sales, cleaning_stats = clean_sales_data(raw_sales)
    sales = calculate_total_sales(cleaned_sales)
    monthly_sales = analyze_monthly_sales(sales)
    top_products = analyze_top_products(sales)
    product_revenue = analyze_product_revenue(sales)
    city_sales = analyze_city_sales(sales)
    business_insights = calculate_business_insights(
        sales, monthly_sales, top_products, product_revenue, city_sales
    )

    report_paths = save_analysis_reports(
        sales,
        monthly_sales,
        top_products,
        product_revenue,
        city_sales,
        business_insights,
        cleaning_stats,
        output_dir,
    )
    chart_paths = [
        generate_monthly_chart(monthly_sales, output_dir),
        generate_product_chart(top_products, output_dir),
        generate_city_chart(city_sales, output_dir),
        generate_revenue_chart(product_revenue, output_dir),
        generate_sales_distribution_chart(city_sales, output_dir),
    ]

    print(
        f"Imported {len(csv_files)} CSV files: "
        + ", ".join(os.path.basename(path) for path in csv_files)
    )
    print(
        f"Combined {cleaning_stats['raw_rows']} rows; removed "
        f"{cleaning_stats['duplicates_removed']} duplicates and "
        f"{cleaning_stats['invalid_rows_removed']} invalid rows; retained "
        f"{cleaning_stats['cleaned_rows']} rows."
    )
    print(f"Total revenue: INR {business_insights['total_revenue']:,.2f}")
    print(
        f"Best-selling product: {business_insights['best_selling_product']}; "
        f"top-performing city: {business_insights['top_performing_city']}"
    )
    print(f"Reports and charts saved in: {output_dir}")
    return {
        "csv_files": csv_files,
        "sales": sales,
        "cleaning_stats": cleaning_stats,
        "monthly_sales": monthly_sales,
        "top_products": top_products,
        "product_revenue": product_revenue,
        "city_sales": city_sales,
        "business_insights": business_insights,
        "report_paths": report_paths,
        "chart_paths": chart_paths,
    }


if __name__ == "__main__":
    main()
