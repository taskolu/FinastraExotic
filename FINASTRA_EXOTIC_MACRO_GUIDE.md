# Finastra Exotic Option Macro
## User Guide & Technical Documentation

---

## Executive Summary

The Finastra Exotic Option Macro is an automated tool that processes exotic option deals between bank SWIFT messages and Finastra system exports. It reduces manual processing time from hours to minutes while ensuring accuracy in deal matching and template application.

**Key Benefits:**
- **Speed**: Reduces processing time from hours to seconds
- **Accuracy**: Automated matching eliminates human error
- **Visibility**: Clear logging shows matched/unmatched deals with warnings
- **Compliance**: Ensures consistent template application based on bank specifications

---

## Table of Contents

1. [Overview](#overview)
2. [How It Works](#how-it-works)
3. [User Guide](#user-guide)
4. [Technical Details](#technical-details)

---

## Overview

### Purpose

When processing exotic option deals, we receive SWIFT messages from banks that need to be matched against our Finastra system data. The tool automates two critical steps:

1. **Deal Matching**: Matches bank SWIFT messages with our CALL/PUT CSV exports
2. **Template Application**: Applies bank-specific templates (DISC/CONT settings) to matched deals

### Business Value

**Before**: Manual matching took several hours, with risk of errors in:
- Identifying matching deals
- Applying correct templates
- Tracking unmatched deals

**After**: Same process completes in seconds with:
- 100% accurate matching based on multiple criteria
- Automatic template application
- Clear audit trail via detailed logs

---

## How It Works

### Step 1: Deal Matching Logic

The system compares bank SWIFT messages against CALL/PUT files using a **three-pass matching strategy**:

#### Pass 1: Exact Match
Matches when ALL criteria match exactly:
- Party A (Counterparty)
- Call Currency Amount (33B)
- Put Currency Amount (32B)
- Expiration Date (30X)
- Settlement Date (30F)

#### Pass 2: Day/Month Swap Detection
If no exact match, checks if dates have day/month swapped:
- Example: Bank has "7/2/2026", we have "2/7/2026"
- Matches with **warning flag** for manual verification

#### Pass 3: Date Difference Detection (1-3 days)
If still no match, checks for small date differences:
- **Requirement**: ONE date must match exactly
- **Tolerance**: OTHER date can differ by 1-3 days
- Example: Bank has "7/2/2026", we have "7/4/2026" (2-day difference)
- Matches with **warning flag** specifying which date differs and by how many days

#### Direction Handling
- Direction mismatches (Buy vs Sell) are **allowed but flagged**
- These are tracked separately as warnings, not failures
- Enables matching even when direction codes differ between systems

### Step 2: Template Application

After Step 1 matching, remaining unmatched deals go through template processing:

1. **Identifies** bank-specific requirements from SWIFT message fields
2. **Applies** correct Continuous Time Period and Barrier Event Determination Time
3. **Outputs** updated SFT file ready for Finastra upload

#### Bank-Specific Template Transformations

| Bank     | Mode | :14M: Field | :29O: Field | :29J: Field | :14O: Field | :14N: Field | :30I: Trimming |
|----------|------|-------------|-------------|-------------|-------------|-------------|----------------|
| **SOCGEN** | DISC | Change to DISC | Move to :29J: and trim last 4 chars | ✓ Created | - | - | Smart (only if THEIR trimmed) |
| **SOCGEN** | CONT | No change | Remove | - | - | - | No trimming |
| **MLI** | DISC | Change to DISC | Remove | - | Add EXPI | - | Smart (only if THEIR trimmed) |
| **MLI** | CONT | No change | Remove | - | - | Add GLOB | No trimming |
| **BARCLAYS** | DISC | Change to DISC | Move to :29J: and trim last 4 chars | ✓ Created | - | - | No trimming |
| **BARCLAYS** | CONT | No change | No change | - | - | - | No trimming |
| **CITI** | CONT | No change | Remove | - | - | - | No trimming |
| **CITI** | DISC | (Not implemented) | - | - | - | - | - |
| **DEUT** | CONT | No change | Remove | - | - | Add GLOB | Smart (only if THEIR trimmed) |
| **DEUT** | DISC | (Not implemented) | - | - | - | - | - |

**Smart :30I: Trimming Explanation:**
- System checks THEIR block's :30I: field length
- If THEIR :30I: is trimmed (< 15 chars, e.g., "20240101"), then OUR :30I: is also trimmed
- If THEIR :30I: is full (>= 15 chars, e.g., "20240101/20240101"), then OUR :30I: remains unchanged
- This ensures consistency between paired blocks

**:29J: Normalization:**
- Takes value from :29O: field and trims last 4 characters
- Example: ":29O:USNY/10001000" → ":29J:USNY/1000"

---

## User Guide

### Prerequisites

**Required Files for Step 1:**
- `Export_*.sft` - Finastra SWIFT export (all exotic deals)
- `MisysExotic_Call_*.txt` - CALL deals CSV export
- `MisysExotic_Put_*.txt` - PUT deals CSV export

**Required Files for Step 2:**
- `Export_*.sft` - Finastra SWIFT export (unmatched deals only)

### Step 1: Generate Matched TXT

**Purpose**: Match bank SWIFT messages with our CALL/PUT files to extract matching TGBVs.

**Instructions:**

1. **Required Files**:
   - Export all exotic option deals to get `Export_*.sft` file
   - Exotic Call file: `MisysExotic_Call_*.txt`
   - Exotic PUT file: `MisysExotic_Put_*.txt`

2. **Run Matching**:
   - Launch the Finastra Exotic Macro application
   - Drag and drop all 3 files into the **Step 1** drop zone
   - Click **"Generate TXT"**

3. **Review Results**:
   - Click **"View Log"** to see detailed matching report:
     - ✓ Matched deals (green)
     - ⚠ Matched with warnings (yellow) - date swaps, direction mismatches, date differences
     - ✗ Unmatched deals (red)
   - Click **"Copy References"** to copy TGBV reference numbers for matched deals to clipboard
   - Output file saved to: `Desktop\Finastra Output\MisysExotic_Call_*.txt`

4. **Upload to Finastra**:
   - Import the matched output .txt file back into Finastra

### Step 2: Fix DISC/CONT

**Purpose**: Apply bank-specific templates to deals that weren't matched in Step 1.

**Instructions:**

1. **Export Unmatched Deals**:
   - In Finastra, filter for unmatched deals
   - Export these unmatched deals to new `Export_*.sft` file

2. **Run Template Processing**:
   - Drag and drop the SFT file into **Step 2** drop zone
   - Click **"FIX"**
   - System applies appropriate templates based on bank identifiers

3. **Review Results**:
   - Click **"View Log"** to see processing details
   - Status shows how many deals were kept vs. dropped
   - Output file saved to: `Desktop\Finastra Output\`

4. **Upload to Finastra**:
   - Import the processed file back into Finastra

---

## Technical Details

### Matching Criteria

The system compares these SWIFT message fields:

| Field | Description | SWIFT Tag |
|-------|-------------|-----------|
| Party A | Counterparty BIC/Name | :82A: |
| Direction | Buy/Sell | :17V: |
| Call Amount | Call currency amount | :33B: |
| Put Amount | Put currency amount | :32B: |
| Expiry Date | Option expiration date | :30X: |
| Settlement | Final settlement date | :30F: |

### Currency-Aware Matching

The system handles currency amounts intelligently:

- **Normalizes** amounts for comparison (removes commas, spaces)
- **Swaps** currency pairs when needed (e.g., USD/EUR vs EUR/USD)
- **Precision**: Uses exact amount matching (no tolerance)

### Warning Types

| Warning | Meaning | Action Required |
|---------|---------|-----------------|
| Direction Mismatch | Buy/Sell differs | Verify correct direction in system |
| Amounts Swapped | Call/Put amounts reversed | Check if currencies are swapped |
| Dates Swapped | Day/Month reversed | Verify correct date format |
| Date Difference | 1-3 day variance in one date | Confirm correct settlement/expiry date |

### Output Format

**Step 1 Output**: Tab-delimited text file containing matched deals, ready for Finastra import

**Step 2 Output**: SFT file with template modifications applied

**Logs**: Detailed processing logs accessible via "View Log" buttons

---

## File Locations

- **Output Folder**: `Desktop\Finastra Output\`
- **Matched Files**: `MisysExotic_Call_*_matched.txt`
- **Processed Files**: `Export_*_processed.sft`

---

## Support

For questions or issues, contact the development team or refer to the application's Help dialog (Help button in top-right corner).

---

## Version History

**Current Version**: 1.0

**Recent Updates**:
- Three-pass matching strategy (exact → day/month swap → date difference)
- Currency-aware amount matching
- Direction mismatch detection
- Enhanced logging with table view
- TGBV reference copying
- Auto-fit columns for better readability

---

*Document prepared for Finastra Exotic Options processing team*
*Last updated: January 2025*
