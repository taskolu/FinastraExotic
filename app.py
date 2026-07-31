# Core processing logic for SWIFT Processor - No GUI
# GUI implementation is in app_modern.py
import os
import time

SUPPORTED_EXTS = {".sft", ".stf", ".txt"}
CSV_EXTS = {".csv", ".txt"}

# ---------------- Utils ----------------
def derive_output_path(input_path):
    folder, name = os.path.split(input_path)
    base, ext = os.path.splitext(name)
    if ext.lower() not in SUPPORTED_EXTS:
        ext = ".sft"
    return os.path.join(folder, f"{base}_out{ext}")

def derive_log_path(input_path, log_type="sft_processor"):
    """
    Generate log path with distinctive naming.
    log_type: 'csv_matcher' or 'sft_processor'
    """
    folder, name = os.path.split(input_path)
    base, _ = os.path.splitext(name)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    return os.path.join(folder, f"LOG_{log_type}_{base}_{timestamp}.log")

def format_amount(amount_str):
    """Format amount as xxx,xxx.xx (remove currency, add thousand separators)"""
    if not amount_str or amount_str == "N/A":
        return "N/A"

    # Remove currency prefix (e.g., "USD100000" -> "100000")
    import re
    numeric_part = re.sub(r'^[A-Z]{3}', '', amount_str.strip())

    try:
        # Replace comma with dot for decimal (European format: 100000,50 -> 100000.50)
        numeric_part = numeric_part.replace(',', '.')
        # Convert to float
        amount = float(numeric_part)
        # Format with thousand separators and 2 decimals
        return f"{amount:,.2f}"
    except:
        return amount_str

def _eol_of(line: str) -> str:
    if line.endswith("\r\n"): return "\r\n"
    if line.endswith("\n"): return "\n"
    return ""

def _tag_value(line: str, tag: str):
    s = line.lstrip()
    p = f":{tag}:"
    if s.startswith(p):
        return s[len(p):].rstrip("\r\n")
    return None

def _first_value(lines, tag: str):
    for ln in lines:
        v = _tag_value(ln, tag)
        if v is not None:
            return v.strip()
    return None

def _block_is_tgbv(lines):
    for ln in lines:
        v = _tag_value(ln, "20")
        if v is not None:
            return v.lstrip().startswith("TGBV")
    return False

def _safe(s: str) -> str:
    return (s or "").replace("\r", "\\r").replace("\n", "\\n")

# ---------------- CSV Matcher: Map THEIR allegations to OUR deals ----------------

# Map THEIR :82A: BIC codes to OUR CSV Column F counterparty codes
THEIR_82A_TO_OUR_CPT = {
    "BARCGB5G": "BARNYK",
    "CITIIE2XXXX": "CITIIE2X",
    "MLILGB5XGRC": "MLILGB5X",
    "SOGEFRPPHCM": "SOGEFRPPHCM",
    "DEUTDEFFSIP": "DEUNYK",
    "BOFMCAT2FXM": "BMMA",
    "CHASDEFX": "CHASDEFX",
}

def _load_extra_counterparties():
    """
    Merge extra counterparty mappings from counterparties.txt next to the app.
    File format (one mapping per line, '#' starts a comment):
        BIC_IN_82A = CSV_COLUMN_F_CODE
    Example:
        CHASDEFX = CHASDEFX
        RBCAXXXX = RBCA
    Lets new banks be added without touching the code (works for the
    packaged .exe too - just edit the text file and rerun).
    """
    import sys
    if getattr(sys, "frozen", False):
        app_dir = os.path.dirname(sys.executable)  # PyInstaller exe
    else:
        app_dir = os.path.dirname(os.path.abspath(__file__))
    cfg = os.path.join(app_dir, "counterparties.txt")
    if not os.path.exists(cfg):
        return
    try:
        with open(cfg, "r", encoding="utf-8-sig", errors="replace") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                for sep in ("=", "\t", ","):
                    if sep in line:
                        bic, cpt = line.split(sep, 1)
                        bic, cpt = bic.strip().upper(), cpt.strip()
                        if bic and cpt:
                            THEIR_82A_TO_OUR_CPT[bic] = cpt
                        break
    except Exception:
        pass  # a malformed config file must never break processing

_load_extra_counterparties()

def parse_csv_line(line: str):
    """Parse tab-separated CSV line into columns."""
    return line.rstrip("\r\n").split("\t")

def normalize_amount_for_matching(swift_val: str) -> str:
    """
    Normalize SWIFT amount (e.g., EUR185840,71 or USD210000,) to comparable format.
    Returns just the numeric part with dot decimal: 185840.71, 210000
    """
    if not swift_val:
        return ""
    # Remove currency prefix (first 3 alpha chars typically)
    numeric_part = swift_val
    for i, ch in enumerate(swift_val):
        if ch.isdigit() or ch in ",.":
            numeric_part = swift_val[i:]
            break
    # Replace comma with dot
    numeric_part = numeric_part.replace(",", ".")
    # Remove any spaces
    numeric_part = numeric_part.replace(" ", "")
    # Remove trailing zeros and decimal point for comparison (e.g., 100000.00 → 100000)
    numeric_part = numeric_part.rstrip("0").rstrip(".")
    return numeric_part

def normalize_csv_amount(csv_val: str) -> str:
    """
    Normalize CSV amount (e.g., 185840.71 or 210000.00) to comparable format.
    """
    if not csv_val:
        return ""
    # Clean and remove trailing zeros (e.g., 100000.00 → 100000)
    return csv_val.strip().rstrip("0").rstrip(".")

def swift_date_to_csv_date(swift_date: str) -> str:
    """
    Convert SWIFT date format YYYYMMDD to CSV format M/D/YYYY.
    Example: 20270224 -> 2/24/2027
    """
    if not swift_date or len(swift_date) != 8:
        return ""
    try:
        year = swift_date[:4]
        month = swift_date[4:6]
        day = swift_date[6:8]
        # Remove leading zeros
        month = str(int(month))
        day = str(int(day))
        return f"{month}/{day}/{year}"
    except:
        return ""

def csv_date_to_comparable(csv_date: str) -> str:
    """
    Normalize CSV date M/D/YYYY to YYYYMMDD for comparison.
    Example: 2/24/2027 -> 20270224
    """
    if not csv_date:
        return ""
    try:
        parts = csv_date.split("/")
        if len(parts) != 3:
            return ""
        month = parts[0].zfill(2)
        day = parts[1].zfill(2)
        year = parts[2]
        return f"{year}{month}{day}"
    except:
        return ""

def date_difference_days(date1_yyyymmdd: str, date2_yyyymmdd: str) -> int:
    """
    Calculate the absolute difference in days between two dates in YYYYMMDD format.
    Returns the number of days difference, or -1 if parsing fails.
    """
    if not date1_yyyymmdd or not date2_yyyymmdd:
        return -1
    if len(date1_yyyymmdd) != 8 or len(date2_yyyymmdd) != 8:
        return -1

    try:
        from datetime import datetime
        d1 = datetime.strptime(date1_yyyymmdd, "%Y%m%d")
        d2 = datetime.strptime(date2_yyyymmdd, "%Y%m%d")
        return abs((d1 - d2).days)
    except:
        return -1

def parse_their_allegation_block(block_lines):
    """
    Parse a non-TGBV block (THEIR allegation) from SFT file.
    Returns dict with extracted fields: 82A, 33B, 32B, 30X, 30F, 17V, 34B
    """
    data = {
        "82A": None,
        "33B": None,
        "32B": None,
        "30X": None,
        "30F": None,
        "17V": None,
        "20": None,
        "34B": None,  # Their premium
    }

    for ln in block_lines:
        for tag in ["82A", "33B", "32B", "30X", "30F", "17V", "20", "34B"]:
            v = _tag_value(ln, tag)
            if v is not None:
                data[tag] = v.strip()

    return data

def parse_premium_field(prem_str):
    """
    Parse premium field like "USD0," or "AUD1000,"
    Returns: (currency, amount_float)
    Example: "USD0," -> ("USD", 0.0)
            "AUD460475,83" -> ("AUD", 460475.83)
    """
    if not prem_str:
        return None, None

    import re
    # Match currency (3 letters) followed by amount
    match = re.match(r'([A-Z]{3})([0-9,.]+)', prem_str)
    if match:
        ccy = match.group(1)
        amt_str = match.group(2).replace(',', '.')  # Replace comma with dot for decimal
        try:
            amt = float(amt_str)
            return ccy, amt
        except:
            return ccy, None
    return None, None

def swap_day_month(date_str):
    """
    Swap day and month in M/D/YYYY format.
    Example: 3/2/2026 -> 2/3/2026
    """
    if not date_str:
        return ""
    try:
        parts = date_str.split("/")
        if len(parts) != 3:
            return ""
        # Swap month and day
        return f"{parts[1]}/{parts[0]}/{parts[2]}"
    except:
        return ""

