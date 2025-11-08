#!/usr/bin/env python3
"""Test script to check if highlights are working"""

# Sample log with direction mismatch
test_log = """CSV MATCHER LOG
Date: 2025-10-29 20:00:00
============================================================

DEALS WITH WARNINGS:
  ✓ Deal #1 (Ref: ABC123 - TGBV 12345) matched to CALL file [⚠ DIRECTION MISMATCH]
     Their: BARCGB5G        | Buy    | 100,000.00      | 50,000.00       | 2/24/2027    | 3/15/2027
     Our:   BARNYK          | Sell   | 100,000.00      | 50,000.00       | 2/24/2027    | 3/15/2027
     ⚠ Warning: :17V:=B but CSV appears to be Sell (amounts swapped)

MATCHED DEALS:
  ✓ Deal #2 (Ref: DEF456 - TGBV 67890) matched to CALL file
     Their: BARCGB5G        | Buy    | 200,000.00      | 75,000.00       | 3/24/2027    | 4/15/2027
     Our:   BARNYK          | Buy    | 200,000.00      | 75,000.00       | 3/24/2027    | 4/15/2027
"""

print("Test log content:")
print(test_log)
print("\n" + "="*60)
print("Parsing test...")

from app_new import LogViewerDialog
from PyQt6.QtWidgets import QApplication
import sys

app = QApplication(sys.argv)
dialog = LogViewerDialog(test_log)
dialog.show()
sys.exit(app.exec())
