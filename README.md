# Major-Project
Major Project with 4 team members working for data collection, modeling, designing, database, frontend and backend.

# Project Overview

This project is a weather- and agriculture-based decision support application for farmers in mountainous regions of Nepal. It uses historical weather, frost, soil, crop requirement, crop statistics, and crop calendar data to help identify suitable crops, understand growing conditions, and provide useful planting and frost-risk information for farmers. The application is designed to work with limited or no internet connectivity where possible.

## Dataset 1 — Location Master

Contains the master information for the 25 selected locations, including location ID, name, district, coordinates, and elevation.

**Used for:** Linking all other datasets to the correct location.

**Why needed:** Provides a common geographic reference for the entire project.

**Rows:** 25  
**Columns:** 8

---

## Dataset 2 — Open-Meteo Weather Data

Contains daily historical weather data for all 25 locations from 2010–2025, including minimum, maximum and mean temperature, precipitation, and relative humidity.

**Used for:** Weather analysis and comparison with NASA POWER data.

**Why needed:** Provides the main historical weather dataset used for agricultural and frost analysis.

**Rows:** 146,100  
**Columns:** 13

---

## Dataset 3 — NASA POWER Weather Data

Contains daily historical weather data for the same 25 locations from 2010–2025 using NASA POWER data.

**Used for:** Independent weather-data comparison and validation.

**Why needed:** Provides a second weather source to check the reliability and consistency of Dataset 2.

**Rows:** 146,100  
**Columns:** 13

---

## Dataset 4 — Frost Analysis

Derived from Dataset 2 to identify daily frost conditions and summarize frost occurrence by month and year.

**Used for:** Frost-risk analysis and future frost warnings.

**Why needed:** Helps determine when crops may be exposed to damaging low temperatures.

**Daily:** 146,100 rows  
**Annual/Monthly:** Aggregated summaries

---

## Dataset 5 — Soil Data

Contains soil characteristics for the selected locations, including properties such as nitrogen, pH, organic carbon, sand and clay content.

**Used for:** Matching crop requirements with local soil conditions.

**Why needed:** Helps determine whether a crop is suitable for the soil at a particular location.

**Rows:** 25  
**Columns:** 9

---

## Dataset 6 — Crop Statistics

Contains district-level historical crop statistics for selected crops, including cultivated area, production and yield.

**Used for:** Understanding crop production patterns and identifying locally relevant crops.

**Why needed:** Provides historical agricultural evidence for crop selection and analysis.

**Rows:** Varies by crop/year  
**Columns:** Based on cleaned crop-statistics structure

---

## Dataset 7 — Crop Requirements

Contains the environmental requirements of selected crops, such as suitable temperature, rainfall and other growing-condition requirements.

**Used for:** Comparing crop requirements against weather and soil conditions.

**Why needed:** Forms the basis for determining crop suitability.

---

## Dataset 8 — Crop Suitability / Matching

Combines relevant weather, soil and crop-requirement information to determine how suitable different crops are for each location.

**Used for:** Crop recommendation and ranking.

**Why needed:** Converts the individual datasets into useful location-specific crop suitability information.

---

## Dataset 9 — Crop Calendar

Contains crop-specific planting, growing and harvesting periods for the selected regions.

**Used for:** Determining appropriate planting periods and interpreting weather/frost risks during crop growth.

**Why needed:** Helps the application provide time-based agricultural recommendations.
