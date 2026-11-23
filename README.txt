FASAL — APPLICATION INTEGRATION DATASET PACKAGE
Version: 1
Status: PROVISIONAL — APPLICATION INTEGRATION / TESTING

CONTENTS
--------
D1  Location master
D2  Open-Meteo daily weather
D3  NASA POWER daily weather
D4  Integrated weather and frost dataset
D5  Integrated location, zone and soil dataset
D6  District crop statistics
D7  Crop requirements
D8  District-crop-season rules
D9  Crop calendar
D8-D1 Location-crop-season integration
Crop master
Crop-type master
D9 crop component mapping register

VALIDATION SUMMARY
------------------
D1: 25 locations; unique location IDs.
D2/D3/D4: 146,100 records each; aligned location/date keys.
D5: 25 locations; geographic and soil evidence gaps retained.
D6: 1,599 records; source quality flags retained.
D7: 13 crop requirement records; unavailable parameters retained.
D8: 540 rules; 510 crop-type mappings; 30 unresolved.
D9: 37 records; 20 application-use records; 17 reference-only.
D8-D1: 900 records; 792 with D8 rules; 108 without D8 district rules.

SAFETY AND LIMITATIONS
----------------------
1. All 540 D8 rules remain pending agronomic validation.
2. Crop and crop-type masters remain proposed.
3. Thirty D8 rules have unresolved crop-type mappings.
4. Bajura, Kalikot and Sindhupalchok have no D8 district rules.
5. Geographic subregion and zone mappings are provisional where indicated.
6. Proposed Lower Manang exceptions have not been activated.
7. D9 draft timings and unresolved crop identities remain documented.
8. D9 application-use records passed the required-field completeness check.
9. Missing source information has not been fabricated or automatically filled.
10. This package is intended for controlled application integration and testing,
    not as a formally approved agronomic recommendation dataset.

IMPORTANT
---------
Do not present provisional classifications or draft agronomic evidence as
formally approved crop recommendations.

See package_manifest.csv for file dimensions and SHA-256 checksums.