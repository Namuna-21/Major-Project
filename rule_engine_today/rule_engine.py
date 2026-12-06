"""
NexCrop Rule Engine
Build based on Rule Engine Build Guide and supplied project datasets.

IMPORTANT:
- GDD base temperature is configurable and currently set to 5 C as a PROVISIONAL
  engineering assumption because the supplied files do not specify a crop-specific
  base temperature/method.
- Crop min_gdd and min_frost_free_days are marked provisional in the supplied
  constraints file. Validate agronomically before presenting as authoritative.
- Historical site weather summary uses 2010-2025 daily weather and each crop's
  sowing-to-harvest window. GDD is accumulated as max(0, mean_temp - base_temp).
"""

from pathlib import Path
import argparse
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "datasets"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

GDD_BASE_TEMP_C = 5.0  # PROVISIONAL; confirm with agronomy/team
START_DATE = "2010-01-01"
END_DATE = "2025-12-31"

FILES = {
    "locations": DATA_DIR / "D1_location_master.csv",
    "weather": DATA_DIR / "D4_integrated_weather_frost.csv",
    "soil": DATA_DIR / "D5_integrated_location_soil.csv",
    "crops": DATA_DIR / "crop_constraints_v10_phase4.csv",
    "windows": DATA_DIR / "crop_windows.csv",
}

def load_data():
    data = {name: pd.read_csv(path) for name, path in FILES.items()}
    required = {
        "locations": ["location_id", "location_name", "elevation_m"],
        "weather": ["location_id", "date", "temp_min_c", "temp_max_c", "frost_flag"],
        "soil": ["location_id", "ph_0-5cm"],
        "crops": ["crop", "crop_type_id", "min_altitude_m", "max_altitude_m",
                  "min_frost_free_days", "min_gdd", "ph_min", "ph_max"],
        "windows": ["crop_type_id", "start_month", "start_day", "end_month", "end_day"],
    }
    for name, cols in required.items():
        missing = [c for c in cols if c not in data[name].columns]
        if missing:
            raise ValueError(f"{name} is missing required columns: {missing}")
    data["weather"]["date"] = pd.to_datetime(data["weather"]["date"])
    data["weather"]["frost_flag"] = pd.to_numeric(data["weather"]["frost_flag"], errors="coerce")
    data["weather"]["temp_min_c"] = pd.to_numeric(data["weather"]["temp_min_c"], errors="coerce")
    data["weather"]["temp_max_c"] = pd.to_numeric(data["weather"]["temp_max_c"], errors="coerce")
    return data

def season_pass(query_date, start_month, start_day, end_month, end_day):
    """Inclusive calendar window; correctly handles windows crossing New Year."""
    current = (query_date.month, query_date.day)
    start = (int(start_month), int(start_day))
    end = (int(end_month), int(end_day))
    if start <= end:
        return start <= current <= end
    return current >= start or current <= end

def build_site_weather_summary(weather, crops, windows, base_temp=GDD_BASE_TEMP_C):
    """
    For each site x crop type, calculate average seasonal accumulated GDD
    and average seasonal frost-free days across available complete historical
    crop windows. Cross-year windows are assigned to the year in which they start.
    """
    w = weather.copy()
    w["mean_temp_c"] = (w["temp_min_c"] + w["temp_max_c"]) / 2
    w["daily_gdd"] = (w["mean_temp_c"] - base_temp).clip(lower=0)
    w["frost_free_day"] = (w["frost_flag"] == 0).astype(int)

    rows = []
    sites = w["location_id"].dropna().unique()
    for _, win in windows.iterrows():
        sm, sd = int(win.start_month), int(win.start_day)
        em, ed = int(win.end_month), int(win.end_day)
        crosses = (sm, sd) > (em, ed)

        for site_id in sites:
            site_weather = w[w.location_id == site_id].set_index("date").sort_index()
            season_stats = []
            for start_year in range(2010, 2026):
                try:
                    start = pd.Timestamp(start_year, sm, sd)
                    end_year = start_year + 1 if crosses else start_year
                    end = pd.Timestamp(end_year, em, ed)
                except ValueError:
                    continue
                # Avoid partial/incomplete seasons at the edges of the dataset.
                expected_days = (end - start).days + 1
                period = site_weather.loc[
                    (site_weather.index >= start) & (site_weather.index <= end)
                ]
                if len(period) < expected_days * 0.95:
                    continue
                season_stats.append({
                    "gdd": period["daily_gdd"].sum(),
                    "frost_free_days": period["frost_free_day"].sum(),
                    "days_observed": len(period),
                    "season_start_year": start_year,
                })

            if season_stats:
                rows.append({
                    "location_id": site_id,
                    "crop_type_id": win.crop_type_id,
                    "mean_gdd": float(np.mean([x["gdd"] for x in season_stats])),
                    "mean_frost_free_days": float(np.mean([x["frost_free_days"] for x in season_stats])),
                    "years_used": len(season_stats),
                    "gdd_base_temp_c": base_temp,
                    "gdd_method": "sum(max(0, daily_mean_temp - base_temp))",
                    "period_method": "crop sowing-to-harvest window",
                })
    summary = pd.DataFrame(rows)
    if summary.empty:
        raise ValueError("No historical site-weather summaries could be calculated.")
    return summary

def check_season(query_date, window):
    passed = season_pass(query_date, window.start_month, window.start_day,
                         window.end_month, window.end_day)
    return passed, None if passed else "out of season"

def check_altitude(site, crop):
    altitude = site["elevation_m"]
    if pd.isna(altitude):
        return None, "altitude data unavailable"
    passed = crop["min_altitude_m"] <= altitude <= crop["max_altitude_m"]
    return passed, None if passed else "altitude"

