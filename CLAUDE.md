# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Finastra Exotic Options SWIFT Processor** - A dual-mode desktop application for financial operations:

1. **Step 1 (SFT Processor)**: Processes SWIFT MT306 message files, matching and transforming transaction blocks with bank-specific templates
2. **Step 2 (CSV Matcher)**: Reconciles SWIFT allegations against internal CSV deal files, with automated matching across three passes

The application successfully matched 69 deals in 1 minute during production demo.

## Running the Application

```bash
# Launch GUI
python app_new.py

# Backend processing only (no GUI)
python app.py
```

**Dependencies:**
```bash
pip install PyQt6
```

No requirements.txt exists - only PyQt6 is needed beyond standard library.

## Architecture

### File Structure

- **`app.py`** (1712+ lines): Core processing engine for both Step 1 and Step 2
  - SFT/SWIFT file processing (block pairing, template application)
  - CSV matching algorithm (three-pass matching strategy)
  - All business logic resides here

- **`app_new.py`**: PyQt6 GUI frontend
  - Clean modern design with drag-and-drop
  - Calls `process_file()` for Step 1, `process_csv_matcher()` for Step 2
  - Log viewer with table formatting
  - No processing logic - pure presentation layer

- **`generate_pdf.py`**: ReportLab script to generate PDF documentation from markdown
- **`test_highlights.py`**: GUI testing utilities
- **`FINASTRA_EXOTIC_MACRO_GUIDE.pdf`**: User documentation created for management
- **`README.md`**: Comprehensive technical documentation

### Separation of Concerns

**Backend (app.py)** handles:
- File parsing (SWIFT blocks, CSV rows)
- Matching algorithms (exact, date swap, date difference)
- Template transformations (bank-specific DISC/CONT modes)
- Premium currency normalization
- Log generation

**Frontend (app_new.py)** handles:
- File selection and drag-and-drop
- Progress display
- Log viewing (table format with color coding)
- User settings (pairing options via checkboxes)

## Step 1: SFT Processor

### Purpose
Match OUR blocks (`:87A:`) with THEIR blocks (`:82A:`) from the same SWIFT file, apply bank-specific templates based on DISC/CONT mode.

### Key Concepts

**Bank Identification:**
- OUR: `:87A:` tag → `BARCGB5GXXX`, `CITIIE2XXXX`, `MLILGB5XGRC`, etc.
- THEIR: `:82A:` tag → `BARCGB5G`, `MLILGB5X`, etc.
- See `THEIR_82A_TO_OUR_CPT` dict (line ~78) for BIC mappings

**Template Modes:**
- `:14M:DISC` → Discontinuation template (trim `:29O:` to `:29J:`, add fields)
- `:14M:CONT` → Continuation template (remove `:29O:`, add `:14N:GLOB`)

**Smart :30I: Trimming:**
- Check THEIR block's `:30I:` length
- If < 15 chars (trimmed like `20240101`) → trim OUR `:30I:` too
- If >= 15 chars (full like `20240101/20240101`) → keep OUR `:30I:` full

**Template Functions:**
- `apply_socgen_disc()`, `apply_socgen_cont()` (lines ~1100+)
- `apply_mli_disc()`, `apply_mli_cont()`
- `apply_barclays_disc()`, `apply_citi_cont()`, `apply_deut_cont()`

## Step 2: CSV Matcher

### Purpose
Match SWIFT allegations (non-TGBV blocks from `.sft` files) against internal deal records (`.csv` files). Update CSV with matched references and generate reconciliation report.

### Three-Pass Matching Strategy

**Pass 1: Exact Match**
- Counterparty matches (`:82A:` BIC → CSV Column F)
- Amounts match (`:33B:`, `:32B:` → CSV Columns L, M with currency check)
- Dates match (`:30X:`, `:30F:` → CSV Columns N, O in M/D/YYYY format)
- See `match_allegation_to_csv_row()` (line ~300+)

**Pass 2: Date Swap Match**
- If Pass 1 fails, try swapping day/month in CSV dates
- Detects common data entry errors (e.g., 3/2/2026 vs 2/3/2026)
- Logs warning: `⚠⚠ Warning: Day and month are swapped in dates!`
- See `find_closest_match()` (line ~400+)

**Pass 3: Date Difference Match (1-3 days)**
- If Pass 2 fails, allow 1-3 day difference in ONE date only
- Other date must match exactly
- Amounts and counterparty must still match exactly
- Logs warning: `⚠ Warning: Date differs by X day(s)`
- See `find_match_with_date_difference()` (line ~238+)

### Premium Currency Normalization

**NEW FEATURE** (added after demo):
- When a deal matches AND both premium amounts are 0 (THEIR `:34B:`, OUR Column R)
- BUT premium currencies differ (THEIR `:34B:` currency vs OUR Column Q)
- Automatically normalize OUR currency to match THEIRS
- Update CSV Column Q (index 16)
- Track in `premium_changes[]` list and log prominently

**Implementation:**
- `parse_premium_field()` (line ~199): Parses `:34B:` like `"AUD0,"` → `("AUD", 0.0)`
- Normalization logic in all 3 passes (lines ~634, ~715, ~793)
- Prominent log section: `"💱 PREMIUM CURRENCY NORMALIZED:"` (line ~952)

