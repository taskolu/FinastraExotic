# SFT Pairing & Bank Template Processor

A specialized desktop application for processing SWIFT financial transaction files (.sft/.stf/.txt) with automated block pairing, bank-specific template transformations, and TGBV filtering.

## Table of Contents
- [Overview](#overview)
- [Features](#features)
- [Installation](#installation)
- [Usage](#usage)
- [Processing Logic](#processing-logic)
- [Bank Templates](#bank-templates)
- [Pairing Logic](#pairing-logic)
- [Output Files](#output-files)
- [Technical Details](#technical-details)
- [Troubleshooting](#troubleshooting)

---

## Overview

This application processes SWIFT message files by:
1. **Pairing blocks** from the same file using customizable matching criteria (:87A: ↔ :82A: + selected fields)
2. **Applying bank-specific templates** to "OUR" TGBV blocks based on "THEIR" block's `:14M:` mode (DISC/CONT)
3. **Smart :30I: trimming** - only trims when THEIR side has trimmed format
4. **Filtering out non-TGBV blocks** to produce clean output
5. **Generating detailed logs** for audit and debugging

**Supported Banks:**
- BARCLAYS (`BARCGB5GXXX`, `BARCGB5G`)
- CITI (`CITIIE2XXXX`)
- MLI (`MLILGB5XGRC`, `MLILGB5X`)
- SOCGEN (`SOGEFRPPHCM`)
- DEUT (`DEUTDEFFSIP`)

---

## Features

### ✅ Drag & Drop Interface
- Intuitive TkinterDnD2-based GUI
- Multi-file processing support
- Real-time status updates

### ✅ Flexible Pairing Options
Choose which fields to use for matching blocks:
- **`:33B:`** Currency & Amount (with flexible numeric comparison) ✅ **Recommended**
- **`:32B:`** Alternative Amount field (with flexible numeric comparison) ✅ **Recommended**
- **`:30X:`** Date field ❌ **Often disabled** (dates drift between OUR/THEIR)
- **`:30F:`** Alternative Date field ❌ **Often disabled**

**Tip:** For MLI/SOCGEN, matching on amounts only (`:33B:` + `:32B:`) works best.

### ✅ Smart Amount Comparison
The system intelligently compares currency amounts, treating `USD50000` and `USD50000,00` as equal by:
- Extracting currency prefix (first 3 alpha chars)
- Normalizing decimal separators (`,` → `.`)
- Handling thousand separators
- Performing float comparison with 0.0001 tolerance

**Examples:**
| Value A       | Value B         | Match? |
|---------------|-----------------|--------|
| `USD50000`    | `USD50000,00`   | ✅ Yes |
| `EUR1234,56`  | `EUR1234.56`    | ✅ Yes |
| `USD50000`    | `EUR50000`      | ❌ No  |

### ✅ Smart :30I: Trimming
**NEW LOGIC:** The application checks THEIR block's `:30I:` format before trimming OUR `:30I:`.

- **If THEIR has trimmed `:30I:`** (e.g., `20240101` - 8 chars) → **Trim OUR :30I:**
- **If THEIR has full `:30I:`** (e.g., `20240101/20240101` - 17 chars) → **Don't trim OUR :30I:**
- **If THEIR has no `:30I:`** → **Don't trim**

This ensures consistency between paired blocks.

---

## Processing Logic

### Step-by-Step Flow

1. **Cross-check banks**: Match `:87A:` (OUR bank) with `:82A:` (THEIR bank)
2. **Check amounts**: Verify `:33B:` and `:32B:` match (if enabled)
3. **Check dates** (optional): Verify `:30X:` and `:30F:` match (if enabled)
4. **Extract THEIR :14M:**: Determine if DISC or CONT mode
5. **Apply template**: Use THEIR mode to transform OUR TGBV block
6. **Smart :30I: handling**: Check THEIR :30I: format before trimming OUR :30I:
7. **Output**: Write transformed TGBV blocks to output file

---

## Bank Templates

### Template Overview

| Bank     | Mode | :14M: | :29O: | :29J: | :14O: | :14N: | :30I: Trim |
|----------|------|-------|-------|-------|-------|-------|------------|
| SOCGEN   | DISC | →DISC | →:29J: trim last4 | ✓ | - | - | Smart |
| SOCGEN   | CONT | - | Remove | - | - | - | - |
| MLI      | DISC | →DISC | Remove | - | +EXPI | - | Smart |
| MLI      | CONT | - | Remove | - | - | +GLOB | - |
| BARCLAYS | DISC | →DISC | →:29J: trim last4 | ✓ | - | - | - |
| BARCLAYS | CONT | - | - | - | - | - | - |
| CITI     | CONT | - | Remove | - | - | - | - |
| CITI     | DISC | (placeholder) | - | - | - | - | - |
| DEUT     | CONT | - | Remove | - | - | +GLOB | Smart |
| DEUT     | DISC | (placeholder) | - | - | - | - | - |

### Detailed Template Specifications

#### SOCGEN DISC
```
Transformations:
1. :14M: → DISC
2. :29O: or :29J: → :29J: with last 4 chars trimmed
   Example: ABCD/12341234 → ABCD/1234
3. :30I: → Trim last 9 chars (ONLY if THEIR has trimmed)

Example:
  Input (OUR):              Input (THEIR):
  :14M:CONT                 :30I:20240101 (trimmed)
  :29O:ABCD/12341234
  :30I:20240101123456789

  Output (OUR):
  :14M:DISC
  :29J:ABCD/1234            ← last 4 trimmed
  :30I:20240101             ← trimmed because THEIR trimmed
```

#### SOCGEN CONT
```
Transformations:
1. Remove all :29O: lines

Example:
  Input:                    Output:
  :29O:ABC/XYZ             (line removed)
  :32B:USD1000             :32B:USD1000
```

#### MLI DISC
```
Transformations:
1. :14M: → DISC
2. Add :14O:EXPI under :14M: (if not already present)
3. Remove all :29O: lines
4. :30I: → Trim last 9 chars (ONLY if THEIR has trimmed)

Example:
  Input (OUR):              Input (THEIR):
  :14M:CONT                 :30I:20240101/20240101 (NOT trimmed)
  :29O:ABC/XYZ
  :30I:20240101123456789

  Output (OUR):
  :14M:DISC
  :14O:EXPI                 ← added
  (29O removed)
  :30I:20240101123456789    ← NOT trimmed because THEIR full
```

#### MLI CONT
```
Transformations:
1. Remove all :29O: lines
2. Add :14N:GLOB under :14M: (if not already present)

Example:
  Input:                    Output:
  :14M:CONT                 :14M:CONT
  :29O:ABC/XYZ              :14N:GLOB     ← added
  :32B:USD1000              (29O removed)
                            :32B:USD1000
```

#### BARCLAYS DISC
```
Transformations:
1. :14M: → DISC
2. :29O: → :29J: with last 4 chars trimmed
   Example: ABCD/12341234 → ABCD/1234

Example:
  Input:                    Output:
  :14M:CONT                 :14M:DISC
  :29O:ABCD/12341234        :29J:ABCD/1234
```

#### BARCLAYS CONT
```
No changes - output identical to input
```

#### CITI CONT
```
Transformations:
1. Remove all :29O: lines
```

#### CITI DISC
```
Placeholder - will be implemented later
```

#### DEUT CONT
```
Transformations:
1. Remove all :29O: lines
2. Add :14N:GLOB under :14M: (if not already present)
3. :30I: → Trim last 9 chars (ONLY if THEIR has trimmed)

Example:
  Input (OUR):              Input (THEIR):
  :14M:CONT                 :30I:20240101 (trimmed)
  :29O:ABC/XYZ
  :30I:20240101123456789

  Output (OUR):
  :14M:CONT
  :14N:GLOB                 ← added
  (29O removed)
  :30I:20240101             ← trimmed because THEIR trimmed
```

#### DEUT DISC
```
Placeholder - will be implemented later
```

---

## Pairing Logic

### Key Construction

Pairing key = `(bank, [33B], [32B], [30X], [30F])` where bracketed fields are optional based on checkboxes.

**Example configuration:**
- `:33B:` ✅
- `:32B:` ✅
- `:30X:` ❌
- `:30F:` ❌

→ Key = `(bank, 33B_value, 32B_value)`

### Matching Algorithm

```
For each OUR block (has :87A:):
    For each THEIR block (has :82A:):
        If already_paired:
            Skip
        If banks_dont_match:
            Skip (OUR bank must equal THEIR bank)
        If enabled fields don't match:
            Skip
        → MATCH found!
        Mark THEIR as used
        Break
```

**First-match wins:** Once a THEIR block is paired, it's marked as used and won't be paired again.

### BIC Code Matching

**OUR side (`:87A:`):**
```
BARCGB5GXXX → BARCLAYS
CITIIE2XXXX → CITI
MLILGB5XGRC → MLI
MLILGB5X    → MLI (broader match)
SOGEFRPPHCM → SOCGEN
DEUTDEFFSIP → DEUT
```

**THEIR side (`:82A:`):**
```
BARCGB5G    → BARCLAYS
CITIIE2XXXX → CITI
MLILGB5XGRC → MLI
MLILGB5X    → MLI (broader match)
SOGEFRPPHCM → SOCGEN
DEUTDEFFSIP → DEUT
```

**Note:** MLI uses broader matching - `MLILGB5X` will match `MLILGB5XXXX`.

---

## Installation

### Prerequisites
- Python 3.7+
- Operating System: Windows, macOS, or Linux

### Dependencies

```bash
pip install tkinterdnd2
```

**Standard library modules included:** `tkinter`, `os`, `sys`, `time`

### Platform-Specific Notes

**macOS:**
```bash
# tkinter pre-installed
pip install tkinterdnd2
```

**Windows:**
```bash
pip install tkinterdnd2
```

**Linux:**
```bash
sudo apt-get install python3-tk
pip install tkinterdnd2
```

---

## Usage

### Running the Application

```bash
python app.py
```

Or make it executable:
```bash
chmod +x app.py
./app.py
```

### Step-by-Step Workflow

1. **Launch** the application
2. **Configure pairing options:**
   - ✅ `:33B:` (recommended)
   - ✅ `:32B:` (recommended)
   - ❌ `:30X:` (dates often drift)
   - ❌ `:30F:` (dates often drift)
3. **Drag and drop** `.sft`, `.stf`, or `.txt` files
4. **Click "Process"**
5. **Review results:**
   - `*_out.<ext>` - processed file
   - `*_log.txt` - detailed log

---

## Output Files

### 1. Processed File: `<original>_out.<ext>`

Contains only TGBV blocks after template transformations.

**Example:**
```
Input:  my_transactions.sft
Output: my_transactions_out.sft
```

### 2. Log File: `<original>_log.txt`

**Sample log structure:**
```
RUN LOG for my_transactions.sft — 2025-10-22 14:35:21
Total blocks detected: 24

BLOCK SUMMARIES:
- idx 0 | :20=TGBV123 | TGBV=True | OUR=BARCLAYS | THEIR=None | 33B=USD50000 | ...
- idx 1 | :20=TGBV123 | TGBV=False | OUR=None | THEIR=BARCLAYS | 33B=USD50000,00 | 14M=DISC
...

PAIRING PHASE — key uses: 33B=True, 32B=True, 30X=False, 30F=False
  THEIR idx 1 :20=TGBV123 | bank=BARCLAYS | 33B=USD50000,00 | ...
  MATCH OUR idx 0(:20=TGBV123) -> THEIR idx 1(:20=TGBV123)
...

TEMPLATE APPLICATION:
  APPLY BARCLAYS DISC to OUR idx 0 (:20=TGBV123) paired with THEIR idx 1
    - :14M: -> DISC
    - 29O -> 29J normalized -> :29J:ABCD/1234
    - SOCGEN DISC: trimmed :30I:=True
...

DROPPED non-TGBV block idx 5 (:20=NONF456)

FINAL: kept=12, dropped(non-TGBV)=12
```

---

## Technical Details

### File Format Support

**Supported Extensions:** `.sft`, `.stf`, `.txt`

**Encoding:**
- Input: UTF-8 with BOM support (`utf-8-sig`)
- Output: UTF-8
- Error handling: Replace invalid characters

### TGBV Detection

A block is TGBV if any line's `:20:` tag value starts with `"TGBV"`:

```python
def _block_is_tgbv(lines):
    for ln in lines:
        v = _tag_value(ln, "20")
        if v is not None:
            return v.lstrip().startswith("TGBV")
    return False
```

### Smart :30I: Trimming Implementation

```python
def should_trim_30I(their_lines):
    """
    Check if THEIR side has trimmed :30I: (length < 15).
    Returns True if we should trim OUR :30I:.
    """
    for ln in their_lines:
        v = _tag_value(ln, "30I")
        if v is not None:
            # Full: "20260204/20260204" (~17 chars)
            # Trimmed: "20260204" (~8 chars)
            return len(v.strip()) < 15
    return False  # Default: don't trim
```

### :29J: Normalization (Corrected Logic)

**OLD (WRONG) implementation:**
```python
# Duplicated then trimmed last 4
"ABCD/12341234" → "ABCD/1234123412341234" → "ABCD/123412341234"
```

**NEW (CORRECT) implementation:**
```python
# Simply trim last 4 characters
"ABCD/12341234" → "ABCD/1234"
```

```python
def normalize_disc_val(val: str) -> str:
    """Simply trim last 4 characters from the value."""
    if not val: return ""
    return val[:-4] if len(val) >= 4 else ""
```

### Tag Parsing

SWIFT tags follow the pattern `:TAG:value`:

```python
def _tag_value(line: str, tag: str):
    s = line.lstrip()
    p = f":{tag}:"
    if s.startswith(p):
        return s[len(p):].rstrip("\r\n")
    return None
```

**Example:**
```
Input:  "  :33B:USD50000\r\n"
Output: "USD50000"
```

---

## Troubleshooting

### Common Issues

#### 1. No pairing matches
**Symptom:** Log shows "NO MATCH for OUR idx X" for all blocks.

**Solution:**
- Verify OUR blocks have `:87A:` and THEIR blocks have `:82A:`
- Check if bank codes are recognized (see BIC Code Matching)
- Disable `:30X:` and `:30F:` (dates often drift)
- Try using only `:33B:` for pairing

#### 2. All blocks dropped
**Symptom:** Output file is empty; log shows "dropped(non-TGBV)=N".

**Solution:**
- Check if input blocks have `:20:` tags starting with `TGBV`
- Review BLOCK SUMMARIES in log file

#### 3. :30I: not trimmed when expected
**Symptom:** OUR :30I: remains full despite THEIR having trimmed format.

**Solution:**
- Check log for "trimmed :30I:=True" or "trimmed :30I:=False"
- Verify THEIR block actually has `:30I:` tag
- Check THEIR :30I: length (< 15 chars = trimmed, >= 15 = full)

#### 4. Template not applied
**Symptom:** Block passed through unchanged despite pairing.

**Solution:**
- Check THEIR block's `:14M:` tag (must be `DISC` or `CONT`)
- Ensure OUR block has `TGBV` in `:20:`
- Review "TEMPLATE APPLICATION:" section in log

---

## Best Practices

### Pairing Recommendations

| Bank Pair        | Recommended Fields           | Notes                          |
|------------------|------------------------------|--------------------------------|
| MLI ↔ MLI        | `:33B:` only                 | Amounts stable, dates drift    |
| SOCGEN ↔ SOCGEN  | `:33B:`, `:32B:`             | Both amounts for safety        |
| BARCLAYS ↔ ANY   | `:33B:`, `:32B:`             | Dates can be unreliable        |
| CITI ↔ ANY       | `:33B:`, `:32B:`             | Avoid date fields              |
| DEUT ↔ ANY       | `:33B:`, `:32B:`             | Avoid date fields              |

### Workflow Tips

1. **Test with small sample first** - Process 1-2 files to verify logic
2. **Review logs carefully** - Watch for "NO MATCH" patterns
3. **Adjust pairing options** - Start with amounts only, add fields if needed
4. **Backup original files** - App doesn't modify originals, but good practice
5. **Batch similar files** - Process all MLI files together, all SOCGEN together

---

## SWIFT Tag Reference

| Tag    | Description                          | Used For                |
|--------|--------------------------------------|-------------------------|
| `:20:` | Transaction Reference Number         | TGBV detection, logging |
| `:87A:`| Our Account (BIC code)               | OUR bank identification |
| `:82A:`| Beneficiary Institution (BIC)        | THEIR bank identification |
| `:14M:`| Transaction Type (DISC/CONT)         | Template mode selection |
| `:14O:`| Additional Information               | MLI DISC (EXPI)         |
| `:14N:`| Additional Information               | MLI/DEUT CONT (GLOB)    |
| `:29O:`| Additional Customer Details          | Removed or normalized   |
| `:29J:`| Additional Customer Details (normalized) | Output for DISC     |
| `:30I:`| Date/Time Indicator                  | Smart trimming logic    |
| `:30X:`| Value Date                           | Pairing (optional)      |
| `:30F:`| Payment Date                         | Pairing (optional)      |
| `:33B:`| Currency & Amount                    | Pairing (primary)       |
| `:32B:`| Currency & Amount (alternative)      | Pairing (secondary)     |

---

## Changelog

### Version 1.1 (2025-10-22)
- ✅ **FIXED :29J: normalization** - Now correctly trims last 4 chars (was duplicating)
- ✅ **NEW: Smart :30I: trimming** - Checks THEIR format before trimming OUR
- ✅ **NEW: SOCGEN CONT** - Remove :29O:
- ✅ **NEW: MLI CONT** - Remove :29O: + add :14N:GLOB
- ✅ **NEW: DEUT CONT** - Remove :29O: + add :14N:GLOB + smart :30I:

### Version 1.0 (Initial)
- ✅ Multi-bank support (SOCGEN, MLI, BARCLAYS, CITI, DEUT)
- ✅ Flexible pairing with selectable fields
- ✅ Smart currency amount comparison
- ✅ DISC/CONT mode detection
- ✅ Comprehensive logging
- ✅ Drag & drop GUI

---

## TL;DR

**Purpose:** Automate SWIFT file processing with bank-specific transformations.

**Key Features:**
- Drag & drop `.sft`/`.stf`/`.txt` files
- Pair OUR/THEIR blocks using `:87A:` ↔ `:82A:` + amounts/dates
- Apply templates based on bank + DISC/CONT mode
- **Smart :30I: trimming** - matches THEIR format
- **Fixed :29J:** - simply trims last 4 (no more duplication)
- Filter out non-TGBV blocks
- Generate detailed logs

**Workflow:**
1. Drop files → 2. Choose pairing (amounts only recommended) → 3. Process → 4. Review `*_out.*` and `*_log.txt`

**New Logic:**
- **:29J: normalization:** `ABCD/12341234` → `ABCD/1234` (trim last 4, don't duplicate)
- **:30I: trimming:** Check THEIR :30I: length first - trim only if they trimmed

**Banks:** BARCLAYS, CITI, MLI, SOCGEN, DEUT
