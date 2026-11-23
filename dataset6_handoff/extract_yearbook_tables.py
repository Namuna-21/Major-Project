# Usage:  python extract_yearbook_tables.py <yearbook.pdf> <AD fiscal year, e.g. 2023/24> <output.csv>
# Extracts district-level maize, wheat, millet, buckwheat, barley (cereal tables 1.5 and 1.6) and potato
# (cash-crop table 2.3) from a MOALD "Statistical Information on Nepalese Agriculture" PDF.
# Needs poppler's `pdftotext` (Colab: !apt-get -q install poppler-utils). It reads sideways (landscape)
# pages correctly, and matches numbers to columns by horizontal position so blank cells stay blank.
import re, subprocess, sys
import pandas as pd, numpy as np

pdf_path, fy_label, out_path = sys.argv[1], sys.argv[2], sys.argv[3]

CROP_WORDS = {"maize", "wheat", "millet", "buckwheat", "barley", "oilseed", "oilseeds", "sugarcane", "potato", "tobacco", "jute"}
MEAS = {"area": "area_ha", "production": "production_mt", "prod.": "production_mt", "prod": "production_mt",
        "prodn.": "production_mt", "prodn": "production_mt", "yield": "yield_t_ha"}
NUM = re.compile(r"^[\d,]*\.?\d+\.?$")
PROV = {"KOSHI", "MADHESH", "BAGMATI", "GANDAKI", "LUMBINI", "KARNALI", "SUDURPASHCHIM", "SUDURPASCHIM"}
SKIP = ("SUBTOTAL", "TOTAL", "PROVINCE", "NEPAL", "TABLE", "AREA", "PRODUCTION", "YIELD")
DASHES = {"-", "\u2013", "\u2014"}

def assign_columns(tok_centers, col_centers):
    """Order-preserving match of the n numbers in a row to n of the m header columns, minimising total
    horizontal distance. Robust to small left/right drift of the text and to genuinely blank cells."""
    n, m = len(tok_centers), len(col_centers)
    if n > m:
        return None
    INF = 1e12
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    take = [[False] * (m + 1) for _ in range(n + 1)]
    for j in range(m + 1):
        dp[0][j] = 0.0
    for i in range(1, n + 1):
        for j in range(i, m + 1):
            skip_cost = dp[i][j - 1]
            take_cost = dp[i - 1][j - 1] + abs(tok_centers[i - 1] - col_centers[j - 1])
            if take_cost <= skip_cost:
                dp[i][j], take[i][j] = take_cost, True
            else:
                dp[i][j] = skip_cost
    out, i, j = [], n, m
    while i > 0:
        if take[i][j]:
            out.append(j - 1); i -= 1; j -= 1
        else:
            j -= 1
    return out[::-1]

raw = subprocess.run(["pdftotext", "-layout", pdf_path, "-"], capture_output=True, text=True, check=True).stdout
pages = raw.split("\f")
flat = [re.sub(r"\s+", " ", p)[:1500] for p in pages]
ntab = [len(re.findall(r"Table\s+\d+\.\d+", re.sub(r"\s+", " ", p), re.I)) for p in pages]   # contents pages list many tables

def first(rx, after=0):
    for i in range(after, len(pages)):
        if ntab[i] < 4 and re.search(rx, flat[i], re.I):
            return i
    raise SystemExit(f"Could not find a page matching: {rx}")