def find_match_with_date_difference(allegation, csv_rows, matched_indices, max_days=3):
    """
    Find a match where one date differs by 1-3 days while everything else matches.
    Returns (csv_row, diff_field, diff_days) or (None, None, 0) if no match.
    diff_field: "date1" or "date2" indicating which date has the difference
    """
    their_82a = allegation.get("82A", "")
    our_cpt = None
    for bic, cpt in THEIR_82A_TO_OUR_CPT.items():
        if bic in their_82a:
            our_cpt = cpt
            break

    if not our_cpt:
        return None, None, 0

    their_30x = allegation.get("30X", "")
    their_30f = allegation.get("30F", "")
    their_33b_raw = allegation.get("33B", "")
    their_32b_raw = allegation.get("32B", "")
    their_33b_ccy = extract_currency(their_33b_raw)
    their_32b_ccy = extract_currency(their_32b_raw)
    their_33b_amt = normalize_amount_for_matching(their_33b_raw)
    their_32b_amt = normalize_amount_for_matching(their_32b_raw)

    for csv_idx, csv_row in enumerate(csv_rows):
        if csv_idx in matched_indices or len(csv_row["cols"]) < 15:
            continue

        # Check counterparty
        csv_cpt = csv_row["cols"][5].strip()
        if csv_cpt != our_cpt:
            continue

        # Check amounts by currency
        csv_ccy_j = csv_row["cols"][9].strip() if len(csv_row["cols"]) > 9 else ""
        csv_ccy_k = csv_row["cols"][10].strip() if len(csv_row["cols"]) > 10 else ""
        csv_amt_l = normalize_csv_amount(csv_row["cols"][11].strip())
        csv_amt_m = normalize_csv_amount(csv_row["cols"][12].strip())

        amounts_match = False
        if their_33b_ccy == csv_ccy_j and their_32b_ccy == csv_ccy_k:
            amounts_match = their_33b_amt == csv_amt_l and their_32b_amt == csv_amt_m
        elif their_33b_ccy == csv_ccy_k and their_32b_ccy == csv_ccy_j:
            amounts_match = their_33b_amt == csv_amt_m and their_32b_amt == csv_amt_l

        if not amounts_match:
            continue

        # Check dates - one must match exactly, other can differ by 1-3 days
        csv_date1 = csv_date_to_comparable(csv_row["cols"][13].strip())
        csv_date2 = csv_date_to_comparable(csv_row["cols"][14].strip())

        date1_diff = date_difference_days(their_30x, csv_date1)
        date2_diff = date_difference_days(their_30f, csv_date2)

        # Case 1: date1 matches exactly, date2 differs by 1-3 days
        if their_30x == csv_date1 and 1 <= date2_diff <= max_days:
            return csv_row, "date2", date2_diff

        # Case 2: date2 matches exactly, date1 differs by 1-3 days
        if their_30f == csv_date2 and 1 <= date1_diff <= max_days:
            return csv_row, "date1", date1_diff

    return None, None, 0

def find_closest_match(allegation, csv_rows, matched_indices):
    """
    Find the closest matching CSV row for an unmatched allegation.
    Returns (csv_row, score, reason, is_amount_swap, is_date_swap) or (None, 0, "", False, False) if no reasonable match.
    Score: number of matching fields (0-5)
    is_amount_swap: True if amounts match but are swapped (direction issue)
    is_date_swap: True if dates match when day/month are swapped
    """
    their_82a = allegation.get("82A", "")
    our_cpt = None
    for bic, cpt in THEIR_82A_TO_OUR_CPT.items():
        if bic in their_82a:
            our_cpt = cpt
            break

    if not our_cpt:
        return None, 0, "Unknown counterparty", False, False

    their_30x = allegation.get("30X", "")
    their_30f = allegation.get("30F", "")
    their_33b = normalize_amount_for_matching(allegation.get("33B", ""))
    their_32b = normalize_amount_for_matching(allegation.get("32B", ""))
    their_17v = allegation.get("17V", "")

    best_match = None
    best_score = 0
    best_reason = ""
    is_amount_swap = False
    is_date_swap = False

    for csv_idx, csv_row in enumerate(csv_rows):
        if csv_idx in matched_indices or len(csv_row["cols"]) < 15:
            continue

        score = 0
        reasons = []
        amounts_swapped = False
        dates_swapped = False

        # Check counterparty (Column F)
        csv_cpt = csv_row["cols"][5].strip()
        if csv_cpt == our_cpt:
            score += 2  # Counterparty is most important
            reasons.append("counterparty")

        # Check dates (normal and swapped)
        csv_date1 = csv_date_to_comparable(csv_row["cols"][13].strip())
        csv_date2 = csv_date_to_comparable(csv_row["cols"][14].strip())

        # Convert their dates to M/D/YYYY for swapping
        their_30x_formatted = swift_date_to_csv_date(their_30x)
        their_30f_formatted = swift_date_to_csv_date(their_30f)

        # Try swapped dates (day/month reversed)
        their_30x_swapped = csv_date_to_comparable(swap_day_month(their_30x_formatted))
        their_30f_swapped = csv_date_to_comparable(swap_day_month(their_30f_formatted))

        # Check date1
        if their_30x == csv_date1:
            score += 1
            reasons.append("date1")
        elif their_30x_swapped == csv_date1:
            score += 0.9  # Slightly lower score for swapped dates
            dates_swapped = True

        # Check date2
        if their_30f == csv_date2:
            score += 1
            reasons.append("date2")
        elif their_30f_swapped == csv_date2:
            score += 0.9  # Slightly lower score for swapped dates
            dates_swapped = True

        # Check amounts (either direction)
        csv_amt_l = normalize_csv_amount(csv_row["cols"][11].strip())
        csv_amt_m = normalize_csv_amount(csv_row["cols"][12].strip())

        # Check if amounts match in correct positions
        amt1_correct = their_33b == csv_amt_l
        amt2_correct = their_32b == csv_amt_m
        amt1_swapped = their_33b == csv_amt_m
        amt2_swapped = their_32b == csv_amt_l

        if amt1_correct:
            score += 0.5
            reasons.append("amount1")
        elif amt1_swapped:
            score += 0.4  # Slightly lower score for swapped
            amounts_swapped = True

        if amt2_correct:
            score += 0.5
            reasons.append("amount2")
        elif amt2_swapped:
            score += 0.4  # Slightly lower score for swapped
            amounts_swapped = True

        # Update best if this is better
        if score > best_score:
            best_score = score
            best_match = csv_row
            best_reason = " + ".join(reasons)
            # Only flag as swap if BOTH amounts match but are swapped (not just one or none)
            is_amount_swap = amt1_swapped and amt2_swapped and len(reasons) >= 2  # cpt + dates matched, both amounts swapped
            is_date_swap = dates_swapped

    # Only return if we have at least counterparty match
    if best_score >= 2:
        return best_match, best_score, best_reason, is_amount_swap, is_date_swap

    return None, 0, "No similar deals found", False, False

def extract_currency(amount_str):
    """Extract currency code from amount string (e.g., 'EUR181818,18' -> 'EUR')"""
    if not amount_str:
        return ""
    # Currency is typically first 3 alpha characters
    import re
    match = re.match(r'^([A-Z]{3})', amount_str.strip())
    return match.group(1) if match else ""

def match_allegation_to_csv_row(allegation, csv_row_cols, try_opposite_direction=False):
    """
    Check if THEIR allegation matches OUR CSV row.
    Returns (matched: bool, direction_swapped: bool) tuple.

    Matching logic:
    - Column F (index 5): Counterparty (from 82A mapping)
    - Column J/K (index 9/10): Currencies
    - Column L/M (index 11/12): Amounts
    - Match by CURRENCY, not by position (handles reversed currency pairs)
    - Column N (index 13): Date 1 (from 30X)
    - Column O (index 14): Date 2 (from 30F)
    """
    if len(csv_row_cols) < 15:  # Need at least 15 columns (A-O)
        return False, False

    # Extract THEIR counterparty from 82A
    their_82a = allegation.get("82A", "")
    our_cpt = None
    for bic, cpt in THEIR_82A_TO_OUR_CPT.items():
        if bic in their_82a:
            our_cpt = cpt
            break

    if not our_cpt:
        return False, False  # Unknown counterparty

    # Column F (index 5): Counterparty
    csv_cpt = csv_row_cols[5].strip()
    if csv_cpt != our_cpt:
        return False, False

    # Check dates first (common to both directions)
    their_30x = allegation.get("30X", "")
    csv_date1 = csv_date_to_comparable(csv_row_cols[13].strip())
    if their_30x != csv_date1:
        return False, False

    their_30f = allegation.get("30F", "")
    csv_date2 = csv_date_to_comparable(csv_row_cols[14].strip())
    if their_30f != csv_date2:
        return False, False

    # Extract currencies and amounts from SWIFT
    their_33b_raw = allegation.get("33B", "")
    their_32b_raw = allegation.get("32B", "")
    their_33b_ccy = extract_currency(their_33b_raw)
    their_32b_ccy = extract_currency(their_32b_raw)
    their_33b_amt = normalize_amount_for_matching(their_33b_raw)
    their_32b_amt = normalize_amount_for_matching(their_32b_raw)

    # Extract currencies and amounts from CSV
    csv_ccy_j = csv_row_cols[9].strip() if len(csv_row_cols) > 9 else ""   # Column J
    csv_ccy_k = csv_row_cols[10].strip() if len(csv_row_cols) > 10 else ""  # Column K
    csv_amt_l = normalize_csv_amount(csv_row_cols[11].strip())  # Column L
    csv_amt_m = normalize_csv_amount(csv_row_cols[12].strip())  # Column M

    # Match amounts by currency (not by position)
    # This handles reversed currency pairs (e.g., EUR/USD vs USD/EUR)
    def check_amounts_by_currency():
        """
        Match amounts by currency code, regardless of position.
        Returns True if both amounts match their respective currencies.
        """
        # Try to match :33B: currency with CSV currencies
        if their_33b_ccy == csv_ccy_j and their_32b_ccy == csv_ccy_k:
            # :33B: matches Column J (L), :32B: matches Column K (M)
            return their_33b_amt == csv_amt_l and their_32b_amt == csv_amt_m
        elif their_33b_ccy == csv_ccy_k and their_32b_ccy == csv_ccy_j:
            # :33B: matches Column K (M), :32B: matches Column J (L) - reversed pair
            return their_33b_amt == csv_amt_m and their_32b_amt == csv_amt_l
        else:
            # Currencies don't match at all
            return False

    # Check if amounts match by currency
    if check_amounts_by_currency():
        # Now determine if we should flag as "direction_swapped"
        # Only flag if :17V: doesn't match CSV Column H direction
        their_17v = (allegation.get("17V", "") or "").strip().upper()
        csv_direction = csv_row_cols[7].strip() if len(csv_row_cols) > 7 else ""

        # Convert :17V: to Buy/Sell
        their_direction = "Buy" if their_17v == "B" else ("Sell" if their_17v == "S" else "")

        # Check if directions match
        direction_matches = their_direction == csv_direction

        # Return matched=True, swapped=False (always - currency matching handles the logic)
        return True, False

    return False, False

