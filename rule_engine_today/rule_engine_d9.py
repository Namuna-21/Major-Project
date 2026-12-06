
from pathlib import Path
import argparse
import pandas as pd
import numpy as np
import nepali_datetime as nd

BASE = Path(__file__).resolve().parent
DATA = BASE / "datasets"
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)

FILES = {
    "locations": DATA / "D1_location_master.csv",
    "weather": DATA / "D4_integrated_weather_frost.csv",
    "soil": DATA / "D5_integrated_location_soil.csv",
    "calendar": DATA / "D9_crop_calendar.csv",
    "validated_calendar": DATA / "planting_calendar_validated.csv",
    "constraints": DATA / "crop_constraints_v10_phase4.csv",
}
# Regional calendars available for the nine actual application locations.
LOCATION_ZONES = {
    "A01": "LM", "A02": "LM", "A03": "LM",
    "A04": "UM", "A05": "UM",
    "A06": "MN", "A07": "MN", "A08": "MN", "A09": "MN",
}

VALIDATED_CALENDAR_ZONES = {
    "A01": "LM", "A02": "LM", "A03": "LM",
    "A04": "UM", "A05": "UM",
    "A06": None,
    "A07": "MN_UPPER", "A08": "MN_UPPER", "A09": "MN_UPPER",
}

# Explicit mapping: D9 record -> constraint crop type.
RECORD_TO_CT = {
    "CC001": "CT01",
    "CC011": "CT01",
    "CC020": "CT01",
    "CC013": "CT02",
    "CC021": "CT02",
    "CC022": "CT02",
    "CC006": "CT03",  # Tartary buckwheat only
    "CC016": "CT03",
    "CC025": "CT03",
    "CC014": "CT04",
    "CC023": "CT04",
    "CC007": "CT05",
    "CC017": "CT05",
    "CC002": "CT07",  # Winter barley
    "CC003": "CT07",
}

def load_data():
    data = {k: pd.read_csv(v) for k, v in FILES.items()}
    data["weather"]["date"] = pd.to_datetime(data["weather"]["date"])
    for col in ["frost_flag", "severe_frost_flag",
                "very_severe_frost_flag", "temp_min_c"]:
        data["weather"][col] = pd.to_numeric(
            data["weather"][col], errors="coerce"
        )
    return data

def month_in_window(month, start, end):
    if pd.isna(start) or pd.isna(end):
        return False
    start, end = int(start), int(end)
    if start <= end:
        return start <= month <= end
    return month >= start or month <= end


def validated_calendar_match(
    gregorian_date, record_id, calendar, calendar_zone=None
):
    if calendar_zone is None:
        return None, "NO_BELT_VALIDATED_CALENDAR"

    records = calendar[
        (calendar["record_id"] == record_id) &
        (calendar["zone_id"] == calendar_zone)
    ]

    if records.empty:
        return None, "NO_VALIDATED_BS_DATES"

    bs_date = nd.date.from_datetime_date(
        gregorian_date.date()
    )

    selected_month = bs_date.month
    selected_day = bs_date.day

    valid_evidence_found = False

    for _, record in records.iterrows():
        evidence = record["evidence_status"]

        if evidence not in [
            "OFFICIAL_MONTH_DAY",
            "OFFICIAL_MONTH_RANGE"
        ]:
            continue

        start_month = int(record["bs_start_month"])
        end_month = int(record["bs_end_month"])

        if evidence == "OFFICIAL_MONTH_RANGE":
            valid_evidence_found = True

            if start_month <= end_month:
                month_match = (
                    start_month <= selected_month <= end_month
                )
            else:
                month_match = (
                    selected_month >= start_month or
                    selected_month <= end_month
                )

            if month_match:
                return True, "VALIDATED_BS_MONTH_MATCH"

        elif evidence == "OFFICIAL_MONTH_DAY":
            if pd.isna(record["bs_start_day"]) or pd.isna(
                record["bs_end_day"]
            ):
                continue

            valid_evidence_found = True

            start = (
                start_month,
                int(record["bs_start_day"])
            )

            end = (
                end_month,
                int(record["bs_end_day"])
            )

            selected = (selected_month, selected_day)

            if start <= end:
                date_match = start <= selected <= end
            else:
                date_match = (
                    selected >= start or selected <= end
                )

            if date_match:
                return True, "VALIDATED_BS_CALENDAR_MATCH"

    if valid_evidence_found:
        return False, "OUTSIDE_VALIDATED_BS_WINDOW"

    return None, "EVIDENCE_REQUIRES_VALIDATION"


def historical_frost(weather, location_id, query_date, days=30):
    site = weather[weather["location_id"] == location_id].copy()
    site = site.dropna(subset=["frost_flag"])
    results = []

    for year in range(2010, 2026):
        try:
            start = pd.Timestamp(year, query_date.month, query_date.day)
        except ValueError:
            start = pd.Timestamp(year, query_date.month, 28)

        end = start + pd.Timedelta(days=days - 1)
        period = site[(site["date"] >= start) & (site["date"] <= end)]

        if len(period) >= days * 0.80:
            results.append({
                "frost_days": int((period["frost_flag"] == 1).sum()),
                "observed_days": len(period),
                "severe_frost_days": int(
                    (period["severe_frost_flag"] == 1).sum()
                ) if "severe_frost_flag" in period else np.nan
            })

    if not results:
        return np.nan, np.nan, 0

    avg_frost = np.mean([r["frost_days"] for r in results])
    avg_severe = np.mean([r["severe_frost_days"] for r in results])
    return round(avg_frost, 2), round(avg_severe, 2), len(results)