def parse_pages(idx_range, wanted):
    rows, header = [], None
    for pno in idx_range:
        lines = pages[pno].split("\n")
        crop_pos, meas_pos = [], []
        for ln in lines[:15]:                                   # header block is at the top of the page
            toks = [(m.group(), (m.start() + m.end()) / 2) for m in re.finditer(r"\S+", ln)]
            words = [t.lower().strip(",") for t, _ in toks]
            if not words or any(re.search(r"\d", w) for w in words):
                continue
            extra = {"province", "district", "districts", "s.n"}
            # a header line holds ONLY crop names (or ONLY measure words) plus Province/District;
            # this keeps the title sentence "Area in Hectare, Production in ..." out
            if all(w in CROP_WORDS or w in extra for w in words) and any(w in CROP_WORDS for w in words):
                crop_pos += [(c, t.lower().strip(",")) for t, c in toks if t.lower().strip(",") in CROP_WORDS]
            if all(w in MEAS or w in extra for w in words) and any(w in MEAS for w in words):
                meas_pos += [(c, MEAS[t.lower().strip(",")]) for t, c in toks if t.lower().strip(",") in MEAS]
        if crop_pos and meas_pos:
            crop_sorted = sorted(crop_pos)
            meas_sorted = sorted(meas_pos)
            if len(meas_sorted) % len(crop_sorted) == 0:
                # measures come in equal left-to-right groups (Area, Production, Yield) under each crop name:
                # assign by ORDER, because crop names are not always centred over their numbers
                size = len(meas_sorted) // len(crop_sorted)
                header = [(c, crop_sorted[i // size][1], m) for i, (c, m) in enumerate(meas_sorted)]
            else:
                header = sorted((c, min(crop_pos, key=lambda k: abs(k[0] - c))[1], m) for c, m in meas_pos)
        if not header:
            continue
        for ln in lines:
            toks = [(m.group(), (m.start() + m.end()) / 2) for m in re.finditer(r"\S+", ln)]
            upper = [t for t, _ in toks if re.fullmatch(r"[A-Za-z][A-Za-z.\-']*", t) and t.isupper()
                     and len(t) > 2 and t not in PROV]
            nums = [(t, c) for t, c in toks if NUM.match(t) or t in DASHES]
            if not upper or not any(NUM.match(t) for t, _ in nums):
                continue
            name = " ".join(upper)
            if any(k in name for k in SKIP):
                continue
            name_end = max(c for t, c in toks if t in upper)
            rec, dashes = {}, set()
            cells = [(t, c) for t, c in nums if c > name_end]       # numbers lie to the right of the name
            cols = assign_columns([c for _, c in cells], [h[0] for h in header])
            if cols is not None:
                for (t, c), j in zip(cells, cols):
                    if NUM.match(t):
                        rec[(header[j][1], header[j][2])] = float(t.replace(",", "").rstrip("."))
                    else:
                        dashes.add((header[j][1], header[j][2]))
            else:                                                    # more numbers than columns: nearest column
                for t, c in cells:
                    hc, crop, m = min(header, key=lambda h: abs(h[0] - c))
                    if NUM.match(t) and abs(hc - c) <= 12:
                        rec[(crop, m)] = float(t.replace(",", "").rstrip("."))
            for crop in {k for k, _ in rec if k in wanted}:
                rows.append({"district": name, "crop": crop, "page": pno + 1,
                             "area_ha": rec.get((crop, "area_ha")),
                             "production_mt": rec.get((crop, "production_mt")),
                             "yield_t_ha": rec.get((crop, "yield_t_ha")), "note": ""})
            # a crop whose three cells are all dashes is "not grown": record it as zero, like editions that print 0
            for crop in {k for k, _ in dashes if k in wanted} - {k for k, _ in rec}:
                if all((crop, m) in dashes for m in ("area_ha", "production_mt", "yield_t_ha")):
                    rows.append({"district": name, "crop": crop, "page": pno + 1, "area_ha": 0.0,
                                 "production_mt": 0.0, "yield_t_ha": 0.0, "note": "dash in PDF, recorded as 0 (not grown)"})
    return rows

p15 = first(r"Table 1\.5\s*:?\s*Maize")
p16 = first(r"Table 1\.6\s*:?\s*Millet", p15)
p21 = first(r"Table 2\.1\s*:?", p16)
p23 = first(r"Table 2\.3\s*:?\s*Cash Crops", p21)
p24 = first(r"Table 2\.4\s*:?", p23)
print("pages (1-based):", p15 + 1, p16 + 1, p21 + 1, p23 + 1, p24 + 1)
rows = parse_pages(range(p15, p16), {"maize", "wheat"})
rows += parse_pages(range(p16, p21), {"millet", "buckwheat", "barley"})
rows += parse_pages(range(p23, p24), {"potato"})

df = pd.DataFrame(rows)
df["district"] = df["district"].replace({"SANKHUWASHAVA": "SANKHUWASABHA"}).str.title()
df["check"] = np.where(((df.production_mt / df.area_ha - df.yield_t_ha).abs() / df.yield_t_ha) <= 0.10, "ok", "CHECK")
df.loc[(df.area_ha == 0) & (df.production_mt == 0), "check"] = "ok"
df = df.sort_values(["district", "crop"]).reset_index(drop=True)

main = pd.DataFrame({"District": df.district, "Fiscal Year": fy_label, "Crop": df.crop.str.title(),
                     "Area (ha)": df.area_ha, "Production (mt)": df.production_mt, "Yield (mt/ha)": df.yield_t_ha})
main.to_csv(out_path, index=False)
df.rename(columns={"page": "pdf_page"}).to_csv(out_path.replace(".csv", "_audit.csv"), index=False)
print(f"wrote {len(main)} rows -> {out_path}; rows flagged CHECK: {(df.check == 'CHECK').sum()}")
