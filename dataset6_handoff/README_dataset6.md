# Dataset 6 – District crop statistics (Nepal) – hand-off notes (v2)

District-level **area, production and yield** of potato, barley, buckwheat, wheat, maize and millet for
Mustang, Manang (Group A, the app districts) and 16 other districts (Group B), ready to be joined with weather and soil data.

## Files

| File | Use it for |
|---|---|
| `tableA_skeleton.csv` | **Model-ready table**: one row per district × year × crop (1,599 rows, 18 districts). Join weather/soil onto this. |
| `crop_stats_clean.csv` | Everything that was kept, incl. years outside the weather window, with source names. |
| `crop_master.csv` | One row per crop: standard name, ICIMOD code, yearbook label, Nepali name, scientific name, name to search in FAO EcoCrop. |
| `district_master.csv` | The 18 project districts with group (A/B) and ecological belt. |
| `raw_extracted/` | Numbers pulled from each yearbook PDF (`*_audit.csv` adds the PDF page of every value) + the ICIMOD CSVs. |
| `crop_stats_dataset6.ipynb` | Colab notebook that rebuilds everything. |
| `extract_yearbook_tables.py` | Extracts the district tables from a yearbook PDF (needs `poppler-utils`). |

## Sources and years

* **ICIMOD NepalAgriStats** fiscal years 2003/04 – 2013/14 (buckwheat only 2010/11 – 2013/14).
* **MOALD yearbooks**: 2075/76 (2018/19), 2076/77 (2019/20), 2077/78 (2020/21), 2078/79 (2021/22), 2080/81 (2023/24).
* Years in `tableA_skeleton.csv`: **2003–2013, 2018–2021, 2023**. `year` = start year of the fiscal year (2020 = FY 2020/21).
* **Still to add (PDFs found online, not yet extracted):** 2071/72 (FY 2014/15, scanned – check carefully), 2079/80 (FY 2022/23), 2081/82 (FY 2024/25).
  **Not found online:** 2072/73, 2073/74, 2074/75 (FY 2015/16 – 2017/18).

## Column dictionary (`tableA_skeleton.csv`)

| Column | Meaning |
|---|---|
| `district`, `group` | `A` = Mustang/Manang, `B` = other districts (used only for learning) |
| `eco_zone` | Ecological belt: `Mountain` or `Hill` (Gorkha, Myagdi). Filter on this to run Mountain-only experiments. |
| `crop` | potato, barley, buckwheat, wheat, maize, millet (see `crop_master.csv`) |
| `year` | Start year of the Nepali fiscal year |
| `area_ha`, `production_mt`, `yield_kg_ha` | Yearbooks print t/ha; converted ×1000. Missing yields filled with production×1000/area. |
| `area_share`, `grown`, `commonly_grown` | Crop's share of the six crops' area in that district-year; area>0; share ≥5% (design choice; ≈83% of rows are 1) |
| `yield_mismatch` | Printed yield differs >10% from production ÷ area |
| `zero_area_pos_prod` | Area 0 but production > 0 |
| `suspect_value` | Yield >2.5× or <0.4× the district's own median for that crop (needs ≥5 years) |
| `yield_outlier` | Far from the crop's typical yield across districts (information only; not used in `quality_flag`) |
| `repeat_prev_year` | Production identical to the previous year |
| `quality_flag` | **One label per row:** `ok`, `carried_forward`, `suspect_value`, `source_error`, `not_grown` |
| `split_time` | `test` = last 3 years with data (2020, 2021, 2023), else `train` |
| `split_place` | `train` = Group B, `test` = Group A |
| `usable_for_yield` | yield > 0 and no `yield_mismatch` (1,542 rows) |
| `train_ok` | `usable_for_yield` and `quality_flag` is `ok` or `carried_forward` (**1,518 rows**) |
| `train_ok_strict` | `usable_for_yield` and `quality_flag` is `ok` (1,228 rows) – run models both ways and report the difference |

## Decisions on the checklist (and the evidence)

1. **Pulses – excluded.** (a) ICIMOD has no pulses at all, so pulses would exist only for the 5 yearbook years; (b) the yearbook splits
   pulses into types (lentil, chickpea, soyabean, Himali bean, horse gram…) with different sowing seasons, so one "pulses" total has no
   single planting window; (c) in 2023/24 pulses total ~117 ha in Manang and ~95 ha in Mustang (≈8–11% of cropped area, mostly
   Himali bean), so they are not negligible. **Gap to state in the report; add "Himali bean" as its own crop later if the team wants it.**