def run(location_id, date_text, data):
    query_date = pd.Timestamp(date_text)
    locations = data["locations"]
    site_rows = locations[locations["location_id"] == location_id]

    if site_rows.empty:
        raise ValueError("Unknown location ID: " + location_id)

    site = site_rows.iloc[0]
    zone = LOCATION_ZONES.get(location_id)

    soil_rows = data["soil"][
        data["soil"]["location_id"] == location_id
    ]
    ph = np.nan
    if not soil_rows.empty:
        ph = soil_rows.iloc[0]["ph_0-5cm"]

    frost, severe_frost, years = historical_frost(
        data["weather"], location_id, query_date
    )

    output = []

    # Group B has no verified local D9 calendar mapping.
    if zone is None:
        output.append({
            "location_id": location_id,
            "location_name": site["location_name"],
            "group": site["group"],
            "calendar_zone": "NOT_ASSIGNED",
            "record_id": None,
            "crop": None,
            "crop_type_id": None,
            "query_date": date_text,
            "sowing_period_bs": None,
            "calendar_status": "NO_LOCAL_CALENDAR",
            "recommendation_status": "DISTRICT_ESTIMATE_ONLY",
            "historical_frost_days_next_30d_avg": frost,
            "historical_severe_frost_days_next_30d_avg": severe_frost,
            "historical_years_used": years,
            "soil_ph": ph,
            "forecast_status": "NOT_CONNECTED",
        })
        return pd.DataFrame(output)

    calendar = data["calendar"].copy()
    calendar["app_use"] = (
        calendar["app_use"].astype(str).str.lower()
        .isin(["true", "1", "yes"])
    )
    calendar = calendar[
        (calendar["zone_id"] == zone) &
        (calendar["app_use"]) &
        (calendar["record_id"].isin(RECORD_TO_CT))
    ]

    constraints = data["constraints"].set_index("crop_type_id")

    for _, record in calendar.iterrows():
        ct = RECORD_TO_CT[record["record_id"]]
        crop = constraints.loc[ct]
         
        calendar_zone = VALIDATED_CALENDAR_ZONES.get(location_id)

        within, calendar_match_status = validated_calendar_match(
            query_date,
            record["record_id"],
            data["validated_calendar"],
            calendar_zone
        )

        altitude = site["elevation_m"]
        altitude_ok = (
            crop["min_altitude_m"] <= altitude <= crop["max_altitude_m"]
        ) if pd.notna(altitude) else None

        ph_ok = (
            crop["ph_min"] <= ph <= crop["ph_max"]
        ) if pd.notna(ph) else None

        if within is True:
            status = "VALIDATED_BS_CALENDAR_MATCH"
        elif within is False:
            status = "OUTSIDE_VALIDATED_BS_WINDOW"
        else:
            status = "PROVISIONAL_D9_CALENDAR_ONLY"

        output.append({
            "location_id": location_id,
            "location_name": site["location_name"],
            "group": site["group"],
            "calendar_zone": zone,
            "validated_calendar_zone": calendar_zone,
            "record_id": record["record_id"],
            "crop": crop["crop"],
            "crop_type_id": ct,
            "query_date": date_text,
            "sowing_period_bs": record["sow_period_bs_approx"],
            "sowing_start_month": record["sow_start_month"],
            "sowing_end_month": record["sow_end_month"],
            "calendar_validation": record["calendar_validation_status"],
            "calendar_status": status,
            "altitude_check": altitude_ok,
            "soil_ph": ph,
            "soil_ph_check": ph_ok,
            "historical_frost_days_next_30d_avg": frost,
            "historical_severe_frost_days_next_30d_avg": severe_frost,
            "historical_years_used": years,
            "forecast_status": "NOT_CONNECTED",
            "bs_query_date": str(
                nd.date.from_datetime_date(query_date.date())
            ),
            "calendar_match_status": calendar_match_status,
            "recommendation_status": (
                "POTENTIAL_PLANTING_PERIOD"
                if within is True
                else "NOT_IN_VALIDATED_PLANTING_WINDOW"
                if within is False
                else "PROVISIONAL_ONLY_NOT_DATE_VALIDATED"
            ),
        })

    return pd.DataFrame(output)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--location", default="A01")
    parser.add_argument("--date", default="2026-12-04")
    args = parser.parse_args()

    data = load_data()
    result = run(args.location, args.date, data)

    filename = f"planting_{args.location}_{args.date}.csv"
    result.to_csv(OUT / filename, index=False)

    print("\nNEXCROP REGIONAL PLANTING CALENDAR")
    print("Location:", args.location)
    print("Date:", args.date)

    if result.empty:
        print("No usable regional crop calendar records.")
    else:
        print(result[
            ["record_id", "crop", "crop_type_id",
             "calendar_status", "recommendation_status"]
        ].to_string(index=False))

    print("\nHistorical frost information is a reference, not a forecast.")
    print("Agricultural calendar and thresholds remain provisional.")
    print("Output saved:", OUT / filename)

if __name__ == "__main__":
    main()
