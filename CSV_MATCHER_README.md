# CSV Matcher Feature - Quick Guide

## Overview

The CSV Matcher is a new pre-processing feature that helps you match THEIR allegations (from Finastra exports) with OUR deals (from CSV files) **before** running the SFT Pairing process.

## Workflow

```
┌─────────────────────────────────────────────────────┐
│ Step 1: Export from Finastra                        │
│ - File contains THEIR allegations (non-TGBV blocks) │
│ - Format: .sft file                                 │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│ Step 2: Prepare OUR deals                           │
│ - Export as CSV/TXT (tab-separated)                 │
│ - Two files: one for CALL, one for PUT              │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│ Step 3: Upload to CSV Matcher tab                   │
│ - Upload all 3 files                                │
│ - Click "Match & Generate Output"                   │
└──────────────────┬──────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────┐
│ Step 4: Upload matched output to Finastra           │
│ - File: *_matched.txt                               │
│ - Finastra will auto-match if fields are correct    │
└─────────────────────────────────────────────────────┘
```

## Field Mappings

### THEIR SFT → OUR CSV Columns

| THEIR Field (SFT)      | OUR Column | Example Mapping                           |
|------------------------|------------|-------------------------------------------|
| `:82A:BARCGB5G`        | Column F   | `BARNYK`                                  |
| `:82A:CITIIE2XXXX`     | Column F   | `CITIIE2X`                                |
| `:82A:MLILGB5XGRC`     | Column F   | `MLILGB5X`                                |
| `:82A:SOGEFRPPHCM`     | Column F   | `SOGEFRPPHCM`                             |
| `:82A:DEUTDEFFSIP`     | Column F   | `DEUNYK`                                  |
| `:33B:EUR185840,71`    | Column L   | `185840.71` (amount normalized)           |
| `:32B:USD210000,`      | Column M   | `210000` (amount normalized)              |
| `:30X:20270224`        | Column N   | `2/24/2027` (date converted)              |
| `:30F:20270226`        | Column O   | `2/26/2027` (date converted)              |

## CSV File Format

Your CSV files should be **tab-separated** with at least 15 columns (A-O).

### Example Row:
```
10/3/2025	TGBV 820894	Knocked Out	CHUK EMEA		UBSSTA	FX-OPT-BAR-DOWN-OUT	Sell	Put	EUR	ZAR	9523.81	200000.00	10/13/2025	10/15/2025	21.000000000	EUR	0.00	10/7/2025	1000/NEWYORK	0.00	Knock Out	20.110000000		10/3/2025	10/13/2025
```

### Column Positions (0-indexed):
- **Column A (0)**: Date
- **Column B (1)**: Deal ID (e.g., TGBV 820894)
- **Column F (5)**: Counterparty (e.g., UBSSTA)
- **Column L (11)**: Amount 1 (e.g., 9523.81)
- **Column M (12)**: Amount 2 (e.g., 200000.00)
- **Column N (13)**: Date 1 (e.g., 10/13/2025)
- **Column O (14)**: Date 2 (e.g., 10/15/2025)

## Matching Logic

The matcher performs **strict matching** on ALL fields:

1. **Counterparty** (Column F) = MUST match (via :82A: mapping)
2. **Amount 1** (Column L) = MUST match :33B: (normalized)
3. **Amount 2** (Column M) = MUST match :32B: (normalized)
4. **Date 1** (Column N) = MUST match :30X: (YYYYMMDD ↔ M/D/YYYY)
5. **Date 2** (Column O) = MUST match :30F: (YYYYMMDD ↔ M/D/YYYY)

### Amount Normalization

**THEIR side:**
```
:33B:EUR185840,71  → 185840.71
:32B:USD210000,    → 210000
```

**OUR side:**
```
Column L: 185840.71  → 185840.71
Column M: 210000.00  → 210000
```

Normalization removes:
- Currency prefix from THEIR
- Trailing zeros after decimal
- Trailing commas/dots

### Date Conversion

**THEIR format:** `YYYYMMDD` (e.g., `20270224`)
**OUR format:** `M/D/YYYY` (e.g., `2/24/2027`)

The matcher converts THEIR format to OUR format for comparison.

## Output Files

### 1. `*_matched.txt`
Tab-separated file containing only the matched CSV rows. Upload this to Finastra.

**Example:**
```
Input SFT: finastra_export_20250122.sft
Output:    finastra_export_20250122_matched.txt
```

### 2. `*_matcher_log.txt`
Detailed log showing:
- All THEIR allegations found (non-TGBV blocks)
- CSV rows loaded from CALL and PUT files
- Matching results (✓ matched / ✗ not matched)
- Summary statistics