def process_csv_matcher(sft_path, csv_call_path, csv_put_path):
    """
    Main CSV matcher function.

    1. Parse SFT file for non-TGBV blocks (THEIR allegations)
    2. Parse CSV files (CALL and PUT)
    3. Match allegations to CSV rows
    4. Return matched rows + log
    """
    log = []
    log.append(f"CSV MATCHER LOG")
    log.append(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    log.append(f"=" * 60)
    log.append("")
    log.append("FILES:")
    log.append(f"  Finastra SFT: {os.path.basename(sft_path)}")
    log.append(f"  CALL File:    {os.path.basename(csv_call_path)}")
    log.append(f"  PUT File:     {os.path.basename(csv_put_path)}")
    log.append("")
    log.append("=" * 60)

    # 1. Parse SFT file
    with open(sft_path, "r", encoding="utf-8-sig", errors="replace") as f:
        sft_lines = f.readlines()

    blocks = split_blocks(sft_lines)
    allegations = []

    log.append("")
    log.append("STEP 1: Reading Finastra allegations...")
    for idx, block in enumerate(blocks):
        is_tgbv = _block_is_tgbv(block)
        msg20 = _first_value(block, "20") or ""

        if not is_tgbv:
            allegation = parse_their_allegation_block(block)
            allegations.append(allegation)

    log.append(f"  Found {len(allegations)} allegations to match")
    log.append("")

    # 2. Parse CSV files
    csv_rows = []
    call_count = 0
    put_count = 0

    for csv_path, deal_type in [(csv_call_path, "CALL"), (csv_put_path, "PUT")]:
        with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
            csv_lines = f.readlines()

        for line_num, line in enumerate(csv_lines, 1):
            if not line.strip():
                continue
            cols = parse_csv_line(line)
            csv_rows.append({
                "line": line,
                "cols": cols,
                "type": deal_type,
                "line_num": line_num,
            })
            if deal_type == "CALL":
                call_count += 1
            else:
                put_count += 1

    log.append("STEP 2: Reading CALL & PUT files...")
    log.append(f"  CALL deals: {call_count}")
    log.append(f"  PUT deals:  {put_count}")
    log.append(f"  Total:      {len(csv_rows)}")
    log.append("")

    # 3. Match allegations to CSV rows
    matched_rows = []
    matched_indices = set()
    matched_details = []
    unmatched_details = []
    warning_count = 0  # Track deals with warnings (date swaps, etc)
    matched_tgbv_refs = []  # Track TGBV references from matched CSV rows
    premium_normalized_count = 0  # Track how many deals had premium currency normalized
    premium_changes = []  # Track all premium currency changes for prominent display

    log.append("STEP 3: Matching allegations to deals...")
    for idx, allegation in enumerate(allegations, 1):
        found = False
        direction_swapped = False
        deal_ref = allegation.get("20", "N/A")

        # Extract fields for logging
        their_82a = allegation.get("82A", "N/A")
        their_17v = allegation.get("17V", "N/A")
        their_33b = allegation.get("33B", "N/A")
        their_32b = allegation.get("32B", "N/A")
        their_30x = allegation.get("30X", "N/A")
        their_30f = allegation.get("30F", "N/A")

        # First pass: try normal direction
        for csv_idx, csv_row in enumerate(csv_rows):
            if csv_idx in matched_indices:
                continue

            matched, swapped = match_allegation_to_csv_row(allegation, csv_row["cols"], try_opposite_direction=False)
            if matched:
                # Check and normalize premium currency if both amounts are 0
                their_34b = allegation.get("34B", "")
                their_prem_ccy, their_prem_amt = parse_premium_field(their_34b)

                # Column Q (index 16): Premium currency, Column R (index 17): Premium amount
                our_prem_ccy = csv_row["cols"][16].strip() if len(csv_row["cols"]) > 16 else ""
                our_prem_amt_str = csv_row["cols"][17].strip() if len(csv_row["cols"]) > 17 else "0"

                # Parse our premium amount
                try:
                    our_prem_amt = float(our_prem_amt_str.replace(',', '.')) if our_prem_amt_str else 0.0
                except:
                    our_prem_amt = 0.0

                # If both premiums are 0 and currencies differ, normalize ours to match theirs
                premium_normalized = False
                if their_prem_amt == 0.0 and our_prem_amt == 0.0:
                    if their_prem_ccy and our_prem_ccy and their_prem_ccy != our_prem_ccy:
                        # Normalize our premium currency to match theirs
                        old_prem_ccy = our_prem_ccy
                        csv_row["cols"][16] = their_prem_ccy
                        premium_normalized = True
                        premium_normalized_count += 1

                        # Track this change for prominent display
                        premium_changes.append({
                            "deal_ref": deal_ref,
                            "old_ccy": old_prem_ccy,
                            "new_ccy": their_prem_ccy,
                            "tgbv_ref": csv_row["cols"][0] if len(csv_row["cols"]) > 0 else "N/A"
                        })

                        # Rebuild the line with updated currency
                        csv_row["line"] = "\t".join(csv_row["cols"]) + "\n"

                matched_rows.append(csv_row)
                matched_indices.add(csv_idx)
                found = True
                direction_swapped = swapped
                # Get CSV deal info from Column B (index 1), Column F (index 5), Column H (index 7)
                csv_deal_id = csv_row["cols"][1].strip() if len(csv_row["cols"]) > 1 else "N/A"
                csv_cpt = csv_row["cols"][5].strip() if len(csv_row["cols"]) > 5 else "N/A"
                csv_direction = csv_row["cols"][7].strip() if len(csv_row["cols"]) > 7 else "N/A"  # Column H: Buy/Sell
                csv_amt_l = csv_row["cols"][11].strip() if len(csv_row["cols"]) > 11 else "N/A"
                csv_amt_m = csv_row["cols"][12].strip() if len(csv_row["cols"]) > 12 else "N/A"
                csv_date1 = csv_row["cols"][13].strip() if len(csv_row["cols"]) > 13 else "N/A"
                csv_date2 = csv_row["cols"][14].strip() if len(csv_row["cols"]) > 14 else "N/A"
                # Store TGBV reference
                if csv_deal_id and csv_deal_id != "N/A":
                    matched_tgbv_refs.append(csv_deal_id)

                # Format dates consistently
                their_30x_formatted = swift_date_to_csv_date(their_30x)
                their_30f_formatted = swift_date_to_csv_date(their_30f)

                # Format amounts (remove currency from Their, format both sides)
                their_33b_fmt = format_amount(their_33b)
                their_32b_fmt = format_amount(their_32b)
                csv_amt_l_fmt = format_amount(csv_amt_l)
                csv_amt_m_fmt = format_amount(csv_amt_m)

                # Convert :17V: to Buy/Sell
                their_direction = "Buy" if their_17v == "B" else ("Sell" if their_17v == "S" else their_17v)

                # Simple text format without ASCII art
                log_entry = (
                    f"  ✓ Deal #{idx} (Ref: {deal_ref} - TGBV {csv_deal_id}) matched to {csv_row['type']} file\n"
                    f"     Their: {their_82a[:15]:<15} | {their_direction:<6} | {their_33b_fmt:<15} | {their_32b_fmt:<15} | {their_30x_formatted:<12} | {their_30f_formatted:<12}\n"
                    f"     Our:   {csv_cpt[:15]:<15} | {csv_direction:<6} | {csv_amt_l_fmt:<15} | {csv_amt_m_fmt:<15} | {csv_date1:<12} | {csv_date2:<12}"
                )

                # Add premium normalization note if applicable
                if premium_normalized:
                    log_entry += f"\n     ℹ Premium currency normalized: {old_prem_ccy} → {their_prem_ccy} (both amounts are 0)"

                matched_details.append(log_entry)
                break

        # Second pass: if still not found, try matching with day/month swapped dates
        if not found:
            closest_row, closest_score, closest_reason, is_swap, is_date_swap = find_closest_match(allegation, csv_rows, matched_indices)
            if is_date_swap and closest_row:
                # Found a match where dates have day/month swapped - include it with warning
                csv_idx = csv_rows.index(closest_row)

                # Check and normalize premium currency if both amounts are 0
                their_34b = allegation.get("34B", "")
                their_prem_ccy, their_prem_amt = parse_premium_field(their_34b)
                our_prem_ccy = closest_row["cols"][16].strip() if len(closest_row["cols"]) > 16 else ""
                our_prem_amt_str = closest_row["cols"][17].strip() if len(closest_row["cols"]) > 17 else "0"
                try:
                    our_prem_amt = float(our_prem_amt_str.replace(',', '.')) if our_prem_amt_str else 0.0
                except:
                    our_prem_amt = 0.0

                premium_normalized = False
                if their_prem_amt == 0.0 and our_prem_amt == 0.0:
                    if their_prem_ccy and our_prem_ccy and their_prem_ccy != our_prem_ccy:
                        old_prem_ccy = our_prem_ccy
                        closest_row["cols"][16] = their_prem_ccy
                        premium_normalized = True
                        premium_normalized_count += 1

                        # Track this change for prominent display
                        premium_changes.append({
                            "deal_ref": deal_ref,
                            "old_ccy": old_prem_ccy,
                            "new_ccy": their_prem_ccy,
                            "tgbv_ref": closest_row["cols"][0] if len(closest_row["cols"]) > 0 else "N/A"
                        })

                        closest_row["line"] = "\t".join(closest_row["cols"]) + "\n"

                matched_rows.append(closest_row)
                matched_indices.add(csv_idx)
                found = True

                csv_deal_id = closest_row["cols"][1].strip() if len(closest_row["cols"]) > 1 else "N/A"
                csv_cpt = closest_row["cols"][5].strip() if len(closest_row["cols"]) > 5 else "N/A"
                csv_direction = closest_row["cols"][7].strip() if len(closest_row["cols"]) > 7 else "N/A"  # Column H: Buy/Sell
                # Store TGBV reference
                if csv_deal_id and csv_deal_id != "N/A":
                    matched_tgbv_refs.append(csv_deal_id)
                csv_amt_l = closest_row["cols"][11].strip() if len(closest_row["cols"]) > 11 else "N/A"
                csv_amt_m = closest_row["cols"][12].strip() if len(closest_row["cols"]) > 12 else "N/A"
                csv_date1 = closest_row["cols"][13].strip() if len(closest_row["cols"]) > 13 else "N/A"
                csv_date2 = closest_row["cols"][14].strip() if len(closest_row["cols"]) > 14 else "N/A"
                # Format dates consistently
                their_30x_formatted = swift_date_to_csv_date(their_30x)
                their_30f_formatted = swift_date_to_csv_date(their_30f)

                # Format amounts (remove currency from Their, format both sides)
                their_33b_fmt = format_amount(their_33b)
                their_32b_fmt = format_amount(their_32b)
                csv_amt_l_fmt = format_amount(csv_amt_l)
                csv_amt_m_fmt = format_amount(csv_amt_m)

                # Convert :17V: to Buy/Sell
                their_direction = "Buy" if their_17v == "B" else ("Sell" if their_17v == "S" else their_17v)

                # For date swap, direction should match (no need to invert)
                our_display_direction = csv_direction

                # Increment warning count for date swaps
                warning_count += 1

                log_entry = (
                    f"  ✓ Deal #{idx} (Ref: {deal_ref} - TGBV {csv_deal_id}) matched to {closest_row['type']} file [⚠⚠ DATES SWAPPED]\n"
                    f"     Their: {their_82a[:15]:<15} | {their_direction:<6} | {their_33b_fmt:<15} | {their_32b_fmt:<15} | {their_30x_formatted:<12} | {their_30f_formatted:<12}\n"
                    f"     Our:   {csv_cpt[:15]:<15} | {our_display_direction:<6} | {csv_amt_l_fmt:<15} | {csv_amt_m_fmt:<15} | {csv_date1:<12} | {csv_date2:<12}\n"
                    f"     ⚠⚠ Warning: Day and month are swapped in dates!"
                )
                if premium_normalized:
                    log_entry += f"\n     ℹ Premium currency normalized: {old_prem_ccy} → {their_prem_ccy} (both amounts are 0)"
                matched_details.append(log_entry)

        # Third pass: if still not found, try matching with 1-3 day difference in one date
        if not found:
            date_diff_row, diff_field, diff_days = find_match_with_date_difference(allegation, csv_rows, matched_indices, max_days=3)
            if date_diff_row:
                # Found a match where one date differs by 1-3 days - include it with warning
                csv_idx = csv_rows.index(date_diff_row)

                # Check and normalize premium currency if both amounts are 0
                their_34b = allegation.get("34B", "")
                their_prem_ccy, their_prem_amt = parse_premium_field(their_34b)
                our_prem_ccy = date_diff_row["cols"][16].strip() if len(date_diff_row["cols"]) > 16 else ""
                our_prem_amt_str = date_diff_row["cols"][17].strip() if len(date_diff_row["cols"]) > 17 else "0"
                try:
                    our_prem_amt = float(our_prem_amt_str.replace(',', '.')) if our_prem_amt_str else 0.0
                except:
                    our_prem_amt = 0.0

                premium_normalized = False
                if their_prem_amt == 0.0 and our_prem_amt == 0.0:
                    if their_prem_ccy and our_prem_ccy and their_prem_ccy != our_prem_ccy:
                        old_prem_ccy = our_prem_ccy
                        date_diff_row["cols"][16] = their_prem_ccy
                        premium_normalized = True
                        premium_normalized_count += 1

                        # Track this change for prominent display
                        premium_changes.append({
                            "deal_ref": deal_ref,
                            "old_ccy": old_prem_ccy,
                            "new_ccy": their_prem_ccy,
                            "tgbv_ref": date_diff_row["cols"][0] if len(date_diff_row["cols"]) > 0 else "N/A"
                        })

                        date_diff_row["line"] = "\t".join(date_diff_row["cols"]) + "\n"

                matched_rows.append(date_diff_row)
                matched_indices.add(csv_idx)
                found = True

                csv_deal_id = date_diff_row["cols"][1].strip() if len(date_diff_row["cols"]) > 1 else "N/A"
                csv_cpt = date_diff_row["cols"][5].strip() if len(date_diff_row["cols"]) > 5 else "N/A"
                csv_direction = date_diff_row["cols"][7].strip() if len(date_diff_row["cols"]) > 7 else "N/A"
                # Store TGBV reference
                if csv_deal_id and csv_deal_id != "N/A":
                    matched_tgbv_refs.append(csv_deal_id)
                csv_amt_l = date_diff_row["cols"][11].strip() if len(date_diff_row["cols"]) > 11 else "N/A"
                csv_amt_m = date_diff_row["cols"][12].strip() if len(date_diff_row["cols"]) > 12 else "N/A"
                csv_date1 = date_diff_row["cols"][13].strip() if len(date_diff_row["cols"]) > 13 else "N/A"
                csv_date2 = date_diff_row["cols"][14].strip() if len(date_diff_row["cols"]) > 14 else "N/A"

                # Format dates consistently
                their_30x_formatted = swift_date_to_csv_date(their_30x)
                their_30f_formatted = swift_date_to_csv_date(their_30f)

                # Format amounts
                their_33b_fmt = format_amount(their_33b)
                their_32b_fmt = format_amount(their_32b)
                csv_amt_l_fmt = format_amount(csv_amt_l)
                csv_amt_m_fmt = format_amount(csv_amt_m)

                # Convert :17V: to Buy/Sell
                their_direction = "Buy" if their_17v == "B" else ("Sell" if their_17v == "S" else their_17v)
                our_display_direction = csv_direction

                # Increment warning count
                warning_count += 1

                # Determine which date field differs
                date_field_name = "Settlement" if diff_field == "date2" else "Expiry"

                log_entry = (
                    f"  ✓ Deal #{idx} (Ref: {deal_ref} - TGBV {csv_deal_id}) matched to {date_diff_row['type']} file [⚠ DATE DIFFERENCE]\n"
                    f"     Their: {their_82a[:15]:<15} | {their_direction:<6} | {their_33b_fmt:<15} | {their_32b_fmt:<15} | {their_30x_formatted:<12} | {their_30f_formatted:<12}\n"
                    f"     Our:   {csv_cpt[:15]:<15} | {our_display_direction:<6} | {csv_amt_l_fmt:<15} | {csv_amt_m_fmt:<15} | {csv_date1:<12} | {csv_date2:<12}\n"
                    f"     ⚠ Warning: {date_field_name} date differs by {diff_days} day{'s' if diff_days > 1 else ''}!"
                )
                if premium_normalized:
                    log_entry += f"\n     ℹ Premium currency normalized: {old_prem_ccy} → {their_prem_ccy} (both amounts are 0)"
                matched_details.append(log_entry)

        if not found:
            # Extract counterparty name from 82A for better error messages
            counterparty = "Unknown"
            for bic, cpt in THEIR_82A_TO_OUR_CPT.items():
                if bic in their_82a:
                    counterparty = cpt
                    break

            # Find closest match for suggestion
            closest_row, closest_score, closest_reason, is_swap, is_date_swap = find_closest_match(allegation, csv_rows, matched_indices)

            unmatched_msg = (
                f"  ✗ Deal #{idx} (Ref: {deal_ref}) not matched\n"
                f"      :82A:={their_82a} (maps to: {counterparty}) | :17V:={their_17v} | :33B:={their_33b} | :32B:={their_32b} | :30X:={their_30x} | :30F:={their_30f}"
            )

            if closest_row:
                csv_ref = closest_row["cols"][5].strip() if len(closest_row["cols"]) > 5 else "N/A"
                csv_amt_l = closest_row["cols"][11].strip() if len(closest_row["cols"]) > 11 else "N/A"
                csv_amt_m = closest_row["cols"][12].strip() if len(closest_row["cols"]) > 12 else "N/A"
                csv_date1 = closest_row["cols"][13].strip() if len(closest_row["cols"]) > 13 else "N/A"
                csv_date2 = closest_row["cols"][14].strip() if len(closest_row["cols"]) > 14 else "N/A"

                if is_swap:
                    # Special message for amount swap (direction mismatch)
                    direction_text = "Buy" if their_17v == "B" else "Sell"
                    opposite_dir = "Sell" if their_17v == "B" else "Buy"
                    unmatched_msg += (
                        f"\n      💡 Closest match in {closest_row['type']} - AMOUNTS ARE SWAPPED! (Direction mismatch)\n"
                        f"         CSV Ref: {csv_ref} | Amt L: {csv_amt_l} | Amt M: {csv_amt_m} | Date1: {csv_date1} | Date2: {csv_date2}\n"
                        f"         → Your :33B:={their_33b} matches CSV Amt M (should be Amt L for {direction_text})\n"
                        f"         → Your :32B:={their_32b} matches CSV Amt L (should be Amt M for {direction_text})\n"
                        f"         → Check if :17V: should be '{opposite_dir[0]}' instead of '{their_17v}'"
                    )
                else:
                    # Create visual comparison table
                    # Normalize amounts for comparison
                    their_33b_norm = normalize_amount_for_matching(their_33b)
                    their_32b_norm = normalize_amount_for_matching(their_32b)
                    csv_amt_l_norm = normalize_csv_amount(csv_amt_l)
                    csv_amt_m_norm = normalize_csv_amount(csv_amt_m)

                    # Check matches
                    amt_l_match = their_33b_norm == csv_amt_l_norm
                    amt_m_match = their_32b_norm == csv_amt_m_norm

                    # Check dates
                    their_30x_comp = swift_date_to_csv_date(their_30x)
                    their_30f_comp = swift_date_to_csv_date(their_30f)
                    csv_date1_comp = csv_date_to_comparable(csv_date1)
                    csv_date2_comp = csv_date_to_comparable(csv_date2)

                    date1_match = their_30x_comp == csv_date1_comp
                    date2_match = their_30f_comp == csv_date2_comp

                    # Format dates consistently
                    their_30x_formatted = swift_date_to_csv_date(their_30x)
                    their_30f_formatted = swift_date_to_csv_date(their_30f)

                    # Check if closest match meets minimum criteria (at least 1 amount AND 1 date match)
                    has_amount_match = amt_l_match or amt_m_match
                    has_date_match = date1_match or date2_match

                    if has_amount_match and has_date_match:
                        # Build mismatch indicators
                        mismatches = []
                        if not amt_l_match:
                            mismatches.append("Amount1")
                        if not amt_m_match:
                            mismatches.append("Amount2")
                        if not date1_match:
                            mismatches.append("Expiry")
                        if not date2_match:
                            mismatches.append("Settlement")

                        mismatch_text = ", ".join(mismatches) if mismatches else "Unknown"

                        unmatched_msg += (
                            f"\n      💡 Closest match in {closest_row['type']} file (Mismatch: {mismatch_text}):\n"
                            f"         Their: {their_82a[:15]:<15} | {their_33b:<15} | {their_32b:<15} | {their_30x_formatted:<12} | {their_30f_formatted:<12}\n"
                            f"         Our:   {csv_ref[:15]:<15} | {csv_amt_l:<15} | {csv_amt_m:<15} | {csv_date1:<12} | {csv_date2:<12}"
                        )
                    else:
                        unmatched_msg += f"\n      💡 No similar deals found (no sufficient match)"
            else:
                unmatched_msg += f"\n      💡 {closest_reason}"

            unmatched_details.append(unmatched_msg)

    log.append(f"  Matched:   {len(matched_rows)}")
    log.append(f"  Unmatched: {len(allegations) - len(matched_rows)}")
    log.append("")
    log.append("=" * 60)
    log.append("")

    # Show premium currency changes prominently if any occurred
    if premium_changes:
        log.append("💱 PREMIUM CURRENCY NORMALIZED:")
        log.append("=" * 60)
        log.append(f"  {len(premium_changes)} deal(s) had premium currency changed")
        log.append("  (Both amounts were 0, currency matched to counterparty)")
        log.append("")
        for change in premium_changes:
            log.append(f"  • Deal {change['deal_ref']} (TGBV: {change['tgbv_ref']})")
            log.append(f"    {change['old_ccy']} → {change['new_ccy']}")
        log.append("")
        log.append("=" * 60)
        log.append("")

    # Separate matched deals into mismatches and regular matches
    mismatch_details = [d for d in matched_details if '⚠' in d]
    regular_match_details = [d for d in matched_details if '⚠' not in d]

    # Show mismatches first
    if mismatch_details:
        log.append("DEALS WITH WARNINGS:")
        log.extend(mismatch_details)
        log.append("")

    # Then regular matches
    if regular_match_details:
        log.append("MATCHED DEALS:")
        log.extend(regular_match_details)
        log.append("")

    # Then unmatched
    if unmatched_details:
        log.append("UNMATCHED DEALS:")
        log.extend(unmatched_details)
        log.append("")

    log.append("=" * 60)
    log.append("")
    log.append("SUMMARY:")
    log.append(f"  Total allegations:  {len(allegations)}")
    log.append(f"  Successfully matched: {len(matched_rows)}")
    if warning_count > 0:
        log.append(f"    - {warning_count} with warnings (⚠ date swaps or other issues)")
        log.append(f"    - {len(matched_rows) - warning_count} exact matches")
    if premium_normalized_count > 0:
        log.append(f"    - {premium_normalized_count} with premium currency normalized (ℹ both amounts were 0)")
    log.append(f"  Not matched: {len(allegations) - len(matched_rows)}")
    log.append("")

    # Analyze common issues
    if len(allegations) - len(matched_rows) > 0:
        issue_summary = {}
        unknown_counterparties = set()

        for idx, allegation in enumerate(allegations, 1):
            # Skip if already matched
            if any(idx == i for i, _ in enumerate(allegations, 1) if allegations[i-1] == allegation and any(row for row in matched_rows)):
                continue

            their_82a = allegation.get("82A", "")
            counterparty = None
            for bic, cpt in THEIR_82A_TO_OUR_CPT.items():
                if bic in their_82a:
                    counterparty = cpt
                    break

            if not counterparty:
                unknown_counterparties.add(their_82a)
                continue

            # Check if it's an amount swap or date swap issue
            closest_row, closest_score, closest_reason, is_swap, is_date_swap = find_closest_match(allegation, csv_rows, matched_indices)
            if is_swap:
                key = f"{counterparty}: Amount direction mismatch (Buy/Sell reversed)"
                issue_summary[key] = issue_summary.get(key, 0) + 1
            elif is_date_swap:
                key = f"{counterparty}: Date format issue (day/month swapped in CSV)"
                issue_summary[key] = issue_summary.get(key, 0) + 1

        if issue_summary or unknown_counterparties:
            log.append("COMMON ISSUES DETECTED:")
            for issue, count in sorted(issue_summary.items(), key=lambda x: x[1], reverse=True):
                log.append(f"  • {count} deal{'s' if count > 1 else ''} with {issue}")

            if unknown_counterparties:
                for unk_cpt in unknown_counterparties:
                    log.append(f"  • Unknown counterparty: {unk_cpt}")

            log.append("")
            log.append("SUGGESTED ACTIONS:")
            if issue_summary:
                for issue, count in issue_summary.items():
                    bank = issue.split(":")[0]
                    log.append(f"  • Contact {bank} to verify if {count} deal{'s' if count > 1 else ''} ha{'ve' if count > 1 else 's'} incorrect Buy/Sell direction")
            if unknown_counterparties:
                log.append(f"  • Add counterparty mapping for: {', '.join(unknown_counterparties)}")
            log.append("")

    log.append("Next step: Upload the matched file to Finastra")
    log.append("=" * 60)

    return matched_rows, log, warning_count, matched_tgbv_refs

def save_matched_csv(matched_rows, output_path):
    """Save matched CSV rows to output file (tab-separated)."""
    with open(output_path, "w", encoding="utf-8", errors="replace") as f:
        for row in matched_rows:
            f.write(row["line"])

# ---------------- Bank maps (incl. broader MLI) ----------------
OUR_87A_MAP = {
    "BARCGB5GXXX": "BARCLAYS",
    "CITIIE2XXXX": "CITI",
    "MLILGB5XGRC": "MLI",
    "MLILGB5X":    "MLI",   # broader match
    "SOGEFRPPHCM": "SOCGEN",
    "DEUTDEFFSIP": "DEUT",
    "CHASDEFX":    "CHASE",  # matches CHASDEFXXXX too (substring)
    "BOFMCAT2FXM": "BMO",    # Bank of Montreal
}
THEIR_82A_MAP = {
    "BARCGB5G":    "BARCLAYS",
    "CITIIE2XXXX": "CITI",
    "MLILGB5XGRC": "MLI",
    "MLILGB5X":    "MLI",   # broader match
    "SOGEFRPPHCM": "SOCGEN",
    "DEUTDEFFSIP": "DEUT",
    "CHASDEFX":    "CHASE",
    "BOFMCAT2FXM": "BMO",
}

def bank_from_87A(lines):
    for ln in lines:
        v = _tag_value(ln, "87A")
        if v:
            vs = v.strip()
            for code, bank in OUR_87A_MAP.items():
                if code in vs:
                    return bank, code
    return None, None

def bank_from_82A(lines):
    for ln in lines:
        v = _tag_value(ln, "82A")
        if v:
            vs = v.strip()
            for code, bank in THEIR_82A_MAP.items():
                if code in vs:
                    return bank, code
    return None, None

def mode_from_14M(lines):
    for ln in lines:
        v = _tag_value(ln, "14M")
        if v:
            t = v.strip().upper()
            if "DISC" in t: return "DISC"
            if "CONT" in t: return "CONT"
    return None

# ---------------- Amount comparator (NEW) ----------------
def _equal_currency_amounts(a: str, b: str) -> bool:
    """
    Compare currency+amount values, treating 'USD50000' == 'USD50000,00' etc.
    - Does not modify original strings.
    - Attempts to parse currency prefix (first 3 letters) and numeric part.
    - Falls back to comparing stripped strings if parsing fails.
    """
    if a is None or b is None:
        return False

    a = a.strip()
    b = b.strip()
    if not a or not b:
        return False

    # Try to extract currency prefix (first contiguous alpha chars, usually 3)
    def split_currency_amount(s):
        s = s.strip()
        # find first digit index
        first_digit = None
        for i, ch in enumerate(s):
            if ch.isdigit():
                first_digit = i
                break
        if first_digit is None:
            # no digits - return full as currency, empty amount
            return s.upper(), ""
        prefix = s[:first_digit].upper()
        amount = s[first_digit:].strip()
        return prefix, amount

    pa, aa = split_currency_amount(a)
    pb, ab = split_currency_amount(b)

    # if both have alphabetic currency prefixes and prefixes differ -> not equal
    if pa and pb and any(ch.isalpha() for ch in pa) and any(ch.isalpha() for ch in pb):
        if pa != pb:
            return False

    # Normalize amounts: remove spaces, replace comma with dot, remove thousands separators (dots if used)
    def normalize_amount_str(s):
        s = s.strip()
        # replace comma with dot for decimal
        s = s.replace(",", ".")
        # remove any char except digits and dot and minus
        cleaned = "".join(ch for ch in s if ch.isdigit() or ch == "." or ch == "-")
        if cleaned == "":
            return None
        # If there are multiple dots, assume thousand separators and remove all but last
        if cleaned.count(".") > 1:
            parts = cleaned.split(".")
            cleaned = "".join(parts[:-1]) + "." + parts[-1]
        return cleaned

    na = normalize_amount_str(aa)
    nb = normalize_amount_str(ab)

    # If either failed to produce numeric-looking string, fall back to compare ignoring a trailing ',00'
    if na is None or nb is None:
        def strip_trailing_comma00(x):
            x = x.strip()
            if x.endswith(",00"):
                return x[:-3]
            if x.endswith(",0"):
                return x[:-2]
            if x.endswith(".00"):
                return x[:-3]
            return x
        return strip_trailing_comma00(a) == strip_trailing_comma00(b)

    try:
        fa = float(na)
        fb = float(nb)
        return abs(fa - fb) < 0.0001
    except Exception:
        # final fallback: strip trailing ,00/.00 and compare
        def strip_trailing_zero_decimal(x):
            x = x.strip()
            if x.endswith(",00"):
                return x[:-3]
            if x.endswith(".00"):
                return x[:-3]
            return x
        return strip_trailing_zero_decimal(a) == strip_trailing_zero_decimal(b)

# ---------------- Normalizers ----------------
def normalize_disc_val(val: str) -> str:
    """
    Simply trim last 4 characters from the value.
    Example: ABCD/12341234 -> ABCD/1234
    """
    if not val: return ""
    return val[:-4] if len(val) >= 4 else ""

def convert_29_to_29J_normalized(line: str, bank: str, mode: str):
    """
    For BARCLAYS DISC and SOCGEN DISC:
      - If :29O: (and for SOCGEN also :29J:) -> force :29J: with normalized right value.
    """
    s = line.lstrip()
    indent = line[:len(line)-len(s)]
    eol = _eol_of(line)
    def convert_body(tag_prefix):
        body = s[len(tag_prefix):].rstrip("\r\n")
        left, right = "", body.strip()
        if "/" in body:
            left, r = body.split("/", 1)
            left = left.strip()
            right = r.strip()
        new_right = normalize_disc_val(right)
        if left:
            return f"{indent}:29J:{left}/{new_right}{eol}"
        else:
            return f"{indent}:29J:{new_right}{eol}"

    if bank in ("BARCLAYS", "CHASE", "BMO") and mode == "DISC":
        if s.startswith(":29O:"):
            return convert_body(":29O:")
        return line

    if bank == "SOCGEN" and mode == "DISC":
        if s.startswith(":29O:"):
            return convert_body(":29O:")
        if s.startswith(":29J:"):
            return convert_body(":29J:")
        return line

    return line

def trim_30I_last9(line: str):
    """Trim last 9 chars from :30I: value (only when it's in the full 'date1/date2' paired format)."""
    s = line.lstrip()
    indent = line[:len(line)-len(s)]
    eol = _eol_of(line)
    if s.startswith(":30I:"):
        body = s[len(":30I:"):].rstrip("\r\n")
        if "/" in body and len(body) >= 9:
            trimmed = body[:-9]
        else:
            # Already short/trimmed - leave unchanged to avoid producing an empty value
            trimmed = body
        return f"{indent}:30I:{trimmed}{eol}"
    return line

def should_trim_30I(their_lines):
    """
    Check if THEIR side has trimmed :30I: (length < 18).
    Returns True if we should trim OUR :30I:.
    """
    for ln in their_lines:
        v = _tag_value(ln, "30I")
        if v is not None:
            # If their :30I: is already short (trimmed), return True
            # Full format is typically ~17-18 chars like "20260204/20260204"
            # Trimmed is ~8 chars like "20260204"
            return len(v.strip()) < 15
    return False  # Default: don't trim if we can't find :30I:

# ---------------- Templates ----------------
def tpl_socgen_disc(lines, log, their_lines=None):
    """SOCGEN DISC: 14M->DISC, 29O/29J->29J trim last4, conditionally trim :30I:"""
    # Check if THEIR side has trimmed :30I:
    trim_30i = should_trim_30I(their_lines) if their_lines else False

    out = []
    for ln in lines:
        s = ln.lstrip()
        if _tag_value(ln, "14M") is not None:
            indent = ln[:len(ln)-len(s)]
            out.append(f"{indent}:14M:DISC{_eol_of(ln)}")
            log.append("    - :14M: -> DISC")
            continue
        if s.startswith(":29O:") or s.startswith(":29J:"):
            before = ln.rstrip("\r\n")
            after = convert_29_to_29J_normalized(ln, "SOCGEN", "DISC").rstrip("\r\n")
            out.append(after + _eol_of(ln))
            if before != after:
                log.append(f"    - 29O/29J normalized -> {after}")
            else:
                log.append("    - 29O/29J unchanged")
            continue
        if s.startswith(":30I:") and trim_30i:
            before = ln.rstrip("\r\n")
            after = trim_30I_last9(ln).rstrip("\r\n")
            out.append(after + _eol_of(ln))
            if before != after:
                log.append(f"    - 30I trim last9 (THEIR has trimmed) -> {after}")
            else:
                log.append("    - 30I unchanged")
            continue
        out.append(ln)
    log.append(f"    - SOCGEN DISC: trimmed :30I:={trim_30i}")
    return out

def tpl_socgen_cont(lines, log):
    """SOCGEN CONT: Remove :29O:"""
    out = []
    removed = 0
    for ln in lines:
        if _tag_value(ln, "29O") is not None:
            removed += 1
            log.append(f"    - removed :29O: line")
            continue
        out.append(ln)
    log.append(f"    - SOCGEN CONT: removed {removed} line(s) of :29O:")
    return out

def tpl_mli_disc(lines, log, their_lines=None):
    """MLI DISC: 14M->DISC, add 14O:EXPI, remove 29O, conditionally trim :30I:"""
    # Pre-scan to avoid duplicate :14O:EXPI
    has_14o_expi = any((_tag_value(ln, "14O") or "").strip().upper() == "EXPI" for ln in lines)
    out, inserted_14o = [], False
    removed = 0

    # Check if THEIR side has trimmed :30I:
    trim_30i = should_trim_30I(their_lines) if their_lines else False

    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        # (1) :14M: -> DISC & (2) add :14O:EXPI under first 14M if not already present
        if _tag_value(ln, "14M") is not None:
            out.append(f"{indent}:14M:DISC{eol}")
            if not has_14o_expi and not inserted_14o:
                out.append(f"{indent}:14O:EXPI{eol}")
                inserted_14o = True
                has_14o_expi = True
                log.append("    - :14M: -> DISC and inserted :14O:EXPI under it")
            else:
                log.append("    - :14M: -> DISC (no new :14O:EXPI inserted)")
            continue

        # (3) remove :29O:
        if s.startswith(":29O:"):
            removed += 1
            log.append(f"    - removed :29O: line")
            continue

        # (4) Conditionally trim :30I: (only if THEIR has trimmed)
        if s.startswith(":30I:") and trim_30i:
            before = ln.rstrip("\r\n")
            after = trim_30I_last9(ln).rstrip("\r\n")
            out.append(after + _eol_of(ln))
            if before != after:
                log.append(f"    - 30I trim last9 (THEIR has trimmed) -> {after}")
            else:
                log.append("    - 30I unchanged")
            continue

        out.append(ln)
    log.append(f"    - MLI DISC: removed {removed} :29O:, trimmed :30I:={trim_30i}")
    return out

def tpl_mli_cont(lines, log):
    """MLI CONT: Remove :29O: and add :14N:GLOB under :14M:"""
    # Pre-scan to avoid duplicate :14N:GLOB
    has_14n_glob = any((_tag_value(ln, "14N") or "").strip().upper() == "GLOB" for ln in lines)
    out, inserted_14n = [], False
    removed = 0

    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        # (1) Add :14N:GLOB under first :14M: if not already present
        if _tag_value(ln, "14M") is not None:
            out.append(ln)
            if not has_14n_glob and not inserted_14n:
                out.append(f"{indent}:14N:GLOB{eol}")
                inserted_14n = True
                has_14n_glob = True
                log.append("    - inserted :14N:GLOB under :14M:")
            continue

        # (2) Remove :29O:
        if s.startswith(":29O:"):
            removed += 1
            log.append(f"    - removed :29O: line")
            continue

        out.append(ln)

    log.append(f"    - MLI CONT: removed {removed} line(s) of :29O:, inserted :14N:GLOB={inserted_14n}")
    return out

def tpl_barclays_disc(lines, log):
    out = []
    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)
        if _tag_value(ln, "14M") is not None:
            out.append(f"{indent}:14M:DISC{eol}")
            log.append("    - :14M: -> DISC")
            continue
        if s.startswith(":29O:"):
            before = ln.rstrip("\r\n")
            after = convert_29_to_29J_normalized(ln, "BARCLAYS", "DISC").rstrip("\r\n")
            out.append(after + _eol_of(ln))
            if before != after:
                log.append(f"    - 29O -> 29J normalized -> {after}")
            else:
                log.append("    - 29O unchanged")
            continue
        out.append(ln)
    return out

