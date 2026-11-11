
import argparse
import json
import time
from pathlib import Path

import pandas as pd
import requests
from tqdm import tqdm
import zipfile


BASE_URL = (
    "https://transtats.bts.gov/PREZIP/"
    "On_Time_Reporting_Carrier_On_Time_Performance_1987_present"
)

RAW_DIR = Path("raw_data")
OUTPUT_DIR = Path("processed_data")

# Only download fields needed for the visualizations.
COLUMNS = [
    "FlightDate",
    "Reporting_Airline",
    "Origin",
    "Dest",
    "ArrDelay",
    "DepDelay",
    "Cancelled",
    "Diverted",
    "Distance",
]


def download_month(year, month):
    """Download one monthly BTS ZIP file."""

    filename = f"bts_{year}_{month}.zip"
    filepath = RAW_DIR / filename

    if filepath.exists() and filepath.stat().st_size > 0:
        return filepath

    url = (
        f"{BASE_URL}_{year}_{month}.zip"
    )

    for attempt in range(3):
        try:
            response = requests.get(url, timeout=180)
            response.raise_for_status()

            filepath.write_bytes(response.content)

            return filepath

        except requests.RequestException as e:
            if attempt == 2:
                print(f"Failed: {year}-{month}: {e}")
                return None

            time.sleep(3 * (attempt + 1))

    return None

def aggregate_airports(df, airport_col, delay_col, airport_type):
    temp = df.copy()

    temp = temp.rename(columns={
        airport_col: "Airport"
    })

    temp["AirportType"] = airport_type
    temp["YearMonth"] = df["YearMonth"]

    return (
        temp.groupby(
            ["YearMonth", "Airport", "AirportType"]
        )
        .agg(
            flights=("FlightDate", "size"),
            delay_sum=(delay_col, "sum"),
            delay_count=(delay_col, "count"),
            cancellations=("Cancelled", "sum"),
            diversions=("Diverted", "sum"),
            total_distance=("Distance", "sum"),
        )
        .reset_index()
    )

def finalize_airports(df):
    if df.empty:
        return df

    df["avg_delay"] = (
        df["delay_sum"] /
        df["delay_count"].mask(df["delay_count"] == 0)
    )

    df["cancellation_rate"] = (
        df["cancellations"] / df["flights"]
    )

    df["diversion_rate"] = (
        df["diversions"] / df["flights"]
    )

    return df.drop(columns=[
        "delay_sum",
        "delay_count"
    ])

def aggregate(df, keys):
    """Calculate additive statistics for later aggregation."""

    return (
        df.groupby(keys, dropna=False)
        .agg(
            flights=("FlightDate", "size"),
            arrival_delay_sum=("ArrDelay", "sum"),
            arrival_delay_count=("ArrDelay", "count"),
            departure_delay_sum=("DepDelay", "sum"),
            departure_delay_count=("DepDelay", "count"),
            cancellations=("Cancelled", "sum"),
            diversions=("Diverted", "sum"),
            total_distance=("Distance", "sum"),
        )
        .reset_index()
    )


def combine_aggregates(frames, keys):
    """Combine monthly aggregates without averaging averages."""

    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)

    numeric_cols = [
        "flights",
        "arrival_delay_sum",
        "arrival_delay_count",
        "departure_delay_sum",
        "departure_delay_count",
        "cancellations",
        "diversions",
        "total_distance",
    ]

    return (
        combined.groupby(keys, dropna=False)[numeric_cols]
        .sum()
        .reset_index()
    )

def combine_airport_aggregates(frames, keys):
    """Combine airport statistics across months."""

    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)

    numeric_cols = [
        "flights",
        "delay_sum",
        "delay_count",
        "cancellations",
        "diversions",
        "total_distance",
    ]

    return (
        combined.groupby(keys, dropna=False)[numeric_cols]
        .sum()
        .reset_index()
    )

def finalize(df):
    """Convert additive statistics into visualization metrics."""

    if df.empty:
        return df

    df["avg_arrival_delay"] = (
        df["arrival_delay_sum"] /
        df["arrival_delay_count"].mask(
            df["arrival_delay_count"] == 0
        )
    )

    df["avg_departure_delay"] = (
        df["departure_delay_sum"] /
        df["departure_delay_count"].mask(
            df["departure_delay_count"] == 0
        )
    )

    df["cancellation_rate"] = (
        df["cancellations"] / df["flights"]
    )

    df["diversion_rate"] = (
        df["diversions"] / df["flights"]
    )

    return df.drop(columns=[
        "arrival_delay_sum",
        "arrival_delay_count",
        "departure_delay_sum",
        "departure_delay_count",
    ])