**Example log:**
```
CSV MATCHER LOG — 2025-10-22 15:30:45
SFT file: finastra_export.sft
CSV CALL: our_call_deals.txt
CSV PUT: our_put_deals.txt

=== PARSING THEIR ALLEGATIONS (non-TGBV blocks) ===
Block 0: :20=NONF123 | 82A=:82A:BARCGB5G | 33B=EUR185840,71 | 32B=USD210000, | 30X=20270224 | 30F=20270226
Block 2: :20=NONF456 | 82A=:82A:MLILGB5XGRC | 33B=USD50000, | 32B=EUR45000, | 30X=20270301 | 30F=20270303

Total allegations found: 2

=== PARSING CALL CSV ===
Loaded 50 rows from CALL

=== PARSING PUT CSV ===
Loaded 75 rows from PUT

Total CSV rows loaded: 125

=== MATCHING ALLEGATIONS TO CSV ROWS ===
✓ Allegation 0 (:20=NONF123) MATCHED → CALL row 23
✗ Allegation 1 (:20=NONF456) NOT MATCHED (82A=:82A:MLILGB5XGRC, 33B=USD50000,, 32B=EUR45000,)

=== SUMMARY ===
Total allegations: 2
Total matched: 1
Total unmatched: 1
```

## GUI Usage

### Tab 1: CSV Matcher

1. **Upload Files:**
   - Click "Browse" next to "1. Finastra SFT" → select `.sft` file
   - Click "Browse" next to "2. CSV CALL" → select CALL CSV/TXT
   - Click "Browse" next to "3. CSV PUT" → select PUT CSV/TXT

2. **Process:**
   - Click "Match & Generate Output"
   - Wait for processing (status bar shows progress)

3. **Review Results:**
   - Success dialog shows matched count
   - Check `*_matched.txt` (ready for Finastra upload)
   - Check `*_matcher_log.txt` for details

4. **Clear:**
   - Click "Clear All" to reset all file selections

## Common Issues

### 1. No matches found
**Symptom:** "Total matched: 0" in log

**Possible reasons:**
- Counterparty mapping incorrect (check Column F vs :82A:)
- Amount format mismatch (check Column L/M vs :33B:/:32B:)
- Date format mismatch (check Column N/O vs :30X:/:30F:)

**Solution:**
- Review `*_matcher_log.txt` for specific mismatches
- Verify CSV has correct tab-separated format
- Check if CSV columns are in correct positions

### 2. Missing columns error
**Symptom:** App crashes or shows error about column index

**Solution:**
- Ensure CSV has at least 15 columns (A-O)
- Check file is tab-separated (not comma-separated)

### 3. Date conversion issues
**Symptom:** Dates don't match even though they look the same

**Solution:**
- THEIR: Must be `YYYYMMDD` (8 digits)
- OUR: Must be `M/D/YYYY` (e.g., `2/24/2027`, not `02/24/2027`)

## Tips

1. **Test with small sample first:** Use 1-2 allegations to verify mappings
2. **Check log file:** Always review `*_matcher_log.txt` for debugging
3. **Verify counterparty codes:** Double-check Column F values match your bank's codes
4. **Date formats matter:** Even a single leading zero can break matching

## Next Steps

After successfully generating `*_matched.txt`:

1. **Upload to Finastra** for auto-matching
2. **If Finastra shows errors:**
   - Export the problematic file again from Finastra
   - Move to **SFT Pairing tab** (the original feature)
   - Process with pairing options to fix OUR TGBV blocks

---

## Technical Details

### Normalization Functions

**`normalize_amount_for_matching(swift_val)`**
- Removes currency prefix
- Converts comma to dot
- Removes trailing separators
- Returns numeric part only

**`csv_date_to_comparable(csv_date)`**
- Converts `M/D/YYYY` → `YYYYMMDD`
- Pads month/day with zeros

**`match_allegation_to_csv_row(allegation, csv_row_cols)`**
- Checks ALL 5 fields must match
- Returns `True` only if perfect match
- First match wins (row marked as used)

### BIC Code → Counterparty Mapping

```python
THEIR_82A_TO_OUR_CPT = {
    "BARCGB5G": "BARNYK",
    "CITIIE2XXXX": "CITIIE2X",
    "MLILGB5XGRC": "MLILGB5X",
    "SOGEFRPPHCM": "SOGEFRPPHCM",
    "DEUTDEFFSIP": "DEUNYK",
}
```

**Note:** Uses substring matching (e.g., `"BARCGB5G" in ":82A:BARCGB5GXXX"`)

---

**TL;DR:**

Upload 3 files → Matcher finds OUR deals that match THEIR allegations → Get `*_matched.txt` → Upload to Finastra. Check log if issues.
