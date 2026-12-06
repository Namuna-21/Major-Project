# NexCrop – Rule Engine

This module contains two rule-based components developed for the NexCrop smart soil assessment and crop recommendation system.

## 1. Crop Suitability Rule Engine

File: `rule_engine.py`

Evaluates crop suitability using:
- Growing season
- Location altitude
- Growing Degree Days (GDD)
- Frost-free days
- Soil pH

The engine classifies crops as candidates or rejected and provides the first failed condition with a reason.

## 2. Regional Planting Calendar Engine

File: `rule_engine_d9.py`

Evaluates regional planting calendar records using:
- Location-specific agricultural calendar information
- Crop-calendar matching
- Gregorian and Nepali calendar date handling
- Validated and provisional calendar status

It identifies potential planting periods. A calendar match does not guarantee frost-safe planting.

## 3. Dataset Structure

The `datasets/` folder contains the required input CSV files:

- `D1_location_master.csv`
- `D4_integrated_weather_frost.csv`
- `D5_integrated_location_soil.csv`
- `crop_constraints_v10_phase4.csv`
- `crop_windows.csv`
- `D9_crop_calendar.csv`
- `D9_crop_component_mapping.csv`
- `planting_calendar_validated.csv`

Weather data are integrated from Open-Meteo and NASA POWER sources. Soil information uses SoilGrids 2.0. Crop constraints and regional calendar records are compiled from agricultural references, including FAO, CGIAR, NARC and Agriculture Knowledge Centre publications.

## 4. How to Run

Open a terminal in the main project directory.

Run the crop suitability engine:

```bash
python rule_engine_today/rule_engine.py
```

Run the regional planting calendar engine:

```bash
python rule_engine_today/rule_engine_d9.py --location A01 --date 2027-03-05
```

Example locations include A01 (Jomsom), A05 (Lo Manthang), and A07 (Pisang).

## 5. Test Results

Both engines were executed successfully during development.

Example D9 test:
- Location: A01 – Jomsom
- Date: 2027-03-05
- Potato: Validated BS calendar match
- Other returned crops: Provisional calendar matches

Sample output files are available in the `outputs/` folder.

## 6. Important Limitations

- GDD base temperature and several crop thresholds are provisional.
- Historical frost information is a reference, not a weather forecast.
- SoilGrids values are model-derived estimates, not laboratory measurements.
- Provisional calendar matches are not equivalent to officially validated planting dates.
- Further validation with local agricultural experts and ground observations is required.