def save_json(df, filename):
    """Save processed data as JSON."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df = df.copy()

    # Avoid NaN values in JSON.
    df = df.astype(object).where(pd.notna(df), None)

    with open(OUTPUT_DIR / filename, "w") as f:
        json.dump(
            df.to_dict(orient="records"),
            f,
            allow_nan=False
        )

    print(f"Saved {filename}: {len(df):,} records")


def run_pipeline(start_year, end_year):

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    monthly_frames = []
    airline_frames = []
    airport_frames = []
    route_frames = []

    months = [
        (year, month)
        for year in range(start_year, end_year + 1)
        for month in range(1, 13)
    ]

    for year, month in tqdm(months, desc="Processing months"):

        zip_path = download_month(year, month)

        if zip_path is None:
            continue

        try:
            # df = pd.read_csv(
            #     zip_path,
            #     compression="zip",
            #     usecols=COLUMNS,
            #     low_memory=False
            # )
            with zipfile.ZipFile(zip_path) as z:
                csv_files = [
                    name for name in z.namelist()
                    if name.lower().endswith(".csv")
                ]

                if not csv_files:
                    raise ValueError(f"No CSV found in {zip_path}")

                with z.open(csv_files[0]) as f:
                    df = pd.read_csv(
                        f,
                        usecols=COLUMNS,
                        low_memory=False
                    )
                    # print(df.columns.tolist())

        except Exception as e:
            print(f"Error reading {year}-{month}: {e}")
            continue

        # Normalize missing and numeric values.
        for col in [
            "ArrDelay", "DepDelay",
            "Cancelled", "Diverted", "Distance"
        ]:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        df["Cancelled"] = df["Cancelled"].fillna(0)
        df["Diverted"] = df["Diverted"].fillna(0)

        df["YearMonth"] = f"{year}-{month:02d}"

        # Monthly statistics.
        monthly_frames.append(
            aggregate(df, ["YearMonth"])
        )

        # Airline statistics by month.
        airline_frames.append(
            aggregate(
                df,
                ["YearMonth", "Reporting_Airline"]
            )
        )

        # Airport departure statistics.
        origin = df.rename(columns={
            "Origin": "Airport",
            "DepDelay": "ArrDelay"
        }).copy()

        origin["AirportType"] = "Origin"

        # airport_frames.append(
        #     aggregate(
        #         origin,
        #         ["Airport", "AirportType"]
        #     )
        # )

        # Airport arrival statistics.
        dest = df.rename(columns={
            "Dest": "Airport"
        }).copy()

        dest["AirportType"] = "Destination"

        # airport_frames.append(
        #     aggregate(
        #         dest,
        #         ["Airport", "AirportType"]
        #     )
        # )
        airport_frames.append(
            aggregate_airports(
                df,
                "Origin",
                "DepDelay",
                "Origin"
            )
        )

        # Airport arrival statistics
        airport_frames.append(
            aggregate_airports(
                df,
                "Dest",
                "ArrDelay",
                "Destination"
            )
        )
        # Route statistics.
        route_frames.append(
            aggregate(df, ["Origin", "Dest"])
        )

    # Combine monthly data.
    monthly = combine_aggregates(
        monthly_frames, ["YearMonth"]
    )

    airlines = combine_aggregates(
        airline_frames,
        ["YearMonth", "Reporting_Airline"]
    )

    # airports = combine_aggregates(
    #     airport_frames,
    #     ["Airport", "AirportType"]
    # )
    airports = combine_airport_aggregates(
        airport_frames,
        ["Airport", "AirportType"]
    )

    routes = combine_aggregates(
        route_frames, ["Origin", "Dest"]
    )

    # Convert sums/counts into averages and rates.
    save_json(finalize(monthly), "monthly_stats.json")
    save_json(finalize(airlines), "airline_stats.json")
    # save_json(finalize(airports), "airport_stats.json")
    save_json(finalize_airports(airports), "airport_stats.json")
    save_json(finalize(routes), "route_stats.json")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("--start-year", type=int, required=True)
    parser.add_argument("--end-year", type=int, required=True)

    args = parser.parse_args()

    if args.start_year > args.end_year:
        parser.error("Start year must be <= end year")

    run_pipeline(args.start_year, args.end_year)
