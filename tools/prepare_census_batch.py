"""
Create a Census Geocoder batch input file from the supplied CSV.
IMPORTANT: Census geocoder expects a real street address. Many assessment rows
contain highway/interchange descriptions (for example "I-44, EXIT 283 & US-69"),
which may not match Census address ranges. Review match status and coordinates;
never treat city-centroid guesses as exact truckstop locations.
"""
import csv
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "fuel-prices-for-be-assessment.csv"
OUTPUT = ROOT / "data" / "census_batch_input.csv"

df = pd.read_csv(SOURCE).drop_duplicates(subset=["OPIS Truckstop ID"])
with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    for row in df.itertuples(index=False):
        # Census format: unique ID, street, city, state, ZIP
        # ZIP is unavailable in the assessment CSV and remains blank.
        writer.writerow([
            getattr(row, "_0"),  # OPIS Truckstop ID
            getattr(row, "Address"),
            getattr(row, "City"),
            getattr(row, "State"),
            ""
        ])
print(f"Created {OUTPUT}")
print("Upload this file to https://geocoding.geo.census.gov/geocoder/geographies/addressbatch")
print("Use a current benchmark. Then review Match/Tie/No_Match and export validated coordinates.")
