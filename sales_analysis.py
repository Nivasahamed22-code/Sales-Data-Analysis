"""Clean and analyze the monthly sample sales data."""

import glob
import os

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(PROJECT_DIR, "data")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "output")
REQUIRED_COLUMNS = ["order_date", "product", "quantity", "price", "city"]


def load_sales_data():
    """Load all monthly CSV files and return their combined rows."""
    csv_files = sorted(glob.glob(os.path.join(DATA_DIR, "*.csv")))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files were found in {DATA_DIR}")

    frames = []
    for csv_file in csv_files:
        frame = pd.read_csv(csv_file)
        frame.columns = (
            frame.columns.astype(str)
            .str.strip()
            .str.lower()
            .str.replace(r"\s+", "_", regex=True)
        )
        missing_columns = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
        if missing_columns:
            raise ValueError(
                f"{os.path.basename(csv_file)} is missing required columns: "
                f"{', '.join(missing_columns)}"
            )
        frames.append(frame[REQUIRED_COLUMNS])

    return pd.concat(frames, ignore_index=True), csv_files


def clean_sales_data(sales):
    """Remove duplicate and unusable transactions and calculate revenue."""
    raw_rows = len(sales)
    missing_before = int(sales[REQUIRED_COLUMNS].isna().sum().sum())

    sales = sales.drop_duplicates().copy()
    duplicates_removed = raw_rows - len(sales)
    sales["order_date"] = pd.to_datetime(sales["order_date"], errors="coerce")
    sales["quantity"] = pd.to_numeric(sales["quantity"], errors="coerce")
    sales["price"] = pd.to_numeric(sales["price"], errors="coerce")
    sales["product"] = sales["product"].fillna("Unknown").astype(str).str.strip()
    sales["city"] = sales["city"].fillna("Unknown").astype(str).str.strip()
    sales["product"] = sales["product"].replace("", "Unknown")
    sales["city"] = sales["city"].replace("", "Unknown")

    invalid_rows = (
        sales["order_date"].isna()
        | sales["quantity"].isna()
        | sales["price"].isna()
        | (sales["quantity"] <= 0)
        | (sales["quantity"] % 1 != 0)
        | (sales["price"] <= 0)
    )
    invalid_rows_removed = int(invalid_rows.sum())
    sales = sales.loc[~invalid_rows].copy()
    if sales.empty:
        raise ValueError("No valid sales rows remain after cleaning.")

    sales["quantity"] = sales["quantity"].astype(int)
    sales["sales"] = np.round(sales["quantity"] * sales["price"], 2)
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


def create_reports(sales, monthly_sales, product_sales, city_sales, summary_rows):
    """Write the cleaned dataset and analysis tables to the output directory."""
    sales_to_save = sales.copy()
    sales_to_save["order_date"] = sales_to_save["order_date"].dt.strftime("%Y-%m-%d")
    sales_to_save.to_csv(os.path.join(OUTPUT_DIR, "cleaned_sales_data.csv"), index=False)
    monthly_sales.to_csv(os.path.join(OUTPUT_DIR, "monthly_sales.csv"), index=False)
    product_sales.to_csv(os.path.join(OUTPUT_DIR, "product_sales.csv"), index=False)
    city_sales.to_csv(os.path.join(OUTPUT_DIR, "city_sales.csv"), index=False)
    pd.DataFrame(summary_rows).to_csv(
        os.path.join(OUTPUT_DIR, "business_summary.csv"), index=False
    )


