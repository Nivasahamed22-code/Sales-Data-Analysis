"""Generate reproducible monthly sales CSV files for the project."""

import calendar
import csv
import random
from pathlib import Path


DEFAULT_SEED = 2026
PRODUCT_PRICES = {
    "Laptop": 55_000,
    "Mobile": 24_000,
    "Headphones": 2_000,
    "Keyboard": 1_400,
    "Mouse": 750,
    "Monitor": 15_000,
    "Tablet": 20_000,
    "Printer": 13_000,
    "Smartwatch": 9_000,
    "Speaker": 3_500,
}
PRODUCTS = tuple(PRODUCT_PRICES)
CITIES = (
    "Chennai",
    "Coimbatore",
    "Bangalore",
    "Mumbai",
    "Hyderabad",
    "Delhi",
    "Pune",
    "Kochi",
)
MONTHS = {
    1: ("sales_january.csv", range(1, 9), 0.96),
    2: ("sales_february.csv", range(2, 12), 1.00),
    3: ("sales_march.csv", range(4, 15), 1.08),
}
CSV_COLUMNS = ("order_date", "product", "quantity", "price", "city")


def generate_datasets(data_dir=None, seed=DEFAULT_SEED):
    """Write three monthly datasets with explainable cleaning examples."""
    if data_dir is None:
        data_dir = Path(__file__).resolve().parent.parent / "data"
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    random_generator = random.Random(seed)
    generated_files = []

    for month, (filename, quantity_range, month_price_factor) in MONTHS.items():
        days_in_month = calendar.monthrange(2026, month)[1]
        rows = []
        for index in range(50):
            product = PRODUCTS[index % len(PRODUCTS)]
            base_price = PRODUCT_PRICES[product]
            price = round(
                base_price
                * month_price_factor
                * random_generator.uniform(0.92, 1.08),
                2,
            )
            rows.append(
                {
                    "order_date": (
                        f"2026-{month:02d}-"
                        f"{random_generator.randint(1, days_in_month):02d}"
                    ),
                    "product": product,
                    "quantity": random_generator.choice(quantity_range),
                    "price": price,
                    "city": random_generator.choice(CITIES),
                }
            )

        rows.extend(
            [
                {**rows[0], "product": ""},
                {**rows[1], "city": ""},
                {**rows[2], "quantity": ""},
                {**rows[3], "price": ""},
                rows[0].copy(),
            ]
        )

        output_path = data_dir / filename
        with output_path.open("w", newline="", encoding="utf-8") as csv_file:
            writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        generated_files.append(str(output_path))

    return generated_files


if __name__ == "__main__":
    for path in generate_datasets():
        print(f"Generated {path}")
