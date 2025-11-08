#!/usr/bin/env python3
"""
SWIFT Processor - Modern Clean Design
"""

import os
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QMessageBox, QScrollArea, QDialog, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QStyledItemDelegate
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QRect
from PyQt6.QtGui import QFont, QIcon, QDragEnterEvent, QDropEvent, QPalette, QColor, QPainter, QPen

# Import processing functions
sys.path.insert(0, os.path.dirname(__file__))
from app import process_csv_matcher, save_matched_csv, process_file


class BorderDelegate(QStyledItemDelegate):
    """Custom delegate to draw thick borders after 'Our' rows"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.separator_rows = set()  # Rows that need thick bottom border

    def paint(self, painter, option, index):
        # IMPORTANT: Don't modify option.palette or backgroundBrush
        # Let the default paint handle the background colors we set via setBackground()
        super().paint(painter, option, index)

        # Only draw the thick border line - don't touch backgrounds
        if index.row() in self.separator_rows:
            painter.save()
            pen = QPen(QColor('#495057'))  # Dark gray color
            pen.setWidth(3)  # Thick border
            painter.setPen(pen)
            # Draw line at bottom of cell
            painter.drawLine(
                option.rect.bottomLeft(),
                option.rect.bottomRight()
            )
            painter.restore()


class LogViewerDialog(QDialog):
    """Log viewer window with table view"""
    def __init__(self, log_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Processing Log")
        self.setMinimumSize(1000, 700)
        self.resize(1100, 800)  # Start with larger size

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 15, 10, 15)  # Reduced side margins
        layout.setSpacing(10)

        # Title
        title = QLabel("Processing Details")
        title.setFont(QFont('Segoe UI', 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #667eea;")
        layout.addWidget(title)

        # Parse log text into table data
        table_data = self.parse_log_to_table(log_text)

        # Create table
        self.table = QTableWidget()
        self.table.setFont(QFont('Segoe UI', 9))

        # Create and set custom delegate for borders
        self.border_delegate = BorderDelegate(self.table)
        self.table.setItemDelegate(self.border_delegate)

        self.populate_table(table_data)

        # Note: Don't set background-color in QTableWidget::item stylesheet
        # as it will override cell-specific background colors set via setBackground()
        self.table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                gridline-color: #dee2e6;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #dee2e6;
            }
            QHeaderView::section {
                background-color: #667eea;
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
            }
        """)

        # Disable alternating row colors so our custom colors show
        self.table.setAlternatingRowColors(False)
        layout.addWidget(self.table)

        # Close button
        close_btn = QPushButton("Close")
        close_btn.setFont(QFont('Segoe UI', 10))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        close_btn.setFixedHeight(38)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #667eea;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 24px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #5568d3;
            }
        """)
        layout.addWidget(close_btn)

    def parse_log_to_table(self, log_text):
        """Parse log text into structured table data"""
        rows = []
        lines = log_text.split('\n')

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            # Skip header lines and separators
            if not line or line.startswith('=') or line.startswith('CSV MATCHER') or \
               line.startswith('Date:') or line.startswith('FILES:') or \
               line.startswith('STEP') or line.startswith('Matched:') or \
               line.startswith('Unmatched:') or line.startswith('SUMMARY:') or \
               line.startswith('Total allegations') or line.startswith('Successfully matched') or \
               line.startswith('Not matched') or line.startswith('-') or \
               line.startswith('Next step') or line.startswith('COMMON ISSUES') or \
               line.startswith('SUGGESTED ACTIONS') or line == 'MATCHED DEALS:' or \
               line == 'UNMATCHED DEALS:' or line == 'DEALS WITH WARNINGS:' or line == '(none)':
                i += 1
                continue

            # Parse matched deals (✓)
            if line.startswith('✓ Deal'):
                # Extract deal number and reference
                # Format: "✓ Deal #X (Ref: THEIR_REF - TGBV TGBV_REF)"
                ref_match = line.split('(Ref:')[1].split(')')[0] if '(Ref:' in line else ''
                # Split on " - TGBV " to separate their ref from TGBV ref
                if ' - TGBV ' in ref_match:
                    their_ref = ref_match.split(' - TGBV ')[0].strip()
                    tgbv_ref = ref_match.split(' - TGBV ')[1].strip()
                else:
                    their_ref = ref_match.strip()
                    tgbv_ref = 'N/A'

                # Check for warnings
                status = "✓ Matched"
                warning_comment = ""
                if '[⚠ DIRECTION MISMATCH]' in line:
                    status = "⚠ Direction Mismatch"
                elif '[⚠⚠ AMOUNTS SWAPPED]' in line:
                    status = "⚠⚠ Amounts Swapped"
                elif '[⚠⚠ DATES SWAPPED]' in line:
                    status = "⚠⚠ Dates Swapped"
                elif '[⚠ DATE DIFFERENCE]' in line:
                    status = "⚠ Date Difference"

                # Parse Their and Our lines
                i += 1
                their_line = lines[i].strip() if i < len(lines) else ''
                i += 1
                our_line = lines[i].strip() if i < len(lines) else ''

                # Check for warning comment line (comes after Their/Our lines)
                i += 1
                next_line = lines[i].strip() if i < len(lines) else ''
                if next_line.startswith('⚠'):
                    warning_comment = next_line.replace('⚠⚠', '').replace('⚠', '').replace('Warning:', '').strip()
                else:
                    i -= 1  # Back up if not a warning line

                # Extract data from Their line (now includes direction)
                their_parts = their_line.replace('Their:', '').strip().split('|')
                their_cpt = their_parts[0].strip() if len(their_parts) > 0 else ''
                their_direction = their_parts[1].strip() if len(their_parts) > 1 else ''
                their_amt1 = their_parts[2].strip() if len(their_parts) > 2 else ''
                their_amt2 = their_parts[3].strip() if len(their_parts) > 3 else ''
                their_date1 = their_parts[4].strip() if len(their_parts) > 4 else ''
                their_date2 = their_parts[5].strip() if len(their_parts) > 5 else ''

                # Extract data from Our line (now includes direction)
                our_parts = our_line.replace('Our:', '').strip().split('|')
                our_cpt = our_parts[0].strip() if len(our_parts) > 0 else ''
                our_direction = our_parts[1].strip() if len(our_parts) > 1 else ''
                our_amt1 = our_parts[2].strip() if len(our_parts) > 2 else ''
                our_amt2 = our_parts[3].strip() if len(our_parts) > 3 else ''
                our_date1 = our_parts[4].strip() if len(our_parts) > 4 else ''
                our_date2 = our_parts[5].strip() if len(our_parts) > 5 else ''

                # Determine comment based on status
                if warning_comment:
                    comments = warning_comment
                elif status == "⚠ Direction Mismatch":
                    comments = "Direction mismatch"
                elif status == "⚠⚠ Amounts Swapped":
                    comments = "Amounts swapped"
                elif status == "⚠⚠ Dates Swapped":
                    comments = "Dates swapped"
                elif status == "⚠ Date Difference":
                    comments = "Date difference detected"
                else:
                    comments = ""

                # Add two rows: one for Their, one for Our
                rows.append({
                    'status': status,
                    'side': 'Their',
                    'reference': their_ref,
                    'direction': their_direction,
                    'counterparty': their_cpt,
                    'amount1': their_amt1,
                    'amount2': their_amt2,
                    'expiry': their_date1,
                    'settlement': their_date2,
                    'comments': comments,
                    # Store for comparison
                    'their_data': (their_cpt, their_direction, their_amt1, their_amt2, their_date1, their_date2)
                })
                rows.append({
                    'status': status,  # Keep status for second row too
                    'side': 'Our',
                    'reference': tgbv_ref,  # Just the TGBV number without "TGBV" prefix since it's already in the log
                    'direction': our_direction,
                    'counterparty': our_cpt,
                    'amount1': our_amt1,
                    'amount2': our_amt2,
                    'expiry': our_date1,
                    'settlement': our_date2,
                    'comments': comments,
                    # Store for comparison
                    'our_data': (our_cpt, our_direction, our_amt1, our_amt2, our_date1, our_date2),
                    'their_data': (their_cpt, their_direction, their_amt1, their_amt2, their_date1, their_date2)
                })

            # Parse unmatched deals (✗)
            elif line.startswith('✗ Deal'):
                # Extract reference
                ref = line.split('(Ref:')[1].split(')')[0].strip() if '(Ref:' in line else ''

                # Extract details from next line (format: :82A:=XXX | :17V:=X | :33B:=XXX | :32B:=XXX | :30X:=XXX | :30F:=XXX)
                i += 1
                direction = '-'
                counterparty = 'No match'
                amount1 = '-'
                amount2 = '-'
                expiry = '-'
                settlement = '-'

                if i < len(lines):
                    detail_line = lines[i].strip()
                    # Parse pipe-separated fields
                    if '|' in detail_line:
                        parts = detail_line.split('|')
                        for part in parts:
                            part = part.strip()
                            if ':82A:=' in part:
                                # Extract counterparty from mapping
                                bic_code = part.split(':82A:=')[1].strip()
                                # Extract just the first word/code for display
                                counterparty = bic_code.split()[0] if bic_code else 'Unknown'
                            elif ':17V:=' in part:
                                direction_code = part.split(':17V:=')[1].strip()
                                direction = 'Buy' if direction_code == 'B' else ('Sell' if direction_code == 'S' else direction_code)
                            elif ':33B:=' in part:
                                amount1 = part.split(':33B:=')[1].strip()
                            elif ':32B:=' in part:
                                amount2 = part.split(':32B:=')[1].strip()
                            elif ':30X:=' in part:
                                # Convert SWIFT date to readable format
                                swift_date = part.split(':30X:=')[1].strip()
                                if len(swift_date) == 8:
                                    try:
                                        expiry = f"{int(swift_date[4:6])}/{int(swift_date[6:8])}/{swift_date[:4]}"
                                    except:
                                        expiry = swift_date
                                else:
                                    expiry = swift_date
                            elif ':30F:=' in part:
                                # Convert SWIFT date to readable format
                                swift_date = part.split(':30F:=')[1].strip()
                                if len(swift_date) == 8:
                                    try:
                                        settlement = f"{int(swift_date[4:6])}/{int(swift_date[6:8])}/{swift_date[:4]}"
                                    except:
                                        settlement = swift_date
                                else:
                                    settlement = swift_date

                    rows.append({
                        'status': '✗ Unmatched',
                        'side': 'Their',
                        'reference': ref,
                        'direction': direction,
                        'counterparty': counterparty,
                        'amount1': amount1,
                        'amount2': amount2,
                        'expiry': expiry,
                        'settlement': settlement,
                        'comments': 'Not matched'
                    })

            i += 1

        return rows

    def populate_table(self, data):
        """Populate table with parsed data"""
        if not data:
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            return

        # Set columns (removed Side column - we have Their/Our on left side already)
        headers = ['Reference', 'Direction', 'Counterparty', 'Amount 1', 'Amount 2', 'Expiry Date', 'Settlement Date', 'Comments']
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)

        # Set rows
        self.table.setRowCount(len(data))

        for row_idx, row_data in enumerate(data):
            # Helper to create colored item
            def create_item(text, match_status='match'):
                item = QTableWidgetItem(text)
                item.setForeground(QColor('#212529'))  # Dark text color
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # Make non-editable

                # Set background color based on match status
                if row_data.get('status') == '✗ Unmatched':
                    item.setBackground(QColor('#f8d7da'))  # Light red for unmatched
                elif match_status == 'mismatch':
                    item.setBackground(QColor('#fff3cd'))  # Yellow for mismatch
                elif match_status == 'match':
                    item.setBackground(QColor('#d4edda'))  # Light green for match

                return item

            # Reference column
            ref_item = create_item(row_data['reference'], 'match')
            self.table.setItem(row_idx, 0, ref_item)

            # For matched deals, compare Their vs Our to determine cell colors
            if row_data['side'] == 'Our' and 'their_data' in row_data and 'our_data' in row_data:
                their_cpt, their_direction, their_amt1, their_amt2, their_date1, their_date2 = row_data['their_data']
                our_cpt, our_direction, our_amt1, our_amt2, our_date1, our_date2 = row_data['our_data']

                # Helper to normalize amounts for comparison (remove formatting)
                def normalize_for_comparison(amt_str):
                    """Remove commas and spaces for comparison"""
                    return amt_str.strip().replace(',', '').replace(' ', '')

                # Direction - compare Buy/Sell
                direction_match = their_direction.strip() == our_direction.strip()
                direction_item = create_item(row_data['direction'], 'match' if direction_match else 'mismatch')
                self.table.setItem(row_idx, 1, direction_item)

                # Counterparty
                cpt_match = their_cpt.strip() == our_cpt.strip()
                self.table.setItem(row_idx, 2, create_item(row_data['counterparty'], 'match' if cpt_match else 'mismatch'))

                # Amount 1 - normalize before comparing
                amt1_match = normalize_for_comparison(their_amt1) == normalize_for_comparison(our_amt1)
                self.table.setItem(row_idx, 3, create_item(row_data['amount1'], 'match' if amt1_match else 'mismatch'))

                # Amount 2 - normalize before comparing
                amt2_match = normalize_for_comparison(their_amt2) == normalize_for_comparison(our_amt2)
                self.table.setItem(row_idx, 4, create_item(row_data['amount2'], 'match' if amt2_match else 'mismatch'))

                # Expiry Date
                exp_match = their_date1.strip() == our_date1.strip()
                self.table.setItem(row_idx, 5, create_item(row_data['expiry'], 'match' if exp_match else 'mismatch'))

                # Settlement Date
                set_match = their_date2.strip() == our_date2.strip()
                self.table.setItem(row_idx, 6, create_item(row_data['settlement'], 'match' if set_match else 'mismatch'))
            elif row_data['side'] == 'Their' and 'their_data' in row_data:
                # For Their row, just set light green background
                self.table.setItem(row_idx, 1, create_item(row_data['direction'], 'match'))
                self.table.setItem(row_idx, 2, create_item(row_data['counterparty'], 'match'))
                self.table.setItem(row_idx, 3, create_item(row_data['amount1'], 'match'))
                self.table.setItem(row_idx, 4, create_item(row_data['amount2'], 'match'))
                self.table.setItem(row_idx, 5, create_item(row_data['expiry'], 'match'))
                self.table.setItem(row_idx, 6, create_item(row_data['settlement'], 'match'))
            else:
                # Unmatched deal
                self.table.setItem(row_idx, 1, create_item(row_data.get('direction', '-')))
                self.table.setItem(row_idx, 2, create_item(row_data['counterparty']))
                self.table.setItem(row_idx, 3, create_item(row_data['amount1']))
                self.table.setItem(row_idx, 4, create_item(row_data['amount2']))
                self.table.setItem(row_idx, 5, create_item(row_data['expiry']))
                self.table.setItem(row_idx, 6, create_item(row_data['settlement']))

            # Comments column (merged for both Their and Our rows)
            comments_item = create_item(row_data.get('comments', ''), 'match')
            comments_item.setFont(QFont('Segoe UI', 9, QFont.Weight.Bold))
            if row_data.get('comments'):
                comments_item.setForeground(QColor('#856404'))  # Orange text for warnings
            self.table.setItem(row_idx, 7, comments_item)

        # Set column widths
        self.table.setColumnWidth(0, 180)  # Reference
        self.table.setColumnWidth(1, 60)   # Direction
        self.table.setColumnWidth(2, 120)  # Counterparty
        self.table.setColumnWidth(3, 120)  # Amount 1
        self.table.setColumnWidth(4, 120)  # Amount 2
        self.table.setColumnWidth(5, 100)  # Expiry Date
        self.table.setColumnWidth(6, 100)  # Settlement Date
        # Auto-fit Comments column to contents
        self.table.resizeColumnToContents(7)  # Comments

        # Set custom vertical header labels (Their/Our instead of 1,2,3...)
        vertical_labels = []
        for row_data in data:
            vertical_labels.append(row_data['side'])
        self.table.setVerticalHeaderLabels(vertical_labels)

        # Add thick borders after each "Our" row to separate deal pairs
        self.border_delegate.separator_rows.clear()
        for row_idx, row_data in enumerate(data):
            if row_data['side'] == 'Our':
                # Mark this row for thick bottom border
                self.border_delegate.separator_rows.add(row_idx)
                self.table.setRowHeight(row_idx, 38)  # Slightly taller for Our rows
            else:
                self.table.setRowHeight(row_idx, 32)  # Normal height for Their rows


class HelpDialog(QDialog):
    """Help window"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Help")
        self.setMinimumSize(600, 500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(18)



        # How It Works
        how_title = QLabel("How It Works")
        how_title.setFont(QFont('Segoe UI', 12, QFont.Weight.Bold))
        layout.addWidget(how_title)

        step1_explain = QLabel(
            "<b>Step 1</b> searches for matching deals between Finastra SWIFT file and CALL/PUT files by comparing "
            "Party A, Call Currency Amount, Put Currency Amount, Expiration Date, and Final Settlement Date. "
            "When it finds a match, it exports the deal as a txt file."
        )
        step1_explain.setFont(QFont('Segoe UI', 10))
        step1_explain.setStyleSheet("color: #495057; line-height: 1.6;")
        step1_explain.setWordWrap(True)
        layout.addWidget(step1_explain)

        step2_explain = QLabel(
            "<b>Step 2</b> compares Party A, Call Currency Amount, Put Currency Amount, Expiration Date, and "
            "Final Settlement Date between our side and their side in the SWIFT file. When a match is found, "
            "depending on DISC/CONT it automatically adjusts the Continuous Time Period and Barrier Event Determination Time fields."
        )
        step2_explain.setFont(QFont('Segoe UI', 10))
        step2_explain.setStyleSheet("color: #495057; line-height: 1.6;")
        step2_explain.setWordWrap(True)
        layout.addWidget(step2_explain)

        how_title = QLabel("How to Use")
        how_title.setFont(QFont('Segoe UI', 12, QFont.Weight.Bold))
        layout.addWidget(how_title)

        # Step 1
        step1_title = QLabel("Step 1: Generate Matched TXT")
        step1_title.setFont(QFont('Segoe UI', 12, QFont.Weight.Bold))
        layout.addWidget(step1_title)

        step1_text = QLabel(
            "• Export all exotic deals from Finastra (Export_*.sft)\n"
            "• Drag & drop 3 files: Export_*.sft, MisysExotic_Call_*.txt, MisysExotic_Put_*.txt\n"
            "• Click 'Generate TXT' to create matched output\n"
            "• Upload the output file back to Finastra"
        )
        step1_text.setFont(QFont('Segoe UI', 10))
        step1_text.setStyleSheet("color: #495057; line-height: 1.8;")
        step1_text.setWordWrap(True)
        layout.addWidget(step1_text)

        # Step 2
        step2_title = QLabel("Step 2: Fix DISC/CONT")
        step2_title.setFont(QFont('Segoe UI', 12, QFont.Weight.Bold))
        layout.addWidget(step2_title)

        step2_text = QLabel(
            "• After Step 1, export unmatched deals from Finastra\n"
            "• Drag & drop the SFT file\n"
            "• Click 'FIX' to apply bank templates\n"
            "• Upload the processed file back to Finastra"
        )
        step2_text.setFont(QFont('Segoe UI', 10))
        step2_text.setStyleSheet("color: #495057; line-height: 1.8;")
        step2_text.setWordWrap(True)
        layout.addWidget(step2_text)

        layout.addStretch()

        # Close button
        close_btn = QPushButton("Close")
        close_btn.setFont(QFont('Segoe UI', 10))
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        close_btn.setFixedHeight(40)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #667eea;
                color: white;
                border: none;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #5568d3;
            }
        """)
        layout.addWidget(close_btn)


class ProcessingThread(QThread):
    """Background thread for processing"""
    finished = pyqtSignal(object, object)

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit(result, None)
        except Exception as e:
            self.finished.emit(None, e)


class DropZone(QFrame):
    """Modern drag and drop zone"""
    files_dropped = pyqtSignal(list)

    def __init__(self, title="", description="", parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.title_text = title
        self.description_text = description

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(5)

        # Title
        self.title_label = QLabel(title)
        self.title_label.setFont(QFont('Segoe UI', 11, QFont.Weight.DemiBold))
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title_label)

        # Description
        self.desc_label = QLabel(description)
        self.desc_label.setFont(QFont('Segoe UI', 9))
        self.desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc_label.setWordWrap(True)
        layout.addWidget(self.desc_label)

        self.default_style()
        self.setMinimumHeight(85)

    def default_style(self):
        self.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ffffff,
                    stop:1 #f8f9fa);
                border: 2px dashed #dee2e6;
                border-radius: 12px;
            }
        """)
        self.title_label.setStyleSheet("color: #495057; background: transparent; border: none;")
        self.desc_label.setStyleSheet("color: #6c757d; background: transparent; border: none;")

    def hover_style(self):
        self.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #e7f3ff,
                    stop:1 #cfe2ff);
                border: 2px solid #0d6efd;
                border-radius: 12px;
            }
        """)
        self.title_label.setStyleSheet("color: #0d6efd; background: transparent; border: none;")
        self.desc_label.setStyleSheet("color: #084298; background: transparent; border: none;")

    def success_style(self):
        self.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #d1e7dd,
                    stop:1 #badbcc);
                border: 2px solid #198754;
                border-radius: 12px;
            }
        """)
        self.title_label.setStyleSheet("color: #146c43; background: transparent; border: none;")
        self.desc_label.setStyleSheet("color: #0f5132; background: transparent; border: none;")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.hover_style()

    def dragLeaveEvent(self, event):
        self.default_style()

    def dropEvent(self, event: QDropEvent):
        files = []
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if os.path.isfile(file_path):
                files.append(file_path)

        if files:
            self.files_dropped.emit(files)

        self.default_style()
        event.acceptProposedAction()

    def set_success(self, title, description):
        self.title_label.setText(title)
        self.desc_label.setText(description)
        self.success_style()

    def reset(self):
        self.title_label.setText(self.title_text)
        self.desc_label.setText(self.description_text)
        self.default_style()