def tpl_barclays_cont(lines, log):
    log.append("    - BARCLAYS CONT: no changes")
    return list(lines)

def tpl_deut_disc(lines, log, their_lines=None):
    """
    DEUT DISC: 14M->DISC, force 14O:SERS (DEUT's raw booking export always
    ships with :14O:EXPI baked in, but every DEUT confirmation on the wire
    uses SERS - confirmed against ~150 live DEUT DISC confirmations, none
    of which used EXPI), remove 29O, conditionally trim :30I:.
    """
    has_14o = any(_tag_value(ln, "14O") is not None for ln in lines)
    out, inserted_14o = [], False
    removed = 0

    # Check if THEIR side has trimmed :30I:
    trim_30i = should_trim_30I(their_lines) if their_lines else False

    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        # (1) :14M: -> DISC & (2) insert :14O:SERS under it if not already present
        if _tag_value(ln, "14M") is not None:
            out.append(f"{indent}:14M:DISC{eol}")
            if not has_14o and not inserted_14o:
                out.append(f"{indent}:14O:SERS{eol}")
                inserted_14o = True
                has_14o = True
                log.append("    - :14M: -> DISC and inserted :14O:SERS under it")
            else:
                log.append("    - :14M: -> DISC")
            continue

        # (2b) force any existing :14O: value to SERS (raw export often ships EXPI)
        v14o = _tag_value(ln, "14O")
        if v14o is not None:
            current = v14o.strip().upper()
            if current != "SERS":
                out.append(f"{indent}:14O:SERS{eol}")
                log.append(f"    - :14O: {current} -> SERS")
            else:
                out.append(ln)
            continue

        # (3) remove :29O:
        if s.startswith(":29O:"):
            removed += 1
            log.append(f"    - removed :29O: line")
            continue

        # (4) Conditionally trim :30I: (only if THEIR has trimmed)
        if s.startswith(":30I:") and trim_30i:
            before = ln.rstrip("\r\n")
            after = trim_30I_last9(ln).rstrip("\r\n")
            out.append(after + _eol_of(ln))
            if before != after:
                log.append(f"    - 30I trim last9 (THEIR has trimmed) -> {after}")
            else:
                log.append("    - 30I unchanged")
            continue

        out.append(ln)

    log.append(f"    - DEUT DISC: removed {removed} :29O:, inserted :14O:SERS={inserted_14o}, trimmed :30I:={trim_30i}")
    return out

