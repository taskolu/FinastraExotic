#!/usr/bin/env python3
"""
Generate professional PDF documentation for Finastra Exotic Macro
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from datetime import datetime

def create_pdf():
    # Create PDF
    filename = "FINASTRA_EXOTIC_MACRO_GUIDEEE.pdf"
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    # Container for elements
    elements = []

    # Define styles
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=12,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )

    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Normal'],
        fontSize=14,
        textColor=colors.HexColor('#495057'),
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica'
    )

    heading1_style = ParagraphStyle(
        'CustomHeading1',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=12,
        spaceBefore=20,
        fontName='Helvetica-Bold'
    )

    heading2_style = ParagraphStyle(
        'CustomHeading2',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#495057'),
        spaceAfter=10,
        spaceBefore=15,
        fontName='Helvetica-Bold'
    )

    heading3_style = ParagraphStyle(
        'CustomHeading3',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#495057'),
        spaceAfter=8,
        spaceBefore=12,
        fontName='Helvetica-Bold'
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#212529'),
        spaceAfter=10,
        alignment=TA_JUSTIFY,
        leading=14
    )

    bullet_style = ParagraphStyle(
        'CustomBullet',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#212529'),
        leftIndent=20,
        spaceAfter=6,
        leading=14
    )

    # Title Page
    elements.append(Spacer(1, 0.5*inch))
    elements.append(Paragraph("Finastra Exotic Option Macro", title_style))
    elements.append(Paragraph("User Guide & Technical Documentation", subtitle_style))
    elements.append(Spacer(1, 0.3*inch))

    # Executive Summary Box
    summary_data = [[Paragraph("<b>Executive Summary</b><br/><br/>"
        "The Finastra Exotic Option Macro is an automated tool that processes exotic option deals "
        "between bank SWIFT messages and Finastra system exports. It reduces manual processing time "
        "from hours to minutes while ensuring accuracy in deal matching and template application."
        "<br/><br/>"
        "<b>Key Benefits:</b><br/>"
        "• <b>Speed</b>: Reduces processing time from hours to seconds<br/>"
        "• <b>Accuracy</b>: Automated matching eliminates human error<br/>"
        "• <b>Visibility</b>: Clear logging shows matched/unmatched deals with warnings<br/>"
        "• <b>Compliance</b>: Ensures consistent template application", body_style)]]

    summary_table = Table(summary_data, colWidths=[6.5*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8f9fa')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#667eea')),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
        ('TOPPADDING', (0, 0), (-1, -1), 15),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 15),
    ]))
    elements.append(summary_table)

    elements.append(Spacer(1, 0.5*inch))

    # Overview Section
    elements.append(Paragraph("Overview", heading1_style))
    elements.append(Paragraph("Purpose", heading2_style))
    elements.append(Paragraph(
        "When processing exotic option deals, we receive SWIFT messages from banks that need to be "
        "matched against our Finastra system data. The tool automates two critical steps:",
        body_style
    ))
    elements.append(Paragraph("1. <b>Deal Matching</b>: Matches bank SWIFT messages with our CALL/PUT CSV exports", bullet_style))
    elements.append(Paragraph("2. <b>Template Application</b>: Applies bank-specific templates (DISC/CONT settings) to matched deals", bullet_style))

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Business Value", heading2_style))

    # Before/After comparison table
    comparison_data = [
        [Paragraph("<b>Before</b>", body_style), Paragraph("<b>After</b>", body_style)],
        [Paragraph("Manual matching took several hours", body_style),
         Paragraph("Same process completes in seconds", body_style)],
        [Paragraph("Risk of errors in:<br/>• Identifying matching deals<br/>• Applying correct templates<br/>• Tracking unmatched deals", body_style),
         Paragraph("• 100% accurate matching<br/>• Automatic template application<br/>• Clear audit trail via detailed logs", body_style)]
    ]

    comparison_table = Table(comparison_data, colWidths=[3.25*inch, 3.25*inch])
    comparison_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#fff3cd')),
        ('BACKGROUND', (1, 1), (1, -1), colors.HexColor('#d1e7dd')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(comparison_table)

    elements.append(Spacer(1, 0.4*inch))

    # How It Works Section
    elements.append(Paragraph("How It Works", heading1_style))
    elements.append(Paragraph("Step 1: Deal Matching Logic", heading2_style))
    elements.append(Paragraph(
        "The system compares bank SWIFT messages against CALL/PUT files using a "
        "<b>three-pass matching strategy</b>:",
        body_style
    ))

    elements.append(Paragraph("Pass 1: Exact Match", heading3_style))
    elements.append(Paragraph("Matches when ALL criteria match exactly:", body_style))
    elements.append(Paragraph("• Party A (Counterparty)", bullet_style))
    elements.append(Paragraph("• Call Currency Amount (33B)", bullet_style))
    elements.append(Paragraph("• Put Currency Amount (32B)", bullet_style))
    elements.append(Paragraph("• Expiration Date (30X)", bullet_style))
    elements.append(Paragraph("• Settlement Date (30F)", bullet_style))

    elements.append(Paragraph("Pass 2: Day/Month Swap Detection", heading3_style))
    elements.append(Paragraph("If no exact match, checks if dates have day/month swapped:", body_style))
    elements.append(Paragraph("• Example: Bank has \"7/2/2026\", we have \"2/7/2026\"", bullet_style))
    elements.append(Paragraph("• Matches with <b>warning flag</b> for manual verification", bullet_style))

    elements.append(Paragraph("Pass 3: Date Difference Detection (1-3 days)", heading3_style))
    elements.append(Paragraph("If still no match, checks for small date differences:", body_style))
    elements.append(Paragraph("• <b>Requirement</b>: ONE date must match exactly", bullet_style))
    elements.append(Paragraph("• <b>Tolerance</b>: OTHER date can differ by 1-3 days", bullet_style))
    elements.append(Paragraph("• Example: Bank has \"7/2/2026\", we have \"7/4/2026\" (2-day difference)", bullet_style))
    elements.append(Paragraph("• Matches with <b>warning flag</b> specifying which date differs and by how many days", bullet_style))

    elements.append(Paragraph("Direction Handling", heading3_style))
    elements.append(Paragraph("• Direction mismatches (Buy vs Sell) are <b>allowed but flagged</b>", bullet_style))
    elements.append(Paragraph("• These are tracked separately as warnings, not failures", bullet_style))
    elements.append(Paragraph("• Enables matching even when direction codes differ between systems", bullet_style))

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Step 2: Template Application", heading2_style))
    elements.append(Paragraph(
        "After Step 1 matching, remaining unmatched deals go through template processing:",
        body_style
    ))
    elements.append(Paragraph("1. <b>Identifies</b> bank-specific requirements from SWIFT message fields", bullet_style))
    elements.append(Paragraph("2. <b>Applies</b> correct Continuous Time Period and Barrier Event Determination Time", bullet_style))
    elements.append(Paragraph("3. <b>Outputs</b> updated SFT file ready for Finastra upload", bullet_style))

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Bank-Specific Template Transformations", heading3_style))

    # Bank templates table with improved styling
    header_style = ParagraphStyle(
        'TableHeader',
        parent=body_style,
        fontSize=8,
        textColor=colors.white,
        alignment=TA_CENTER,
        leading=10
    )

    cell_style = ParagraphStyle(
        'TableCell',
        parent=body_style,
        fontSize=8,
        alignment=TA_CENTER,
        leading=10
    )

    bank_template_data = [
        [Paragraph("<b>Bank</b>", header_style),
         Paragraph("<b>Mode</b>", header_style),
         Paragraph("<b>:14M:</b><br/><font size=6>Barrier Time<br/>Type</font>", header_style),
         Paragraph("<b>:29O:</b><br/><font size=6>Continuous<br/>Time Period</font>", header_style),
         Paragraph("<b>:29J:</b><br/><font size=6>Location/Time<br/>for Start Date</font>", header_style),
         Paragraph("<b>:14O:</b><br/><font size=6>Barrier Det.<br/>Source</font>", header_style),
         Paragraph("<b>:14N:</b><br/><font size=6>Spot<br/>Market</font>", header_style),
         Paragraph("<b>:30I:</b><br/><font size=6>Barrier Monitor<br/>Period</font>", header_style)],
        ["SOCGEN", "DISC", "→DISC",
         Paragraph("→:29J:<br/>trim last 4", cell_style), "✓", "-", "-", "Smart"],
        ["SOCGEN", "CONT", "-", "Remove", "-", "-", "-", "-"],
        ["MLI", "DISC", "→DISC", "Remove", "-", "Add EXPI", "-", "Smart"],
        ["MLI", "CONT", "-", "Remove", "-", "-", "Add GLOB", "-"],
        ["BARCLAYS", "DISC", "→DISC",
         Paragraph("→:29J:<br/>trim last 4", cell_style), "✓", "-", "-", "-"],
        ["BARCLAYS", "CONT", "-", "-", "-", "-", "-", "-"],
        ["CITI", "CONT", "-", "Remove", "-", "-", "-", "-"],
        ["CITI", "DISC",
         Paragraph("<i>Not<br/>impl.</i>", cell_style), "-", "-", "-", "-", "-"],
        ["DEUT", "CONT", "-", "Remove", "-", "-", "Add GLOB", "Smart"],
        ["DEUT", "DISC",
         Paragraph("<i>Not<br/>impl.</i>", cell_style), "-", "-", "-", "-", "-"]
    ]

    bank_template_table = Table(bank_template_data, colWidths=[0.68*inch, 0.48*inch, 0.68*inch, 0.95*inch, 0.85*inch, 0.72*inch, 0.62*inch, 0.77*inch])
    bank_template_table.setStyle(TableStyle([
        # Header row styling
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#495057')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),

        # Data rows - color coded by bank (both DISC and CONT same color)
        ('BACKGROUND', (0, 1), (-1, 2), colors.HexColor('#e8eaf6')),   # SOCGEN (both rows)
        ('BACKGROUND', (0, 3), (-1, 4), colors.HexColor('#fff9e6')),   # MLI (both rows)
        ('BACKGROUND', (0, 5), (-1, 6), colors.HexColor('#e8f5e9')),   # BARCLAYS (both rows)
        ('BACKGROUND', (0, 7), (-1, 8), colors.HexColor('#fff3e0')),   # CITI (both rows)
        ('BACKGROUND', (0, 9), (-1, 10), colors.HexColor('#e0f2f1')),  # DEUT (both rows)

        # Bank names bold
        ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),

        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bdbdbd')),
        ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor('#495057')),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(bank_template_table)

    elements.append(Spacer(1, 0.15*inch))

    # Smart :30I: explanation with example
    smart_30i_explanation = """
    <b>Smart :30I: Trimming Explained:</b><br/>
    The :30I: field (Barrier Monitoring Period) can appear in two formats:<br/>
    • <b>Full format:</b> "20240101/20240101" (17 characters - includes both start and end dates)<br/>
    • <b>Trimmed format:</b> "20240101" (8 characters - only start date)<br/>
    <br/>
    Our system automatically matches the format used by the counterparty (THEIR block):<br/>
    • If THEIR :30I: is trimmed → We trim OUR :30I: to match (remove last 9 characters)<br/>
    • If THEIR :30I: is full → We keep OUR :30I: unchanged<br/>
    • If THEIR has no :30I: → We don't trim<br/>
    <br/>
    This ensures both blocks have consistent formatting for successful matching.
    """
    elements.append(Paragraph(smart_30i_explanation, body_style))

    elements.append(Spacer(1, 0.1*inch))
    elements.append(Paragraph("<b>:29J: Normalization:</b> For DISC mode, the system moves the :29O: field value to :29J: "
                               "and trims the last 4 characters. Example: \":29O:USNY/10001000\" becomes \":29J:USNY/1000\"",
                               body_style))

    elements.append(Spacer(1, 0.5*inch))

    # User Guide Section
    elements.append(Paragraph("User Guide", heading1_style))

    elements.append(Paragraph("Prerequisites", heading2_style))
    elements.append(Paragraph("<b>Required Files for Step 1:</b>", body_style))
    elements.append(Paragraph("• <font face='Courier'>Export_*.sft</font> - Finastra SWIFT export (all exotic deals)", bullet_style))
    elements.append(Paragraph("• <font face='Courier'>MisysExotic_Call_*.txt</font> - CALL deals CSV export", bullet_style))
    elements.append(Paragraph("• <font face='Courier'>MisysExotic_Put_*.txt</font> - PUT deals CSV export", bullet_style))
    elements.append(Spacer(1, 0.1*inch))
    elements.append(Paragraph("<b>Required Files for Step 2:</b>", body_style))
    elements.append(Paragraph("• <font face='Courier'>Export_*.sft</font> - Finastra SWIFT export (unmatched deals only)", bullet_style))

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Step 1: Generate Matched TXT", heading2_style))
    elements.append(Paragraph("<b>Purpose</b>: Match bank SWIFT messages with our CALL/PUT files to extract matching TGBVs.", body_style))
    elements.append(Paragraph("<b>Instructions:</b>", body_style))

    step1_data = [
        ["1", Paragraph("<b>Required Files</b><br/>• Export all exotic option deals to get Export_*.sft file<br/>• Exotic Call file: MisysExotic_Call_*.txt<br/>• Exotic PUT file: MisysExotic_Put_*.txt", body_style)],
        ["2", Paragraph("<b>Run Matching</b><br/>• Launch the Finastra Exotic Macro application<br/>• Drag and drop all 3 files into the Step 1 drop zone<br/>• Click \"Generate TXT\"", body_style)],
        ["3", Paragraph("<b>Review Results</b><br/>• Click \"View Log\" to see detailed matching report<br/>• Click \"Copy References\" to copy TGBV reference numbers<br/>• Output file saved to: Desktop\\Finastra Output\\MisysExotic_Call_*.txt", body_style)],
        ["4", Paragraph("<b>Upload to Finastra</b><br/>• Import the matched output .txt file back into Finastra", body_style)]
    ]

    step1_table = Table(step1_data, colWidths=[0.4*inch, 6.1*inch])
    step1_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (0, -1), 12),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(step1_table)

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Step 2: Fix DISC/CONT", heading2_style))
    elements.append(Paragraph("<b>Purpose</b>: Apply bank-specific templates to deals that weren't matched in Step 1.", body_style))
    elements.append(Paragraph("<b>Instructions:</b>", body_style))

    step2_data = [
        ["1", Paragraph("<b>Export Unmatched Deals</b><br/>• In Finastra, filter for unmatched deals<br/>• Export these unmatched deals to new Export_*.sft file", body_style)],
        ["2", Paragraph("<b>Run Template Processing</b><br/>• Drag and drop the SFT file into Step 2 drop zone<br/>• Click \"FIX\"<br/>• System applies appropriate templates based on bank identifiers", body_style)],
        ["3", Paragraph("<b>Review Results</b><br/>• Click \"View Log\" to see processing details<br/>• Status shows how many deals were kept vs. dropped<br/>• Output file saved to: Desktop\\Finastra Output\\", body_style)],
        ["4", Paragraph("<b>Upload to Finastra</b><br/>• Import the processed file back into Finastra", body_style)]
    ]

    step2_table = Table(step2_data, colWidths=[0.4*inch, 6.1*inch])
    step2_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#198754')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (0, -1), 12),
        ('BACKGROUND', (1, 0), (1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(step2_table)

    elements.append(Spacer(1, 0.5*inch))

    # Technical Details Section
    elements.append(Paragraph("Technical Details", heading1_style))

    elements.append(Paragraph("Matching Criteria", heading2_style))
    elements.append(Paragraph("The system compares these SWIFT message fields:", body_style))

    criteria_data = [
        [Paragraph("<b>Field</b>", body_style), Paragraph("<b>Description</b>", body_style), Paragraph("<b>SWIFT Tag</b>", body_style)],
        ["Party A", "Counterparty BIC/Name", ":82A:"],
        ["Direction", "Buy/Sell", ":17V:"],
        ["Call Amount", "Call currency amount", ":33B:"],
        ["Put Amount", "Put currency amount", ":32B:"],
        ["Expiry Date", "Option expiration date", ":30X:"],
        ["Settlement", "Final settlement date", ":30F:"]
    ]

    criteria_table = Table(criteria_data, colWidths=[1.5*inch, 3*inch, 2*inch])
    criteria_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(criteria_table)

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Warning Types", heading2_style))

    warning_data = [
        [Paragraph("<b>Warning</b>", body_style), Paragraph("<b>Meaning</b>", body_style), Paragraph("<b>Action Required</b>", body_style)],
        ["Direction Mismatch", "Buy/Sell differs", "Verify correct direction"],
        ["Amounts Swapped", "Call/Put amounts reversed", "Check if currencies are swapped"],
        ["Dates Swapped", "Day/Month reversed", "Verify correct date format"],
        ["Date Difference", "1-3 day variance in one date", "Confirm correct settlement/expiry date"]
    ]

    warning_table = Table(warning_data, colWidths=[1.7*inch, 2.3*inch, 2.5*inch])
    warning_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#fd7e14')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fff3cd')),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(warning_table)

    elements.append(Spacer(1, 0.3*inch))
    elements.append(Paragraph("File Locations", heading2_style))
    elements.append(Paragraph("• <b>Output Folder</b>: <font face='Courier'>Desktop\\Finastra Output\\</font>", bullet_style))
    elements.append(Paragraph("• <b>Matched Files</b>: <font face='Courier'>MisysExotic_Call_*_matched.txt</font>", bullet_style))
    elements.append(Paragraph("• <b>Processed Files</b>: <font face='Courier'>Export_*_processed.sft</font>", bullet_style))

    elements.append(Spacer(1, 0.5*inch))

    # Footer
    footer_data = [[Paragraph("<i>Document prepared for Finastra Exotic Options processing team<br/>"
                              f"Last updated: {datetime.now().strftime('%B %Y')}</i>",
                              ParagraphStyle('footer', parent=body_style, fontSize=9, textColor=colors.HexColor('#6c757d'), alignment=TA_CENTER))]]
    footer_table = Table(footer_data, colWidths=[6.5*inch])
    footer_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 15),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(footer_table)

    # Build PDF
    doc.build(elements)
    print(f"✓ PDF created: {filename}")
    return filename

if __name__ == '__main__':
    create_pdf()