class StepCard(QFrame):
    """Modern step card container"""
    def __init__(self, step_num, title, color, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame {
                background-color: white;
                border: 1px solid #e9ecef;
                border-radius: 16px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 10, 15, 8)
        layout.setSpacing(7)

        # Header
        header_layout = QHBoxLayout()
        header_layout.setSpacing(12)

        # Step badge
        badge = QLabel(str(step_num))
        badge.setFixedSize(40, 40)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFont(QFont('Segoe UI', 14, QFont.Weight.Bold))
        badge.setStyleSheet(f"""
            QLabel {{
                background-color: {color};
                color: white;
                border-radius: 20px;
            }}
        """)
        header_layout.addWidget(badge)

        # Title
        title_label = QLabel(title)
        title_label.setFont(QFont('Segoe UI', 13, QFont.Weight.Bold))
        title_label.setStyleSheet("color: #212529;")
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        layout.addLayout(header_layout)

        self.content_layout = layout

    def add_content(self, widget):
        self.content_layout.addWidget(widget)


class MainWindow(QMainWindow):
    """Modern main window"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Finastra Exotic Macro")
        self.setMinimumSize(920, 690)
        self.resize(1035, 782)

        # Set icon
        icon_path = os.path.join(os.path.dirname(__file__), "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.init_ui()
        self.center_on_screen()

    def center_on_screen(self):
        """Center the window on the screen"""
        screen = QApplication.primaryScreen().geometry()
        window_geometry = self.frameGeometry()
        center_point = screen.center()
        window_geometry.moveCenter(center_point)
        self.move(window_geometry.topLeft())

    def init_ui(self):
        # Main container
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Modern header
        header = QFrame()
        header.setFixedHeight(65)
        header.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, 
                    stop:0 #667eea,
                    stop:1 #764ba2);
            }
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(25, 0, 25, 0)

        # Title
        title = QLabel("Finastra Exotic Option Macro")
        title.setFont(QFont('Segoe UI', 18, QFont.Weight.Bold))
        title.setStyleSheet("color: white;")
        header_layout.addWidget(title)
        header_layout.addStretch()

        # Help button
        help_btn = QPushButton("Help")
        help_btn.setFont(QFont('Segoe UI', 10))
        help_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        help_btn.clicked.connect(self.show_help)
        help_btn.setFixedSize(70, 35)
        help_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 0.15);
                color: white;
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 6px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.25);
            }
        """)
        header_layout.addWidget(help_btn)

        main_layout.addWidget(header)

        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background-color: #f5f6fa; }")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Content
        content = QWidget()
        content.setStyleSheet("background-color: #f5f6fa;")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(15, 15, 15, 6)
        content_layout.setSpacing(5)

        # Step 1
        step1 = self.create_step1()
        content_layout.addWidget(step1)

        # Step 2
        step2 = self.create_step2()
        content_layout.addWidget(step2)

        scroll.setWidget(content)
        main_layout.addWidget(scroll)

    def create_step1(self):
        """Create modern Step 1"""
        card = StepCard(1, "Generate Matched TXT", "#667eea")

        # Drop zone
        self.drop_zone1 = DropZone(
            "Drop Files Here",
            "Export_*.sft, MisysExotic_Call_*.txt, MisysExotic_Put_*.txt"
        )
        self.drop_zone1.files_dropped.connect(self.on_step1_files_dropped)
        card.add_content(self.drop_zone1)

        # File status
        self.step1_files_label = QLabel("No files selected")
        self.step1_files_label.setFont(QFont('Segoe UI', 9))
        self.step1_files_label.setStyleSheet("""
            color: #6c757d;
            padding: 8px;
            background-color: #f8f9fa;
            border-radius: 8px;
        """)
        self.step1_files_label.setWordWrap(True)
        card.add_content(self.step1_files_label)

        # Initialize
        self.sft_file = None
        self.csv_call_file = None
        self.csv_put_file = None
        self.step1_log = None  # Store log for viewing
        self.matched_tgbv_refs = []  # Store TGBV references from matched deals

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        clear_btn = QPushButton("Clear")
        clear_btn.setFont(QFont('Segoe UI', 10))
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self.clear_step1)
        clear_btn.setFixedHeight(38)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #495057;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                padding: 0 24px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
        """)
        btn_layout.addWidget(clear_btn)

        # View Log button
        self.view_log_btn = QPushButton("View Log")
        self.view_log_btn.setFont(QFont('Segoe UI', 10))
        self.view_log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.view_log_btn.clicked.connect(self.show_step1_log)
        self.view_log_btn.setFixedHeight(38)
        self.view_log_btn.setEnabled(False)  # Disabled until processing completes
        self.view_log_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #495057;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                padding: 0 20px;
                font-weight: 600;
            }
            QPushButton:hover:enabled {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
            QPushButton:disabled {
                color: #adb5bd;
                border-color: #e9ecef;
            }
        """)
        btn_layout.addWidget(self.view_log_btn)

        self.copy_refs_btn = QPushButton("Copy References")
        self.copy_refs_btn.setFont(QFont('Segoe UI', 10))
        self.copy_refs_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_refs_btn.clicked.connect(self.copy_tgbv_references)
        self.copy_refs_btn.setFixedHeight(38)
        self.copy_refs_btn.setEnabled(False)  # Disabled until processing completes
        self.copy_refs_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #495057;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                padding: 0 20px;
                font-weight: 600;
            }
            QPushButton:hover:enabled {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
            QPushButton:disabled {
                color: #adb5bd;
                border-color: #e9ecef;
            }
        """)
        btn_layout.addWidget(self.copy_refs_btn)
        btn_layout.addStretch()

        self.gen_btn = QPushButton("Generate TXT")
        self.gen_btn.setFont(QFont('Segoe UI', 10, QFont.Weight.DemiBold))
        self.gen_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.gen_btn.clicked.connect(self.process_step1)
        self.gen_btn.setFixedHeight(38)
        self.gen_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea,
                    stop:1 #764ba2);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 32px;
                font-weight: 600;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #5568d3,
                    stop:1 #6a3e91);
            }
            QPushButton:disabled {
                background-color: #e9ecef;
                color: #adb5bd;
            }
        """)
        btn_layout.addWidget(self.gen_btn)

        btn_container = QWidget()
        btn_container.setLayout(btn_layout)
        card.add_content(btn_container)

        # Status
        self.status1 = QLabel("")
        self.status1.setFont(QFont('Segoe UI', 10))
        self.status1.setStyleSheet("color: #6c757d; padding: 5px;")
        card.add_content(self.status1)

        return card

    def create_step2(self):
        """Create modern Step 2"""
        card = StepCard(2, "Fix DISC/CONT", "#198754")

        # Drop zone
        self.drop_zone2 = DropZone(
            "Drop SFT File Here",
            "Export_*.sft from Finastra"
        )
        self.drop_zone2.files_dropped.connect(self.on_step2_files_dropped)
        card.add_content(self.drop_zone2)

        # File status
        self.step2_files_label = QLabel("No file selected")
        self.step2_files_label.setFont(QFont('Segoe UI', 9))
        self.step2_files_label.setStyleSheet("""
            color: #6c757d;
            padding: 8px;
            background-color: #f8f9fa;
            border-radius: 8px;
        """)
        card.add_content(self.step2_files_label)

        # Initialize
        self.sft2_file = None
        self.step2_log = None  # Store log for viewing

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        clear_btn = QPushButton("Clear")
        clear_btn.setFont(QFont('Segoe UI', 10))
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self.clear_step2)
        clear_btn.setFixedHeight(38)
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #495057;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                padding: 0 24px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
        """)
        btn_layout.addWidget(clear_btn)

        # View Log button
        self.view_log_btn2 = QPushButton("View Log")
        self.view_log_btn2.setFont(QFont('Segoe UI', 10))
        self.view_log_btn2.setCursor(Qt.CursorShape.PointingHandCursor)
        self.view_log_btn2.clicked.connect(self.show_step2_log)
        self.view_log_btn2.setFixedHeight(38)
        self.view_log_btn2.setEnabled(False)  # Disabled until processing completes
        self.view_log_btn2.setStyleSheet("""
            QPushButton {
                background-color: #f8f9fa;
                color: #495057;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                padding: 0 20px;
                font-weight: 600;
            }
            QPushButton:hover:enabled {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
            QPushButton:disabled {
                color: #adb5bd;
                border-color: #e9ecef;
            }
        """)
        btn_layout.addWidget(self.view_log_btn2)
        btn_layout.addStretch()

        self.fix_btn = QPushButton("FIX")
        self.fix_btn.setFont(QFont('Segoe UI', 10, QFont.Weight.DemiBold))
        self.fix_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fix_btn.clicked.connect(self.process_step2)
        self.fix_btn.setFixedHeight(38)
        self.fix_btn.setStyleSheet("""
            QPushButton {
                background-color: #198754;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 0 32px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #157347;
            }
            QPushButton:disabled {
                background-color: #e9ecef;
                color: #adb5bd;
            }
        """)
        btn_layout.addWidget(self.fix_btn)

        btn_container = QWidget()
        btn_container.setLayout(btn_layout)
        card.add_content(btn_container)

        # Status
        self.status2 = QLabel("")
        self.status2.setFont(QFont('Segoe UI', 10))
        self.status2.setStyleSheet("color: #6c757d; padding: 5px;")
        card.add_content(self.status2)

        return card

    def on_step1_files_dropped(self, files):
        """Handle files dropped in Step 1"""
        for file_path in files:
            filename = os.path.basename(file_path).lower()

            if filename.startswith('export_') and file_path.endswith('.sft'):
                self.sft_file = file_path
            elif filename.startswith('misysexotic_call_'):
                self.csv_call_file = file_path
            elif filename.startswith('misysexotic_put_'):
                self.csv_put_file = file_path

        self.update_step1_display()

    def update_step1_display(self):
        """Update Step 1 display"""
        files_info = []
        if self.sft_file:
            files_info.append(f"✓ SFT: {os.path.basename(self.sft_file)}")
        if self.csv_call_file:
            files_info.append(f"✓ CALL: {os.path.basename(self.csv_call_file)}")
        if self.csv_put_file:
            files_info.append(f"✓ PUT: {os.path.basename(self.csv_put_file)}")

        if files_info:
            self.step1_files_label.setText("\n".join(files_info))
            self.step1_files_label.setStyleSheet("""
                color: #146c43;
                padding: 8px;
                background-color: #d1e7dd;
                border-radius: 8px;
                font-weight: 600;
            """)

            if self.sft_file and self.csv_call_file and self.csv_put_file:
                self.drop_zone1.set_success("✓ Ready", "All 3 files loaded")
        else:
            self.step1_files_label.setText("No files selected")
            self.step1_files_label.setStyleSheet("""
                color: #6c757d;
                padding: 8px;
                background-color: #f8f9fa;
                border-radius: 8px;
            """)

    def on_step2_files_dropped(self, files):
        """Handle files dropped in Step 2"""
        for file_path in files:
            if file_path.endswith('.sft'):
                self.sft2_file = file_path
                self.step2_files_label.setText(f"✓ {os.path.basename(file_path)}")
                self.step2_files_label.setStyleSheet("""
                    color: #146c43;
                    padding: 8px;
                    background-color: #d1e7dd;
                    border-radius: 8px;
                    font-weight: 600;
                """)
                self.drop_zone2.set_success("✓ Ready", os.path.basename(file_path))
                break

    def show_step1_log(self):
        """Show Step 1 processing log"""
        if self.step1_log:
            dialog = LogViewerDialog(self.step1_log, self)
            dialog.exec()

    def copy_tgbv_references(self):
        """Copy TGBV references to clipboard"""
        if not self.matched_tgbv_refs:
            QMessageBox.information(self, "No References", "No TGBV references to copy.")
            return

        # Join references with newlines
        references_text = "\n".join(self.matched_tgbv_refs)

        # Copy to clipboard
        clipboard = QApplication.clipboard()
        clipboard.setText(references_text)

        # Show confirmation
        QMessageBox.information(
            self,
            "Copied!",
            f"Copied {len(self.matched_tgbv_refs)} TGBV reference(s) to clipboard."
        )

    def clear_step1(self):
        self.sft_file = None
        self.csv_call_file = None
        self.csv_put_file = None
        self.step1_log = None
        self.matched_tgbv_refs = []
        self.view_log_btn.setEnabled(False)
        self.copy_refs_btn.setEnabled(False)
        self.step1_files_label.setText("No files selected")
        self.step1_files_label.setStyleSheet("""
            color: #6c757d;
            padding: 8px;
            background-color: #f8f9fa;
            border-radius: 8px;
        """)
        self.drop_zone1.reset()
        self.status1.setText("")

    def show_step2_log(self):
        """Show Step 2 processing log"""
        if self.step2_log:
            # Step 2 has different log format - show as plain text
            dialog = QDialog(self)
            dialog.setWindowTitle("Step 2 Processing Log")
            dialog.setMinimumSize(800, 600)

            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(15, 15, 15, 15)

            # Title
            title = QLabel("Processing Details")
            title.setFont(QFont('Segoe UI', 16, QFont.Weight.Bold))
            title.setStyleSheet("color: #198754;")
            layout.addWidget(title)

            # Text viewer
            text_edit = QTextEdit()
            text_edit.setReadOnly(True)
            text_edit.setPlainText(self.step2_log)
            text_edit.setFont(QFont('Courier New', 9))
            text_edit.setStyleSheet("""
                QTextEdit {
                    background-color: #f8f9fa;
                    color: #212529;
                    border: 1px solid #dee2e6;
                    border-radius: 8px;
                    padding: 10px;
                }
            """)
            layout.addWidget(text_edit)

            # Close button
            close_btn = QPushButton("Close")
            close_btn.setFont(QFont('Segoe UI', 10))
            close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            close_btn.clicked.connect(dialog.close)
            close_btn.setFixedHeight(38)
            close_btn.setStyleSheet("""
                QPushButton {
                    background-color: #198754;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 0 24px;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background-color: #157347;
                }
            """)
            layout.addWidget(close_btn)

            dialog.exec()

    def clear_step2(self):
        self.sft2_file = None
        self.step2_log = None
        self.view_log_btn2.setEnabled(False)
        self.step2_files_label.setText("No file selected")
        self.step2_files_label.setStyleSheet("""
            color: #6c757d;
            padding: 8px;
            background-color: #f8f9fa;
            border-radius: 8px;
        """)
        self.drop_zone2.reset()
        self.status2.setText("")

    def process_step1(self):
        if not self.sft_file or not self.csv_call_file or not self.csv_put_file:
            QMessageBox.warning(self, "Missing Files", "Please drop all 3 required files")
            return

        self.status1.setText("⏳ Processing...")
        self.status1.setStyleSheet("color: #fd7e14; padding: 5px;")
        self.gen_btn.setEnabled(False)

        self.thread1 = ProcessingThread(
            process_csv_matcher,
            self.sft_file,
            self.csv_call_file,
            self.csv_put_file
        )
        self.thread1.finished.connect(self.on_step1_finished)
        self.thread1.start()

    def on_step1_finished(self, result, error):
        self.gen_btn.setEnabled(True)

        if error:
            self.status1.setText(f"✗ Error: {str(error)[:40]}...")
            self.status1.setStyleSheet("color: #dc3545; padding: 5px;")
            QMessageBox.critical(self, "Error", f"Failed:\n{error}")
            return

        matched_rows, log, direction_mismatch_count, matched_tgbv_refs = result
        self.step1_log = "\n".join(log)  # Store log for viewing
        self.matched_tgbv_refs = matched_tgbv_refs  # Store TGBV references
        self.view_log_btn.setEnabled(True)  # Enable log button
        self.copy_refs_btn.setEnabled(True)  # Enable copy references button

        # If no matches found, don't create file
        if len(matched_rows) == 0:
            self.status1.setText(f"✗ No matches found")
            self.status1.setStyleSheet("color: #dc3545; padding: 5px; font-weight: 600;")
            QMessageBox.critical(self, "No Matches",
                "No deals could be matched.\n\n"
                "Click 'View Log' to see details.")
            return

        # Create output folder on Desktop
        # Try to find the actual Desktop location (may be in OneDrive on Windows)
        import winreg
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r'Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders')
            desktop_path = Path(winreg.QueryValueEx(key, 'Desktop')[0])
            winreg.CloseKey(key)
        except:
            # Fallback to standard location
            desktop_path = Path.home() / "Desktop"

        output_folder = desktop_path / "Finastra Output"
        output_folder.mkdir(parents=True, exist_ok=True)

        call_name = os.path.basename(self.csv_call_file)
        base, ext = os.path.splitext(call_name)
        if base.endswith('_matched'):
            base = base[:-8]
        output_path = output_folder / f"{base}{ext}"

        save_matched_csv(matched_rows, str(output_path))

        # Count total allegations from log (no longer saving log to disk)
        total_allegations = len(matched_rows)
        for line in log:
            if "Total allegations:" in line:
                parts = line.split(":")
                if len(parts) > 1:
                    try:
                        total_allegations = int(parts[1].strip())
                    except:
                        pass
                break

        # Check if there are unmatched deals
        has_unmatched = any("✗" in line or "not matched" in line.lower() for line in log)
        unmatched_count = total_allegations - len(matched_rows)

        if has_unmatched and unmatched_count > 0:
            # Partial success - use warning color
            mismatch_text = f" ({direction_mismatch_count} with direction mismatch)" if direction_mismatch_count > 0 else ""
            self.status1.setText(f"⚠ Matched {len(matched_rows)}/{total_allegations} deals ({unmatched_count} unmatched{mismatch_text})")
            self.status1.setStyleSheet("color: #fd7e14; padding: 5px; font-weight: 600;")
            self.open_folder(str(output_path))
        else:
            # Full success - use green color
            mismatch_text = f" ({direction_mismatch_count} with direction mismatch)" if direction_mismatch_count > 0 else ""
            self.status1.setText(f"✓ Done! Matched {len(matched_rows)}/{total_allegations} deals{mismatch_text}")
            self.status1.setStyleSheet("color: #198754; padding: 5px; font-weight: 600;")
            self.open_folder(str(output_path))

    def process_step2(self):
        if not self.sft2_file:
            QMessageBox.warning(self, "Missing File", "Please drop SFT file")
            return

        self.status2.setText("⏳ Processing...")
        self.status2.setStyleSheet("color: #fd7e14; padding: 5px;")
        self.fix_btn.setEnabled(False)

        self.thread2 = ProcessingThread(
            process_file,
            self.sft2_file,
            use33b=True, use32b=True, use30x=False, use30f=False
        )
        self.thread2.finished.connect(self.on_step2_finished)
        self.thread2.start()

    def on_step2_finished(self, result, error):
        self.fix_btn.setEnabled(True)

        if error:
            self.status2.setText(f"✗ Error: {str(error)[:40]}...")
            self.status2.setStyleSheet("color: #dc3545; padding: 5px;")
            QMessageBox.critical(self, "Error", f"Failed:\n{error}")
            return

        out_path, log_lines, stats = result
        self.step2_log = "\n".join(log_lines)  # Store log for viewing
        self.view_log_btn2.setEnabled(True)  # Enable log button

        kept = stats['kept_blocks']
        dropped = stats['dropped_blocks']
        total = kept + dropped

        if dropped > 0:
            # Some blocks were dropped - use warning color
            self.status2.setText(f"⚠ Kept {kept}/{total} blocks ({dropped} dropped)")
            self.status2.setStyleSheet("color: #fd7e14; padding: 5px; font-weight: 600;")
            self.open_folder(out_path)
        else:
            # All blocks kept - use green color
            self.status2.setText(f"✓ Done! Kept all {kept} blocks")
            self.status2.setStyleSheet("color: #198754; padding: 5px; font-weight: 600;")
            self.open_folder(out_path)

    def show_help(self):
        """Show help dialog"""
        dialog = HelpDialog(self)
        dialog.exec()

    def open_folder(self, file_path):
        import subprocess
        import ctypes
        from ctypes import wintypes

        # Try to find if folder is already open and bring it to front
        folder_path = os.path.dirname(file_path)

        # Get all Explorer windows
        try:
            import win32com.client
            shell = win32com.client.Dispatch("Shell.Application")
            found_window = False

            for window in shell.Windows():
                # Get the folder path of this Explorer window
                try:
                    window_path = window.Document.Folder.Self.Path
                    if os.path.normpath(window_path).lower() == os.path.normpath(folder_path).lower():
                        # Found the window - bring it to front
                        hwnd = window.HWND
                        # Restore if minimized
                        ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                        # Bring to foreground
                        ctypes.windll.user32.SetForegroundWindow(hwnd)
                        found_window = True
                        break
                except:
                    continue

            if not found_window:
                # Folder not open, open new window with file selected
                subprocess.run(['explorer', '/select,', os.path.normpath(file_path)])
        except:
            # Fallback if win32com not available - just open normally
            subprocess.run(['explorer', '/select,', os.path.normpath(file_path)])


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    # Modern palette
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(245, 246, 250))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(33, 37, 41))
    app.setPalette(palette)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