def tpl_deut_cont(lines, log, their_lines=None):
    """DEUT CONT: Remove :29O:, add :14N:GLOB, conditionally trim :30I:"""
    # Pre-scan to avoid duplicate :14N:GLOB
    has_14n_glob = any((_tag_value(ln, "14N") or "").strip().upper() == "GLOB" for ln in lines)
    out, inserted_14n = [], False
    removed = 0

    # Check if THEIR side has trimmed :30I:
    trim_30i = should_trim_30I(their_lines) if their_lines else False

    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        # (1) Add :14N:GLOB under first :14M: if not already present
        if _tag_value(ln, "14M") is not None:
            out.append(ln)
            if not has_14n_glob and not inserted_14n:
                out.append(f"{indent}:14N:GLOB{eol}")
                inserted_14n = True
                has_14n_glob = True
                log.append("    - inserted :14N:GLOB under :14M:")
            continue

        # (2) Remove :29O:
        if s.startswith(":29O:"):
            removed += 1
            log.append(f"    - removed :29O: line")
            continue

        # (3) Conditionally trim :30I: (only if THEIR has trimmed)
        if s.startswith(":30I:") and trim_30i:
            before = ln.rstrip("\r\n")
            after = trim_30I_last9(ln).rstrip("\r\n")
            out.append(after + _eol_of(ln))
            if before != after:
                log.append(f"    - 30I trim last9 (THEIR has trimmed) -> {after}")
            else:
                log.append("    - 30I unchanged")
            continue

        out.append(ln)

    log.append(f"    - DEUT CONT: removed {removed} :29O:, inserted :14N:GLOB={inserted_14n}, trimmed :30I:={trim_30i}")
    return out

