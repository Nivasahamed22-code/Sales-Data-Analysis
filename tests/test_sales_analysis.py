"""Unit and integration tests for the sales-analysis project."""

import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

import sales_analysis as analysis
from scripts.generate_sample_data import CITIES, PRODUCTS, generate_datasets


class SalesAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.sales = pd.DataFrame(
            [
                {
                    "order_date": "2026-01-05",
                    "product": "Laptop",
                    "quantity": 2,
                    "price": 100.0,
                    "city": "Chennai",
                },
                {
                    "order_date": "2026-01-12",
                    "product": "Mouse",
                    "quantity": 5,
                    "price": 20.0,
                    "city": "Mumbai",
                },
                {
                    "order_date": "2026-02-03",
                    "product": "Laptop",
                    "quantity": 1,
                    "price": 100.0,
                    "city": "Chennai",
                },
            ]
        )
        self.calculated_sales = analysis.calculate_total_sales(self.sales)

    def test_load_sales_data_normalizes_headers_and_checks_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            csv_path = Path(temp_dir) / "sales.csv"
            csv_path.write_text(
                " Order Date ,Product,Quantity,Price,City\n"
                "2026-01-01,Laptop,1,50000,Chennai\n",
                encoding="utf-8",
            )
            loaded = analysis.load_sales_data(csv_path)
            self.assertEqual(loaded.columns.tolist(), analysis.REQUIRED_COLUMNS)
            self.assertEqual(len(loaded), 1)
            with self.assertRaises(FileNotFoundError):
                analysis.load_sales_data(Path(temp_dir) / "missing.csv")

            invalid_path = Path(temp_dir) / "invalid.csv"
            invalid_path.write_text("order_date,product\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing required columns"):
                analysis.load_sales_data(invalid_path)

    def test_combine_csv_files_loads_every_csv(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            generate_datasets(temp_dir)
            combined, files = analysis.combine_csv_files(temp_dir)
            self.assertEqual(len(files), 3)
            self.assertEqual(len(combined), 165)
            self.assertEqual(files, sorted(files))

            with self.assertRaises(FileNotFoundError):
                analysis.combine_csv_files(Path(temp_dir) / "empty")

    def test_clean_sales_data_drops_bad_rows_and_labels_missing_categories(self):
        raw = pd.DataFrame(
            [
                ["2026-01-01", "Laptop", 2, 10, "Chennai"],
                ["2026-01-01", "Laptop", 2, 10, "Chennai"],
                ["2026-01-02", None, 1, 20, "Delhi"],
                ["2026-01-03", "Mouse", 3, 5, None],
                ["not-a-date", "Mouse", 1, 5, "Pune"],
                ["2026-01-04", "Mouse", None, 5, "Pune"],
                ["2026-01-05", "Mouse", 1, 0, "Pune"],
                ["2026-01-06", "Mouse", -1, 5, "Pune"],
                ["2026-01-07", "Mouse", 1.5, 5, "Pune"],
                ["2026-01-08", "Mouse", 1, None, "Pune"],
            ],
            columns=analysis.REQUIRED_COLUMNS,
        )
        original_rows = len(raw)
        cleaned, stats = analysis.clean_sales_data(raw)

        self.assertEqual(len(raw), original_rows)
        self.assertEqual(stats["raw_rows"], 10)
        self.assertEqual(stats["duplicates_removed"], 1)
        self.assertEqual(stats["invalid_rows_removed"], 6)
        self.assertEqual(stats["cleaned_rows"], 3)
        self.assertEqual(stats["missing_cells_before_cleaning"], 4)
        self.assertEqual(stats["unknown_products"], 1)
        self.assertEqual(stats["unknown_cities"], 1)
        self.assertEqual(cleaned["product"].tolist().count("Unknown"), 1)
        self.assertEqual(cleaned["city"].tolist().count("Unknown"), 1)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(cleaned["order_date"]))

    def test_clean_sales_data_rejects_empty_results(self):
        empty_data = pd.DataFrame(columns=analysis.REQUIRED_COLUMNS)
        with self.assertRaisesRegex(ValueError, "No valid sales rows"):
            analysis.clean_sales_data(empty_data)

    def test_calculate_total_sales_calculates_without_mutating_input(self):
        calculated = analysis.calculate_total_sales(self.sales)
        self.assertEqual(calculated["sales"].tolist(), [200.0, 100.0, 100.0])
        self.assertNotIn("sales", self.sales.columns)
        with self.assertRaisesRegex(ValueError, "finite positive numbers"):
            analysis.calculate_total_sales(
                pd.DataFrame({"quantity": [1], "price": [-2]})
            )

    def test_analyze_monthly_sales_aggregates_by_month(self):
        monthly = analysis.analyze_monthly_sales(self.calculated_sales)
        self.assertEqual(monthly["month"].tolist(), ["2026-01", "2026-02"])
        self.assertEqual(monthly["sales"].tolist(), [300.0, 100.0])
        self.assertEqual(monthly["quantity"].tolist(), [7, 1])
        self.assertEqual(monthly["orders"].tolist(), [2, 1])
        with self.assertRaisesRegex(ValueError, "valid order dates"):
            analysis.analyze_monthly_sales(
                pd.DataFrame(
                    {"order_date": ["bad"], "quantity": [1], "sales": [1]}
                )
            )

    def test_analyze_top_products_ranks_units_and_checks_limit(self):
        top_products = analysis.analyze_top_products(self.calculated_sales)
        self.assertEqual(top_products.iloc[0]["product"], "Mouse")
        self.assertEqual(len(top_products), 2)
        with self.assertRaisesRegex(ValueError, "positive integer"):
            analysis.analyze_top_products(self.calculated_sales, limit=0)

    def test_analyze_product_revenue_summarizes_each_product(self):
        revenue = analysis.analyze_product_revenue(self.calculated_sales)
        self.assertEqual(revenue.iloc[0]["product"], "Laptop")
        self.assertEqual(revenue.iloc[0]["sales"], 300.0)
        self.assertEqual(revenue.iloc[1]["sales"], 100.0)

    def test_analyze_city_sales_summarizes_each_city(self):
        cities = analysis.analyze_city_sales(self.calculated_sales)
        self.assertEqual(cities.iloc[0]["city"], "Chennai")
        self.assertEqual(cities.iloc[0]["sales"], 300.0)
        self.assertEqual(cities["orders"].sum(), 3)

    def test_calculate_business_insights_returns_consistent_headlines(self):
        monthly = analysis.analyze_monthly_sales(self.calculated_sales)
        products = analysis.analyze_top_products(self.calculated_sales)
        revenue = analysis.analyze_product_revenue(self.calculated_sales)
        cities = analysis.analyze_city_sales(self.calculated_sales)
        insights = analysis.calculate_business_insights(
            self.calculated_sales, monthly, products, revenue, cities
        )
        self.assertEqual(insights["total_revenue"], 400.0)
        self.assertEqual(insights["total_orders"], 3)
        self.assertEqual(insights["average_order_value"], 133.33)
        self.assertEqual(insights["best_selling_product"], "Mouse")
        self.assertEqual(insights["highest_revenue_product"], "Laptop")
        self.assertEqual(insights["top_performing_city"], "Chennai")
        self.assertEqual(insights["highest_revenue_month"], "2026-01")

    def test_business_insights_round_currency_to_two_decimal_places(self):
        fractional_sales = pd.DataFrame(
            {
                "sales": [0.1, 0.2],
            }
        )
        monthly = pd.DataFrame({"month": ["2026-01"], "sales": [0.3]})
        products = pd.DataFrame({"product": ["Speaker"], "quantity": [2]})
        revenue = pd.DataFrame({"product": ["Speaker"], "sales": [0.3]})
        cities = pd.DataFrame({"city": ["Kochi"], "sales": [0.3]})
        insights = analysis.calculate_business_insights(
            fractional_sales, monthly, products, revenue, cities
        )
        self.assertEqual(insights["total_revenue"], 0.3)
        self.assertEqual(insights["average_order_value"], 0.15)

    def test_each_chart_generator_writes_a_valid_png(self):
        monthly = analysis.analyze_monthly_sales(self.calculated_sales)
        products = analysis.analyze_top_products(self.calculated_sales)
        revenue = analysis.analyze_product_revenue(self.calculated_sales)
        cities = analysis.analyze_city_sales(self.calculated_sales)
        chart_generators = (
            (analysis.generate_monthly_chart, monthly),
            (analysis.generate_product_chart, products),
            (analysis.generate_city_chart, cities),
            (analysis.generate_revenue_chart, revenue),
            (analysis.generate_sales_distribution_chart, cities),
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            for generate_chart, table in chart_generators:
                with self.subTest(chart=generate_chart.__name__):
                    chart_path = Path(generate_chart(table, temp_dir))
                    self.assertTrue(chart_path.is_file())
                    self.assertGreater(chart_path.stat().st_size, 0)
                    with Image.open(chart_path) as image:
                        self.assertEqual(image.format, "PNG")

    def test_sales_distribution_rejects_zero_revenue(self):
        zero_sales = pd.DataFrame({"city": ["Chennai"], "sales": [0]})
        with self.assertRaisesRegex(ValueError, "positive total revenue"):
            analysis.generate_sales_distribution_chart(zero_sales)

    def test_save_analysis_reports_writes_tables_and_text_summary(self):
        monthly = analysis.analyze_monthly_sales(self.calculated_sales)
        products = analysis.analyze_top_products(self.calculated_sales)
        revenue = analysis.analyze_product_revenue(self.calculated_sales)
        cities = analysis.analyze_city_sales(self.calculated_sales)
        insights = analysis.calculate_business_insights(
            self.calculated_sales, monthly, products, revenue, cities
        )
        cleaning_stats = {
            "raw_rows": 3,
            "missing_cells_before_cleaning": 0,
            "duplicates_removed": 0,
            "invalid_rows_removed": 0,
            "cleaned_rows": 3,
            "unknown_products": 0,
            "unknown_cities": 0,
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            paths = analysis.save_analysis_reports(
                self.calculated_sales,
                monthly,
                products,
                revenue,
                cities,
                insights,
                cleaning_stats,
                temp_dir,
            )
            self.assertEqual(len(paths), 7)
            self.assertTrue(all(Path(path).is_file() for path in paths))
            saved_sales = pd.read_csv(Path(temp_dir) / "cleaned_sales_data.csv")
            self.assertEqual(saved_sales.iloc[0]["sales"], 200.0)
            report = (Path(temp_dir) / "sales_report.txt").read_text(
                encoding="utf-8"
            )
            self.assertIn("Total revenue: INR 400.00", report)
            self.assertIn("Best-selling product by units: Mouse", report)

    def test_sample_data_is_seeded_and_matches_the_requested_schema(self):
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_paths = generate_datasets(first_dir)
            second_paths = generate_datasets(second_dir)
            self.assertEqual(len(first_paths), 3)
            observed_products = set()
            observed_cities = set()
            monthly_units = []

            for expected_month, first_path, second_path in zip(
                ("01", "02", "03"), first_paths, second_paths
            ):
                first_bytes = Path(first_path).read_bytes()
                self.assertEqual(first_bytes, Path(second_path).read_bytes())
                with Path(first_path).open(newline="", encoding="utf-8") as csv_file:
                    rows = list(csv.DictReader(csv_file))
                self.assertEqual(len(rows), 55)
                self.assertEqual(list(rows[0]), analysis.REQUIRED_COLUMNS)
                self.assertTrue(
                    all(not row["product"] or row["product"] in PRODUCTS for row in rows)
                )
                self.assertTrue(
                    all(not row["city"] or row["city"] in CITIES for row in rows)
                )
                observed_products.update(row["product"] for row in rows)
                observed_cities.update(row["city"] for row in rows)
                self.assertGreater(
                    len({row["order_date"] for row in rows if row["order_date"]}), 10
                )
                self.assertGreater(
                    len({row["quantity"] for row in rows if row["quantity"]}), 1
                )
                self.assertGreater(
                    len({row["price"] for row in rows if row["price"]}), 1
                )
                self.assertTrue(
                    all(
                        row["order_date"].startswith(f"2026-{expected_month}-")
                        for row in rows
                        if row["order_date"]
                    )
                )
                monthly_units.append(sum(int(row["quantity"]) for row in rows[:50]))
                self.assertEqual(sum(not row["quantity"] for row in rows), 1)
                self.assertEqual(sum(not row["price"] for row in rows), 1)
                self.assertEqual(
                    len(pd.DataFrame(rows).drop_duplicates()), len(rows) - 1
                )
            self.assertEqual(observed_products - {""}, set(PRODUCTS))
            self.assertEqual(observed_cities - {""}, set(CITIES))
            self.assertEqual(len(set(monthly_units)), 3)

    def test_main_runs_the_full_workflow_on_seeded_datasets(self):
        with tempfile.TemporaryDirectory() as data_dir, tempfile.TemporaryDirectory() as output_dir:
            generate_datasets(data_dir)
            result = analysis.main(data_dir, output_dir)

            self.assertEqual(len(result["csv_files"]), 3)
            self.assertEqual(result["cleaning_stats"]["raw_rows"], 165)
            self.assertEqual(result["cleaning_stats"]["duplicates_removed"], 3)
            self.assertEqual(result["cleaning_stats"]["invalid_rows_removed"], 6)
            self.assertEqual(result["cleaning_stats"]["cleaned_rows"], 156)
            self.assertEqual(len(result["chart_paths"]), 5)
            self.assertEqual(len(result["report_paths"]), 7)
            self.assertTrue(all(Path(path).is_file() for path in result["chart_paths"]))
            self.assertTrue(all(Path(path).is_file() for path in result["report_paths"]))
            self.assertTrue(
                np.isclose(
                    result["sales"]["sales"].sum(),
                    result["business_insights"]["total_revenue"],
                )
            )


if __name__ == "__main__":
    unittest.main()