**Log Display:**
```
💱 PREMIUM CURRENCY NORMALIZED:
============================================================
  2 deal(s) had premium currency changed
  (Both amounts were 0, currency matched to counterparty)

  • Deal TGBV123 (TGBV: 36230550-5368532730167-1)
    USD → AUD
  • Deal TGBV456 (TGBV: HH_82168570)
    GBP → EUR
```

### CSV Format (Tab-Separated)

Critical columns (0-indexed):
- **Column 0**: TGBV Reference (e.g., `36230550-5368532730167-1`)
- **Column 1**: Deal ID
- **Column 5 (F)**: Counterparty (e.g., `BARNYK`, `MLILGB5X`)
- **Column 7 (H)**: Direction (`Buy`/`Sell`)
- **Column 9 (J)**: Currency 1
- **Column 10 (K)**: Currency 2
- **Column 11 (L)**: Amount 1
- **Column 12 (M)**: Amount 2
- **Column 13 (N)**: Date 1 (M/D/YYYY format)
- **Column 14 (O)**: Date 2 (M/D/YYYY format)
- **Column 16 (Q)**: Premium Currency ← **MODIFIED by normalization**
- **Column 17 (R)**: Premium Amount

### Output Files

**Step 1:**
- `<input>_out.<ext>`: Transformed TGBV blocks only
- `LOG_sft_processor_<base>_<timestamp>.log`: Detailed pairing log

**Step 2:**
- `<csv>_matched.csv`: Updated CSV with matched allegations
- `LOG_csv_matcher_<base>_<timestamp>.log`: Match details, warnings, summary

## Key Functions Reference

### Matching & Normalization
- `match_allegation_to_csv_row()` (~line 300): Core matching logic
- `normalize_amount_for_matching()` (~line 91): SWIFT amount normalization
- `normalize_csv_amount()` (~line 112): CSV amount normalization
- `swift_date_to_csv_date()` (~line 121): Date format conversion
- `date_difference_days()` (~line 157): Calculate day difference

### Data Parsing
- `parse_their_allegation_block()` (~line 175): Extract SWIFT fields
- `parse_premium_field()` (~line 199): Parse premium currency/amount
- `parse_csv_line()` (~line 87): Tab-separated parsing
- `_tag_value()` (~line 51): Extract SWIFT tag values

### Matching Helpers
- `find_closest_match()` (~line 400): Pass 2 date swap detection
- `find_match_with_date_difference()` (~line 238): Pass 3 fuzzy date matching
- `swap_day_month()` (~line 222): Date component swap

### Template Application
- `apply_socgen_disc()`, `apply_mli_disc()`, etc. (~line 1100+)
- `should_trim_30I()`: Smart trimming decision
- `normalize_disc_val()`: `:29J:` normalization (trim last 4 chars)

### I/O
- `process_file()`: Main entry for Step 1
- `process_csv_matcher()`: Main entry for Step 2
- `save_matched_csv()`: Write updated CSV with matched flags

## Important Implementation Details

### Amount Comparison
- Handles European format (`100000,50` → `100000.50`)
- Strips currency prefix (`USD50000` → `50000`)
- Removes trailing zeros (`50000.00` → `50000`)
- Float comparison accounts for decimal variations

### Date Comparison
- SWIFT format: `YYYYMMDD` (e.g., `20270224`)
- CSV format: `M/D/YYYY` (e.g., `2/24/2027`)
- Conversion handles leading zero removal (`02` → `2`)

### Premium Normalization Rules
**ONLY normalize when ALL conditions true:**
1. Deal successfully matched (amounts, dates, counterparty)
2. THEIR premium amount = 0 (from `:34B:`)
3. OUR premium amount = 0 (from CSV Column R)
4. Currencies differ (`:34B:` currency ≠ CSV Column Q)

**Never normalize when:**
- Either amount is non-zero
- Currencies already match
- Deal not matched

### Log File Structure
1. **STEP 3**: Real-time matching progress
2. **Premium Currency Normalized Section**: Prominent list of all currency changes
3. **DEALS WITH WARNINGS**: Date swaps, date differences
4. **MATCHED DEALS**: Clean exact matches
5. **UNMATCHED DEALS**: With failure reasons
6. **SUMMARY**: Counts, statistics, common issues

## Common Development Tasks

### Adding a New Bank Template

1. Add BIC mapping to `THEIR_82A_TO_OUR_CPT` (~line 78)
2. Create template function (e.g., `apply_newbank_disc()`)
3. Update bank detection logic in main processing loop
4. Add test cases and update README.md

### Modifying Matching Logic

**Critical:** Changes to matching must be applied in ALL THREE PASSES:
- Pass 1: Exact match (~line 617)
- Pass 2: Date swap (~line 700)
- Pass 3: Date difference (~line 778)

Example: Premium normalization is implemented identically in all 3 locations.

### Adding New CSV Columns

Update these sections:
- Column index constants (document in comments)
- `parse_csv_line()` if delimiter changes
- Match validation in `match_allegation_to_csv_row()`
- Log formatting for new fields

## Testing Notes

- Test with small sample files first (1-2 blocks/deals)
- Check logs for `NO MATCH`, `⚠ Warning`, `ℹ Premium` indicators
- Verify CSV updates don't break tab structure
- Test all three matching passes independently
- Confirm premium normalization only when both amounts = 0

## Documentation

See `FINASTRA_EXOTIC_MACRO_GUIDE.pdf` for user-facing documentation with:
- Executive summary and benefits
- Step-by-step user guide
- Matching criteria tables
- Warning types and troubleshooting
- Before/after examples