def tpl_citi_cont(lines, log):
    out = []
    removed = 0
    for ln in lines:
        if _tag_value(ln, "29O") is not None:
            removed += 1
            continue
        out.append(ln)
    log.append(f"    - CITI CONT: removed {removed} line(s) of :29O:")
    return out

def tpl_citi_disc(lines, log):
    log.append("    - CITI DISC: (placeholder)")
    return list(lines)

def tpl_chase_disc(lines, log, their_lines=None):
    """
    CHASE DISC (built from Finastra field-matching screen evidence):
      - :14M: -> DISC
      - :29O:USNY/10001000 -> :29J:USNY/1000 (trim last 4)
      - conditionally trim :30I: (when THEIR side has single-date format)
      - :84A: align branch suffix to THEIR (CHASDEFXXXX -> CHASDEFX)
    """
    trim_30i = should_trim_30I(their_lines) if their_lines else False
    their_84a = _first_value(their_lines, "84A") if their_lines else None

    out = []
    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        if _tag_value(ln, "14M") is not None:
            out.append(f"{indent}:14M:DISC{eol}")
            log.append("    - :14M: -> DISC")
            continue

        if s.startswith(":29O:"):
            before = ln.rstrip("\r\n")
            after = convert_29_to_29J_normalized(ln, "CHASE", "DISC").rstrip("\r\n")
            out.append(after + eol)
            log.append(f"    - 29O -> 29J normalized -> {after}" if before != after else "    - 29O unchanged")
            continue

        if s.startswith(":30I:") and trim_30i:
            before = ln.rstrip("\r\n")
            after = trim_30I_last9(ln).rstrip("\r\n")
            out.append(after + eol)
            log.append(f"    - 30I trim last9 (THEIR has trimmed) -> {after}" if before != after else "    - 30I unchanged")
            continue

        # Align :84A: branch suffix with THEIR (e.g. CHASDEFXXXX -> CHASDEFX)
        v84 = _tag_value(ln, "84A")
        if v84 is not None and their_84a:
            ours = v84.strip()
            if ours != their_84a and ours.startswith(their_84a):
                out.append(f"{indent}:84A:{their_84a}{eol}")
                log.append(f"    - :84A: {ours} -> {their_84a} (aligned to THEIR)")
                continue

        out.append(ln)

    log.append(f"    - CHASE DISC: trimmed :30I:={trim_30i}")
    return out