2. **Missing years.** Found PDFs for FY 2014/15, 2022/23 and 2024/25 (to be extracted); FY 2015/16 – 2017/18 not found online. Each
   yearbook has district tables for **one year only** (checked), so no yearbook can fill another year's gap.
3. **Flags verified.**
   * *Extraction:* all 2,273 rows extracted from the five yearbooks were re-checked against the text of their PDF page; every number matches
     (6 rows only differ in the spelling "Sankhuwashava" in the PDF).
   * *Yield mismatch:* 9 of the 10 in-window mismatches are printing errors **in the 2077/78 and 2078/79 yearbooks** (e.g. Dolakha 2020 buckwheat and barley yields
     look swapped); 1 is in ICIMOD (Dolpa potato 2011). They are labelled `source_error` and excluded from `train_ok`.
   * *Repeated values:* concentrated in old ICIMOD years (2005–2007: 38–51% of rows repeat; yearbook years 0–6%, except 2021: 18%). In ICIMOD
     most repeats also copy the area (247 of 293), i.e. estimates carried forward. Labelled `carried_forward`; kept in `train_ok`, dropped in `train_ok_strict`.
   * *Outliers:* extreme values cluster in ICIMOD 2008–2012 for remote western districts (e.g. Humla maize 2010: 37 kg/ha, Dolpa maize 2012: 103 kg/ha;
     4 rows have area 0 but production > 0). Labelled `suspect_value` / `source_error`.
4. **Group B list.** Basis: Nepal's *Mountain* ecological belt has 16 districts; minus Mustang and Manang that leaves 14: Bajhang, Bajura, Darchula,
   Dolakha, Dolpa, Humla, Jumla, Kalikot, Mugu, Rasuwa, Sankhuwasabha, Sindhupalchok, Solukhumbu, Taplejung. The project plan also listed **Gorkha and
   Myagdi, which are Hill-belt districts** – kept and labelled `eco_zone = Hill` so they can be dropped with one filter. Bajura, Kalikot and Sindhupalchok
   were missing from the original list. Source of the belts: Nepal Population Report 2002 as tabulated by Statoids; **confirm with MOALD/supervisor.**
   Note the plan assumed 20–25 districts; only 16 exist in the belt, and hill districts are very different in cropping (barley+buckwheat ≤ 5% of area vs 28–38% in Mustang/Manang).
5. **Crop names standardised** to six lower-case names (`crop_master.csv`); district spellings unified (Makawanpur/Makwanpur, Sankhuwashava/Sankhuwasabha,
   Ilam/Illam, Dhanusha/Dhanusa, Ramechhap/Ramechap, Terhathum/Tehrathum, Nawalparasi/Rukum East-West variants). "Millet" is assumed to be finger millet.

## How to use it

1. **Yield regressor:** `train_ok == 1` (and compare with `train_ok_strict == 1`).
2. **Classifier:** `grown` or `commonly_grown`; `commonly_grown` is very imbalanced (≈83% ones).
3. **Never split randomly** – use `split_time` and `split_place`.
4. **Joining weather/soil:** on `district` + `year`. Aggregate the 9 app locations to Mustang (Jomsom, Marpha, Kagbeni, Charang, Lo Manthang) and Manang
   (Chame, Pisang, Braga, Manang Village); give each Group B district a representative point. Weather must cover 2003–2013, 2018–2021, 2023 (and 2014, 2022, 2024 once added).
5. **Season timing (confirm):** potato, maize, millet, buckwheat are sown and harvested within the fiscal-year start year; wheat and barley (winter crops) are probably
   recorded in the fiscal year of their spring harvest.

## Limitations to state in the report

* Mustang/Manang values are noisy (Manang potato yield: 16.0, 18.6, 11.1, 20.1, 12.5 t/ha in 2018, 2019, 2020, 2021, 2023); 67 of 359 Group A rows repeat the previous year.
* Possible break between ICIMOD (≤2013) and yearbooks (≥2018): Mustang potato 9.1 t/ha in 2013 vs 15.7 in 2018.
* District yields carry no planting date, so this table cannot teach planting-date effects.
* A dash (`-`) in a yearbook table is recorded as 0 (not grown).
