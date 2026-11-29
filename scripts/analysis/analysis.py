
import pandas as pd
from pathlib import Path

# File paths
base_path = Path(__file__).resolve().parents[2]

input_file = base_path / "cleaned_data" / "Quick_Bite_Combined_Data.xlsx"
output_file = base_path / "cleaned_data" / "Quick_Bite_Analysis.xlsx"


# Read combined data
df = pd.read_excel(input_file)

df["order_amount"] = pd.to_numeric(df["order_amount"], errors="coerce")
df["delivery_minutes"] = pd.to_numeric(df["delivery_minutes"], errors="coerce")

df["order_status"] = (
    df["order_status"].astype("string").str.strip().str.upper()
)

# Filter delivered orders
delivered = df[df["order_status"] == "DELIVERED"].copy()


# 1. AREA PERFORMANCE

area_performance = delivered.groupby("area_name").agg(
    total_orders=("order_id", "count"),
    revenue_orders=("order_amount", "count"),
    total_revenue=("order_amount", "sum"),
    delivery_orders=("delivery_minutes", "count"),
    average_delivery_minutes=("delivery_minutes", "mean")
).reset_index()

area_late = delivered[
    delivered["area_name"].notna() &
    delivered["delivery_minutes"].notna()
].copy()

area_late["late_delivery"] = area_late["delivery_minutes"] > 45

late_summary = area_late.groupby("area_name").agg(
    late_deliveries=("late_delivery", "sum"),
    eligible_delivery_orders=("late_delivery", "count")
).reset_index()

area_performance = area_performance.merge(
    late_summary,
    on="area_name",
    how="left",
    validate="one_to_one"
)

area_performance["late_delivery_percentage"] = (
    area_performance["late_deliveries"] /
    area_performance["eligible_delivery_orders"] * 100
)

area_performance = area_performance.round({
    "total_revenue": 2,
    "average_delivery_minutes": 2,
    "late_delivery_percentage": 2
})

area_performance = area_performance.sort_values(
    by="total_revenue", ascending=False
).reset_index(drop=True)

area_performance["revenue_rank"] = area_performance.index + 1


# 2. TOP CUISINE BY DAY

day_total = delivered[
    delivered["order_day"].notna()
].groupby("order_day").agg(
    day_total_orders=("order_id", "count")
).reset_index()

cuisine_count = delivered[
    delivered["order_day"].notna() &
    delivered["cuisine"].notna()
].groupby(["order_day", "cuisine"]).agg(
    cuisine_orders=("order_id", "count")
).reset_index()

max_orders = cuisine_count.groupby(
    "order_day"
)["cuisine_orders"].transform("max")

top_cuisine = cuisine_count[
    cuisine_count["cuisine_orders"] == max_orders
].copy()

top_cuisine = top_cuisine.merge(
    day_total,
    on="order_day",
    how="left",
    validate="many_to_one"
)

top_cuisine["order_share_percentage"] = (
    top_cuisine["cuisine_orders"] /
    top_cuisine["day_total_orders"] * 100
).round(2)

day_order = [
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
]

top_cuisine["order_day"] = pd.Categorical(
    top_cuisine["order_day"],
    categories=day_order,
    ordered=True
)

top_cuisine = top_cuisine.sort_values(
    by="order_day"
).reset_index(drop=True)


# 3. VEHICLE PERFORMANCE

vehicle_data = delivered[
    delivered["vehicle_type"].notna() &
    delivered["delivery_minutes"].notna()
].copy()

vehicle_data["late_delivery"] = (
    vehicle_data["delivery_minutes"] > 45
)

vehicle_performance = vehicle_data.groupby("vehicle_type").agg(
    delivered_orders=("order_id", "count"),
    average_delivery_minutes=("delivery_minutes", "mean"),
    late_deliveries=("late_delivery", "sum")
).reset_index()

vehicle_performance["late_delivery_percentage"] = (
    vehicle_performance["late_deliveries"] /
    vehicle_performance["delivered_orders"] * 100
)

vehicle_performance = vehicle_performance.sort_values(
    by=["late_delivery_percentage", "average_delivery_minutes"],
    ascending=[True, True]
).reset_index(drop=True)

vehicle_performance["performance_rank"] = (
    vehicle_performance.index + 1
)

vehicle_performance = vehicle_performance.round({
    "average_delivery_minutes": 2,
    "late_delivery_percentage": 2
})


# Save analysis results

with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

    area_performance.to_excel(
        writer, sheet_name="Area Performance", index=False
    )

    top_cuisine.to_excel(
        writer, sheet_name="Top Cuisine by Day", index=False
    )

    vehicle_performance.to_excel(
        writer, sheet_name="Vehicle Performance", index=False
    )

print("Analysis completed successfully!")
print("Output file:", output_file)