def tpl_chase_cont(lines, log, their_lines=None):
    """
    CHASE CONT (built from Finastra's field-matching screen for TGBV 974000,
    which reported exactly two mismatches against Chase's confirmation):
      - remove :29O: - Chase sends CONT with an empty Continuous Time Period,
        so ours must be absent too (same as SOCGEN/CITI/MLI/DEUT CONT)
      - :84A: align branch suffix to THEIR (CHASDEFXXXX -> CHASDEFX)
    :30I: is deliberately left alone: both sides carry the full
    'tradeDate/expiryDate' window and it already matches.
    """
    their_84a = _first_value(their_lines, "84A") if their_lines else None
    out, removed = [], 0

    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        # (1) remove :29O: (THEIR Continuous Time Period is empty)
        if s.startswith(":29O:"):
            removed += 1
            log.append("    - removed :29O: line")
            continue

        # (2) Align :84A: branch suffix with THEIR (e.g. CHASDEFXXXX -> CHASDEFX)
        v84 = _tag_value(ln, "84A")
        if v84 is not None and their_84a:
            ours = v84.strip()
            if ours != their_84a and ours.startswith(their_84a):
                out.append(f"{indent}:84A:{their_84a}{eol}")
                log.append(f"    - :84A: {ours} -> {their_84a} (aligned to THEIR)")
                continue

        out.append(ln)

    log.append(f"    - CHASE CONT: removed {removed} :29O:")
    return out

def tpl_bmo_disc(lines, log, their_lines=None):
    """
    BMO DISC (derived from BOFMCAT2FXM confirmations 1366272-1 / 1366274-1 ...):
      - :14M: -> DISC
      - :29O:USNY/10001000 -> :29J:USNY/1000 (trim last 4)
      - :30I: left alone: BMO confirms the full 'expiry/expiry' pair, identical
        to ours, so should_trim_30I() correctly declines to trim it
      - :84A: already identical on both sides, nothing to align
    """
    trim_30i = should_trim_30I(their_lines) if their_lines else False
    out = []
    for ln in lines:
        s = ln.lstrip()
        indent = ln[:len(ln)-len(s)]
        eol = _eol_of(ln)

        if _tag_value(ln, "14M") is not None:
            out.append(f"{indent}:14M:DISC{eol}")
            log.append("    - :14M: -> DISC")
            continue

        if s.startswith(":29O:"):
            before = ln.rstrip("\r\n")
            after = convert_29_to_29J_normalized(ln, "BMO", "DISC").rstrip("\r\n")
            out.append(after + eol)
            log.append(f"    - 29O -> 29J normalized -> {after}" if before != after else "    - 29O unchanged")
            continue

        if s.startswith(":30I:") and trim_30i:
            before = ln.rstrip("\r\n")
            after = trim_30I_last9(ln).rstrip("\r\n")
            out.append(after + eol)
            log.append(f"    - 30I trim (THEIR has trimmed) -> {after}" if before != after else "    - 30I unchanged")
            continue

        out.append(ln)

    log.append(f"    - BMO DISC: trimmed :30I:={trim_30i}")
    return out

def tpl_bmo_cont(lines, log):
    log.append("    - BMO CONT: no changes (no reference sample yet)")
    return list(lines)

def apply_bank_template(lines, bank: str, mode: str, log, their_lines=None):
    """Route to appropriate bank template with optional their_lines for smart :30I: trimming."""
    if bank == "SOCGEN":
        return tpl_socgen_disc(lines, log, their_lines) if mode == "DISC" else tpl_socgen_cont(lines, log)
    if bank == "MLI":
        return tpl_mli_disc(lines, log, their_lines) if mode == "DISC" else tpl_mli_cont(lines, log)
    if bank == "BARCLAYS":
        return tpl_barclays_disc(lines, log) if mode == "DISC" else tpl_barclays_cont(lines, log)
    if bank == "DEUT":
        return tpl_deut_disc(lines, log, their_lines) if mode == "DISC" else tpl_deut_cont(lines, log, their_lines)
    if bank == "CITI":
        return tpl_citi_disc(lines, log) if mode == "DISC" else tpl_citi_cont(lines, log)
    if bank == "CHASE":
        return tpl_chase_disc(lines, log, their_lines) if mode == "DISC" else tpl_chase_cont(lines, log, their_lines)
    if bank == "BMO":
        return tpl_bmo_disc(lines, log, their_lines) if mode == "DISC" else tpl_bmo_cont(lines, log)
    log.append("    - UNKNOWN bank: no changes")
    return list(lines)

# ---------------- Block splitting ----------------
def split_blocks(lines):
    """
    Return blocks; each block includes its closing '-' line (when present).
    """
    blocks, buf = [], []
    for ln in lines:
        buf.append(ln)
        if ln.strip() == "-":
            blocks.append(buf); buf = []
    if buf:
        blocks.append(buf)
    return blocks