def check_heat(site_weather, crop):
    value = site_weather["mean_gdd"]
    passed = value >= crop["min_gdd"]
    return passed, None if passed else "insufficient heat"

def check_frost(site_weather, crop):
    value = site_weather["mean_frost_free_days"]
    passed = value >= crop["min_frost_free_days"]
    return passed, None if passed else "too many frost days"

def check_soil_ph(site, crop):
    ph = site["ph_0-5cm"]
    if pd.isna(ph):
        return None, "not checked"
    passed = crop["ph_min"] <= ph <= crop["ph_max"]
    return passed, None if passed else "soil pH"

def run_engine(location_id, query_date, data, weather_summary):
    query_date = pd.Timestamp(query_date)
    loc_rows = data["locations"][data["locations"].location_id == location_id]
    soil_rows = data["soil"][data["soil"].location_id == location_id]
    if loc_rows.empty:
        raise ValueError(f"Unknown location_id: {location_id}")
    if soil_rows.empty:
        raise ValueError(f"No soil record for location_id: {location_id}")

    site = loc_rows.iloc[0].copy()
    soil = soil_rows.iloc[0]
    site["ph_0-5cm"] = soil["ph_0-5cm"]

    candidates, rejected, details = [], [], []
    crops = data["crops"].merge(data["windows"], on="crop_type_id", how="left",
                                validate="one_to_one")
    if crops["start_month"].isna().any():
        raise ValueError("Some crop_type_id values have no matching crop window.")

    for _, crop in crops.iterrows():
        source_crop_id = crop.get("crop_id", None)
        crop_id = crop["crop_type_id"]  # unique crop-season ID (CT01-CT08)
        
        crop_name = crop["crop"]
        summary_rows = weather_summary[
            (weather_summary.location_id == location_id) &
            (weather_summary.crop_type_id == crop["crop_type_id"])
        ]
        if summary_rows.empty:
            raise ValueError(f"No historical weather summary for {location_id}, {crop['crop_type_id']}.")
        site_weather = summary_rows.iloc[0]

        checks = [
            ("season", check_season(query_date, crop)),
            ("altitude", check_altitude(site, crop)),
            ("heat", check_heat(site_weather, crop)),
            ("frost", check_frost(site_weather, crop)),
            ("soil_pH", check_soil_ph(site, crop)),
        ]

        failed = None
        pH_status = "not checked" if pd.isna(site["ph_0-5cm"]) else "passed"
        for check_name, (passed, reason) in checks:
            if check_name == "soil_pH" and passed is None:
                pH_status = "not checked"
                continue
            if passed is None:
                failed = (check_name, reason or "data unavailable")
                break
            if not passed:
                failed = (check_name, reason)
                break

        row = {
            "location_id": location_id,
            "location_name": site["location_name"],
            "query_date": query_date.date().isoformat(),
            "crop_id": crop_id,
            "crop": crop_name,
            "crop_type_id": crop["crop_type_id"],
            "source_crop_id": source_crop_id,
            "season_status": "passed" if checks[0][1][0] else "failed",
            "altitude_m": site["elevation_m"],
            "soil_ph_0_5cm": site["ph_0-5cm"],
            "mean_gdd": site_weather["mean_gdd"],
            "min_gdd_required": crop["min_gdd"],
            "mean_frost_free_days": site_weather["mean_frost_free_days"],
            "min_frost_free_days_required": crop["min_frost_free_days"],
            "soil_ph_status": pH_status,
            "years_used_for_weather_summary": site_weather["years_used"],
            "gdd_base_temp_c": site_weather["gdd_base_temp_c"],
        }
        if failed:
            row.update({"status": "rejected", "first_failed_check": failed[0],
                        "reason": failed[1]})
            rejected.append(row)
        else:
            row.update({"status": "candidate", "first_failed_check": None,
                        "reason": None})
            candidates.append(row)
        details.append(row)

    # Eight crop rows must appear exactly once across candidates/rejected.
    if len(details) != len(crops):
        raise AssertionError("Not all crop records were evaluated.")
    if len(candidates) + len(rejected) != len(crops):
        raise AssertionError("Candidate/rejected count mismatch.")
    return pd.DataFrame(candidates), pd.DataFrame(rejected), pd.DataFrame(details)

def run_batch(data, weather_summary, dates):
    all_rows = []
    for location_id in data["locations"]["location_id"].dropna().unique():
        for query_date in dates:
            _, _, details = run_engine(location_id, query_date, data, weather_summary)
            all_rows.append(details)
    return pd.concat(all_rows, ignore_index=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--location", default="A01", help="Location ID, e.g. A01")
    parser.add_argument("--date", default="2026-12-03", help="YYYY-MM-DD")
    args = parser.parse_args()

    data = load_data()
    summary = build_site_weather_summary(data["weather"], data["crops"], data["windows"])
    summary.to_csv(OUTPUT_DIR / "site_weather_summary.csv", index=False)

    candidates, rejected, details = run_engine(args.location, args.date, data, summary)
    candidates.to_csv(OUTPUT_DIR / "candidates.csv", index=False)
    rejected.to_csv(OUTPUT_DIR / "rejected.csv", index=False)
    details.to_csv(OUTPUT_DIR / "rule_results.csv", index=False)

    print("\nLOCATION:", args.location, "| DATE:", args.date)
    print("\nCANDIDATES")
    print(candidates[["crop_id", "crop"]].to_string(index=False) if len(candidates) else "No candidates")
    print("\nREJECTED")
    print(rejected[["crop_id", "crop", "first_failed_check", "reason"]].to_string(index=False)
          if len(rejected) else "No rejected crops")
    print("\nSaved outputs in:", OUTPUT_DIR)
    print("NOTE: GDD base temperature and supplied crop thresholds are provisional.")

if __name__ == "__main__":
    main()