def create_charts(monthly_sales, product_sales, city_sales):
    """Generate and save all requested sales charts."""
    monthly_figure, monthly_axis = plt.subplots(figsize=(9, 5))
    monthly_axis.plot(
        monthly_sales["month"],
        monthly_sales["sales"],
        marker="o",
        linewidth=2,
        color="#2471A3",
        label="Revenue",
    )
    monthly_axis.set_title("Monthly Sales Trend")
    monthly_axis.set_xlabel("Month")
    monthly_axis.set_ylabel("Revenue (INR)")
    monthly_axis.grid(axis="y", linestyle="--", alpha=0.4)
    monthly_axis.legend()
    monthly_figure.tight_layout()
    monthly_figure.savefig(os.path.join(OUTPUT_DIR, "monthly_sales_trend.png"), dpi=160)
    plt.close(monthly_figure)

    top_products = product_sales.nlargest(10, "quantity").sort_values("quantity")
    products_figure, products_axis = plt.subplots(figsize=(9, 6))
    products_axis.barh(
        top_products["product"], top_products["quantity"], color="#2E86C1"
    )
    products_axis.set_title("Top 10 Selling Products by Quantity")
    products_axis.set_xlabel("Units Sold")
    products_axis.set_ylabel("Product")
    products_figure.tight_layout()
    products_figure.savefig(
        os.path.join(OUTPUT_DIR, "top_10_selling_products.png"), dpi=160
    )
    plt.close(products_figure)

    city_figure, city_axis = plt.subplots(figsize=(9, 5))
    city_axis.bar(city_sales["city"], city_sales["sales"], color="#17A589")
    city_axis.set_title("City-wise Sales Revenue")
    city_axis.set_xlabel("City")
    city_axis.set_ylabel("Revenue (INR)")
    city_axis.tick_params(axis="x", rotation=25)
    city_figure.tight_layout()
    city_figure.savefig(os.path.join(OUTPUT_DIR, "city_wise_sales.png"), dpi=160)
    plt.close(city_figure)

    top_revenue_products = product_sales.nlargest(10, "sales").sort_values("sales")
    revenue_figure, revenue_axis = plt.subplots(figsize=(9, 6))
    revenue_axis.barh(
        top_revenue_products["product"],
        top_revenue_products["sales"],
        color="#AF7AC5",
    )
    revenue_axis.set_title("Product-wise Revenue (Top 10)")
    revenue_axis.set_xlabel("Revenue (INR)")
    revenue_axis.set_ylabel("Product")
    revenue_figure.tight_layout()
    revenue_figure.savefig(os.path.join(OUTPUT_DIR, "product_wise_revenue.png"), dpi=160)
    plt.close(revenue_figure)

    pie_figure, pie_axis = plt.subplots(figsize=(8, 7))
    pie_axis.pie(
        city_sales["sales"],
        labels=city_sales["city"],
        autopct="%1.1f%%",
        startangle=90,
        counterclock=False,
    )
    pie_axis.set_title("Sales Revenue Distribution by City")
    pie_axis.axis("equal")
    pie_figure.tight_layout()
    pie_figure.savefig(os.path.join(OUTPUT_DIR, "sales_distribution.png"), dpi=160)
    plt.close(pie_figure)


