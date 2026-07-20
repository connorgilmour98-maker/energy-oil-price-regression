from pathlib import Path
import pandas as pd

URL = "https://www.cameco.com/invest/markets/uranium-price"
OUTPUT = Path("data/raw/uranium_spot_manual.csv")

print("Downloading Cameco uranium-price table...")

tables = pd.read_html(URL)

if not tables:
    raise RuntimeError("No tables were found on the Cameco webpage.")

df = tables[0].copy()

required_column = "Uranium Spot Price"

if required_column not in df.columns:
    raise RuntimeError(
        f"Expected column {required_column!r} was not found. "
        f"Available columns: {list(df.columns)}"
    )

date_column = df.columns[0]

df = df[[date_column, required_column]].copy()
df.columns = ["date", "price_usd_lb"]

# Parse dates such as January 2024, Jan-24, or full dates.
df["date"] = pd.to_datetime(df["date"], errors="coerce")

# Remove currency symbols, commas, spaces, and other non-numeric formatting.
df["price_usd_lb"] = (
    df["price_usd_lb"]
    .astype(str)
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
    .str.strip()
)

df["price_usd_lb"] = pd.to_numeric(
    df["price_usd_lb"],
    errors="coerce",
)

df = df.dropna(subset=["date", "price_usd_lb"])

# Standardize every observation to calendar month-end.
df["date"] = df["date"] + pd.offsets.MonthEnd(0)

# Retain the frozen research sample.
df = df[
    (df["date"] >= "2005-01-01")
    & (df["date"] <= "2024-12-31")
].copy()

df = (
    df.drop_duplicates(subset=["date"], keep="last")
    .sort_values("date")
    .reset_index(drop=True)
)

if df.empty:
    raise RuntimeError("No observations remained after cleaning.")

if (df["price_usd_lb"] <= 0).any():
    bad = df.loc[df["price_usd_lb"] <= 0]
    raise RuntimeError(
        "The series contains non-positive prices:\n"
        + bad.to_string(index=False)
    )

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT, index=False)

print(f"Saved {len(df)} monthly observations to {OUTPUT}")
print(f"First date: {df['date'].min().date()}")
print(f"Last date:  {df['date'].max().date()}")

print("\nFirst five rows:")
print(df.head().to_string(index=False))

print("\nLast five rows:")
print(df.tail().to_string(index=False))