# ---------------- Pairing across blocks ----------------
def parse_block_meta(block):
    """
    Returns a dict with parsed meta for pairing and template application.
    """
    if block and block[-1].strip() == "-":
        body = block[:-1]
        enddash = block[-1]
    else:
        body = block[:]
        enddash = None

    meta = {
        "lines": block,
        "body": body,
        "enddash": enddash,
        "is_tgbv": _block_is_tgbv(body),
        "our_bank": bank_from_87A(body)[0],
        "their_bank": bank_from_82A(body)[0],
        "v33b": _first_value(body, "33B"),
        "v32b": _first_value(body, "32B"),
        "v30x": _first_value(body, "30X"),
        "v30f": _first_value(body, "30F"),
        "mode_14m": mode_from_14M(body),
        "msg20": _first_value(body, "20") or "",
    }
    return meta

def _values_match(tag, our_val, their_val):
    """
    Wrapper for comparing values used in the pairing key.
    For 33B/32B use flexible numeric comparison (tolerant to trailing ,00).
    Otherwise do exact string compare (safe on None).
    """
    if tag in ("33B", "32B"):
        return _equal_currency_amounts(our_val, their_val)
    # default: compare stripped strings
    return (our_val or "").strip() == (their_val or "").strip()

def pair_blocks(metas, use33b, use32b, use30x, use30f, log):
    """
    Build pairs by selectable key:
      key = (bank, [33B], [32B], [30X], [30F]) depending on checkboxes.
    Returns list of (our_idx, their_idx or None).

    NOTE: this implementation uses _values_match(...) rather than strict tuple equality,
    so :33B: and :32B: comparisons tolerate missing ',00' on either side.
    """

    # Build list of their-side entries to search (store index + meta)
    their_entries = []
    for i, m in enumerate(metas):
        if m["their_bank"]:
            their_entries.append((i, m))

    pairs = []
    used_theirs = set()
    for i, our in enumerate(metas):
        if not our["our_bank"]:
            continue

        # Collect every still-unused THEIR entry that satisfies the selected key
        candidates = []
        for j, their in their_entries:
            if j in used_theirs:
                continue
            # bank must match exactly
            if (our["our_bank"] or "") != (their["their_bank"] or ""):
                continue

            # check optional fields according to flags
            ok = True
            if use33b:
                if not _values_match("33B", our.get("v33b"), their.get("v33b")):
                    ok = False
            if ok and use32b:
                if not _values_match("32B", our.get("v32b"), their.get("v32b")):
                    ok = False
            if ok and use30x:
                if not _values_match("30X", our.get("v30x"), their.get("v30x")):
                    ok = False
            if ok and use30f:
                if not _values_match("30F", our.get("v30f"), their.get("v30f")):
                    ok = False

            if ok:
                candidates.append(j)

        chosen = None
        if len(candidates) == 1:
            # Unambiguous - identical to the original first-match behaviour
            chosen = candidates[0]
        elif candidates:
            # Several THEIR blocks are indistinguishable on the selected key
            # (banks often send a strip of deals sharing the same amounts and
            # differing only by expiry). Taking the first one can bind OUR deal
            # to the wrong tenor, so break the tie on the dates. If no candidate
            # agrees on the dates, fall back to the original first-match pick.
            narrowed = [
                j for j in candidates
                if _values_match("30X", our.get("v30x"), metas[j].get("v30x"))
                and _values_match("30F", our.get("v30f"), metas[j].get("v30f"))
            ]
            if not narrowed:
                narrowed = [
                    j for j in candidates
                    if _values_match("30X", our.get("v30x"), metas[j].get("v30x"))
                ]
            chosen = narrowed[0] if narrowed else candidates[0]

            our_ref = our["msg20"] or "N/A"
            if narrowed:
                log.append(
                    f"  ℹ Ambiguous key for OUR :20:={our_ref}: {len(candidates)} candidates "
                    f"with identical amounts -> resolved on expiry :30X:={_safe(our.get('v30x'))} "
                    f"(THEIR :20:={metas[chosen]['msg20'] or 'N/A'})"
                )
            else:
                log.append(
                    f"  ⚠ Ambiguous key for OUR :20:={our_ref}: {len(candidates)} candidates "
                    f"with identical amounts and none matching expiry :30X:={_safe(our.get('v30x'))} "
                    f"-> kept first (THEIR :20:={metas[chosen]['msg20'] or 'N/A'})"
                )

        if chosen is not None:
            used_theirs.add(chosen)

        pairs.append((i, chosen))
    return pairs

# ---------------- Main processing ----------------
def process_blocks(blocks, use33b=True, use32b=True, use30x=False, use30f=False, input_name_for_log=""):
    """
    Phase 1: pair and apply templates to OUR TGBV blocks (using THEIR :14M:).
    Phase 2: drop non-TGBV blocks.
    """
    log = []
    log.append("SFT PROCESSOR LOG")
    log.append(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    log.append("=" * 60)
    log.append("")
    log.append("FILE:")
    log.append(f"  {input_name_for_log}")
    log.append(f"  Total blocks: {len(blocks)}")
    log.append("")

    metas = [parse_block_meta(b) for b in blocks]

    # Count TGBV blocks
    tgbv_count = sum(1 for m in metas if m['is_tgbv'])
    log.append(f"STEP 1: Analyzing blocks...")
    log.append(f"  TGBV blocks (ours):     {tgbv_count}")
    log.append(f"  Non-TGBV blocks (bank): {len(blocks) - tgbv_count}")
    log.append("")

    # Pair
    log.append("STEP 2: Pairing blocks...")
    pairs = pair_blocks(metas, use33b, use32b, use30x, use30f, log)
    matched_pairs = sum(1 for _, j in pairs if j is not None)
    log.append(f"  Paired:   {matched_pairs}")
    log.append(f"  Unpaired: {len(pairs) - matched_pairs}")
    log.append("")

    # Apply templates to OUR TGBV blocks based on THEIR 14M
    log.append("STEP 3: Applying bank templates...")
    applied_count = 0
    skipped_count = 0

    for i, j in pairs:
        if j is None:
            continue
        our = metas[i]; their = metas[j]
        our_ref = our["msg20"] or "N/A"
        their_ref = their["msg20"] or "N/A"

        if not our["is_tgbv"]:
            skipped_count += 1
            continue
        bank_our = our["our_bank"]; bank_their = their["their_bank"]
        if not bank_our or not bank_their or bank_our != bank_their:
            log.append(
                f"  ⚠ Skipped (bank mismatch):\n"
                f"      OUR :20:={our_ref} | :87A:={bank_our} | :33B:={_safe(our['v33b'])} | :32B:={_safe(our['v32b'])}\n"
                f"      THEIR :20:={their_ref} | :82A:={bank_their} | :33B:={_safe(their['v33b'])} | :32B:={_safe(their['v32b'])}"
            )
            skipped_count += 1
            continue
        mode = their["mode_14m"]
        if mode not in ("DISC", "CONT"):
            log.append(
                f"  ⚠ Skipped (invalid mode):\n"
                f"      OUR :20:={our_ref} | THEIR :20:={their_ref} | :14M:={mode}"
            )
            skipped_count += 1
            continue

        # Apply
        log.append(
            f"  ✓ Applied {bank_our} {mode} template:\n"
            f"      OUR :20:={our_ref} | :87A:={bank_our} | :33B:={_safe(our['v33b'])} | :32B:={_safe(our['v32b'])} | :30X:={_safe(our['v30x'])} | :30F:={_safe(our['v30f'])}\n"
            f"      THEIR :20:={their_ref} | :82A:={bank_their} | :14M:={mode} | :33B:={_safe(their['v33b'])} | :32B:={_safe(their['v32b'])}"
        )
        applied_count += 1
        body = our["body"]; enddash = our["enddash"]
        their_body = their["body"]
        body2 = apply_bank_template(body, bank_our, mode, log, their_lines=their_body)
        metas[i]["lines"] = body2 + ([enddash] if enddash is not None else [])

    log.append(f"  Templates applied: {applied_count}")
    if skipped_count > 0:
        log.append(f"  Skipped: {skipped_count}")
    log.append("")

    # Finalize — keep only TGBV blocks
    final_blocks = []
    dropped = 0
    for idx, m in enumerate(metas):
        if m["is_tgbv"]:
            final_blocks.append(m["lines"])
        else:
            dropped += 1

    log.append("STEP 4: Finalizing output...")
    log.append(f"  Kept (TGBV):    {len(final_blocks)}")
    log.append(f"  Dropped (bank): {dropped}")
    log.append("")
    log.append("=" * 60)
    log.append("PROCESSING COMPLETE")
    log.append("Next step: Save the output file")

    return final_blocks, log

# ---------------- File processing ----------------
def process_file(path, use33b=True, use32b=True, use30x=False, use30f=False):
    from pathlib import Path

    with open(path, "r", encoding="utf-8-sig", errors="replace") as f:
        lines = f.readlines()

    blocks = split_blocks(lines)
    final_blocks, log_lines = process_blocks(
        blocks,
        use33b=use33b, use32b=use32b, use30x=use30x, use30f=use30f,
        input_name_for_log=os.path.basename(path)
    )

    out_lines = []
    for blk in final_blocks:
        out_lines.extend(blk)

    # Create output folder on Desktop (same as Step 1)
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r'Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders')
        desktop_path = Path(winreg.QueryValueEx(key, 'Desktop')[0])
        winreg.CloseKey(key)
    except:
        desktop_path = Path.home() / "Desktop"

    output_folder = desktop_path / "Finastra Output"
    output_folder.mkdir(parents=True, exist_ok=True)

    # Generate output filename
    base_name = os.path.basename(path)
    name_without_ext, ext = os.path.splitext(base_name)
    if ext.lower() not in SUPPORTED_EXTS:
        ext = ".sft"
    out_path = str(output_folder / f"{name_without_ext}_OUTPUT{ext}")

    with open(out_path, "w", encoding="utf-8", errors="replace") as f:
        f.writelines(out_lines)

    # No longer saving log to disk - return it for viewing in app
    kept = len(final_blocks)
    total = len(blocks)
    return out_path, log_lines, {"kept_blocks": kept, "dropped_blocks": total - kept}