def write_text_report(
    csv_files, cleaning_stats, total_revenue, total_orders, average_order_value,
    best_product, top_city, best_month, top_selling_product
):
    """Write a human-readable business summary using calculated results."""
    report_lines = [
        "SALES DATA ANALYSIS REPORT",
        "=" * 28,
        "",
        "Data coverage",
        f"Source files imported: {len(csv_files)}",
        f"Rows loaded: {cleaning_stats['raw_rows']}",
        f"Missing cells identified before cleaning: "
        f"{cleaning_stats['missing_cells_before_cleaning']}",
        f"Exact duplicate rows removed: {cleaning_stats['duplicates_removed']}",
        f"Invalid rows removed: {cleaning_stats['invalid_rows_removed']}",
        f"Rows retained for analysis: {cleaning_stats['cleaned_rows']}",
        "Missing product/city labels are recorded as 'Unknown'. Rows with "
        "missing/invalid dates, quantities, or prices are excluded.",
        "",
        "Business findings",
        f"Total revenue: INR {total_revenue:,.2f}",
        f"Total orders (cleaned transaction rows): {total_orders:,}",
        f"Average order value: INR {average_order_value:,.2f}",
        f"Best-selling product by units: {top_selling_product}",
        f"Highest-revenue product: {best_product}",
        f"Top-performing city by revenue: {top_city}",
        f"Highest-revenue month: {best_month}",
        "",
        "All figures are calculated from the included illustrative sample data; "
        "they are not real business results.",
    ]
    report_path = os.path.join(OUTPUT_DIR, "sales_report.txt")
    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write("\n".join(report_lines) + "\n")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    sales, csv_files = load_sales_data()
    raw_rows = len(sales)
    sales, cleaning_stats = clean_sales_data(sales)

    monthly_sales = (
        sales.groupby("month", as_index=False)
        .agg(sales=("sales", "sum"), quantity=("quantity", "sum"), orders=("sales", "size"))
        .sort_values("month")
    )
    product_sales = (
        sales.groupby("product", as_index=False)
        .agg(quantity=("quantity", "sum"), sales=("sales", "sum"), orders=("sales", "size"))
        .sort_values(["sales", "quantity"], ascending=False)
    )
    city_sales = (
        sales.groupby("city", as_index=False)
        .agg(sales=("sales", "sum"), quantity=("quantity", "sum"), orders=("sales", "size"))
        .sort_values("sales", ascending=False)
    )

    total_revenue = float(sales["sales"].sum())
    total_orders = len(sales)
    average_order_value = total_revenue / total_orders
    top_selling_product = (
        product_sales.sort_values(["quantity", "sales"], ascending=False)
        .iloc[0]["product"]
    )
    best_product = product_sales.iloc[0]["product"]
    top_city = city_sales.iloc[0]["city"]
    best_month = monthly_sales.loc[monthly_sales["sales"].idxmax(), "month"]

    summary_rows = [
        {"metric": "source_files_imported", "value": len(csv_files), "notes": "Monthly CSV files loaded"},
        {"metric": "raw_rows", "value": raw_rows, "notes": "Rows combined before cleaning"},
        {"metric": "missing_cells_before_cleaning", "value": cleaning_stats["missing_cells_before_cleaning"], "notes": "Missing values in required columns"},
        {"metric": "duplicates_removed", "value": cleaning_stats["duplicates_removed"], "notes": "Exact duplicate rows removed"},
        {"metric": "invalid_rows_removed", "value": cleaning_stats["invalid_rows_removed"], "notes": "Invalid dates or non-positive/missing numeric values"},
        {"metric": "cleaned_rows", "value": total_orders, "notes": "Valid transaction rows used as orders"},
        {"metric": "total_revenue_inr", "value": round(total_revenue, 2), "notes": "Sum of quantity multiplied by price"},
        {"metric": "average_order_value_inr", "value": round(average_order_value, 2), "notes": "Revenue divided by cleaned transaction rows"},
        {"metric": "best_selling_product", "value": top_selling_product, "notes": "Product with the greatest total units sold"},
        {"metric": "highest_revenue_product", "value": best_product, "notes": "Product with the greatest total revenue"},
        {"metric": "top_performing_city", "value": top_city, "notes": "City with the greatest total revenue"},
        {"metric": "highest_revenue_month", "value": best_month, "notes": "Month with the greatest total revenue"},
    ]
    create_reports(sales, monthly_sales, product_sales, city_sales, summary_rows)
    create_charts(monthly_sales, product_sales, city_sales)
    write_text_report(
        csv_files,
        cleaning_stats,
        total_revenue,
        total_orders,
        average_order_value,
        best_product,
        top_city,
        best_month,
        top_selling_product,
    )

    print(f"Imported {len(csv_files)} CSV files: " + ", ".join(os.path.basename(path) for path in csv_files))
    print(
        f"Combined {raw_rows} rows; removed {cleaning_stats['duplicates_removed']} "
        f"duplicates and {cleaning_stats['invalid_rows_removed']} invalid rows; "
        f"retained {total_orders} rows."
    )
    print(f"Total revenue: INR {total_revenue:,.2f}")
    print(f"Best-selling product: {top_selling_product}; top-performing city: {top_city}")
    print(f"Reports and charts saved in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
