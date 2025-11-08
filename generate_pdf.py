#!/usr/bin/env python3
"""
Generate professional PDF documentation for Finastra Exotic Macro
Enhanced with improved layout, styling, and table formatting
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Frame, PageTemplate
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from datetime import datetime

# Custom page template with headers and footers
class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont('Helvetica', 9)

        # Header
        if self.getPageNumber() > 1:  # Skip header on first page
            self.setFillColor(colors.HexColor('#667eea'))
            self.setFont('Helvetica-Bold', 10)
            self.drawString(0.75*inch, letter[1] - 0.5*inch, "Finastra Exotic Option Macro")
            self.setFont('Helvetica', 9)
            self.setFillColor(colors.HexColor('#6c757d'))
            self.drawRightString(letter[0] - 0.75*inch, letter[1] - 0.5*inch, "User Guide & Technical Documentation")
            # Header line
            self.setStrokeColor(colors.HexColor('#667eea'))
            self.setLineWidth(0.5)
            self.line(0.75*inch, letter[1] - 0.55*inch, letter[0] - 0.75*inch, letter[1] - 0.55*inch)

        # Footer
        self.setFillColor(colors.HexColor('#6c757d'))
        self.setFont('Helvetica', 9)
        page_num = f"Page {self.getPageNumber()} of {page_count}"
        self.drawCentredString(letter[0]/2, 0.5*inch, page_num)

        # Footer line
        self.setStrokeColor(colors.HexColor('#dee2e6'))
        self.setLineWidth(0.5)
        self.line(0.75*inch, 0.65*inch, letter[0] - 0.75*inch, 0.65*inch)

        self.restoreState()

def create_pdf():
    # Create PDF with custom canvas for page numbers
    filename = "FINASTRA_EXOTIC_MACRO_GUIDEEE.pdf"
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=1*inch,
        bottomMargin=0.9*inch
    )

    # Container for elements
    elements = []

    # Define styles
    styles = getSampleStyleSheet()

    # Custom styles with enhanced typography
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=32,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=16,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
        leading=38
    )

    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Normal'],
        fontSize=16,
        textColor=colors.HexColor('#495057'),
        spaceAfter=40,
        alignment=TA_CENTER,
        fontName='Helvetica',
        leading=20
    )

    heading1_style = ParagraphStyle(
        'CustomHeading1',
        parent=styles['Heading1'],
        fontSize=20,
        textColor=colors.HexColor('#667eea'),
        spaceAfter=14,
        spaceBefore=24,
        fontName='Helvetica-Bold',
        leading=24,
        borderWidth=0,
        borderPadding=0,
        borderColor=colors.HexColor('#667eea'),
        leftIndent=0
    )

    heading2_style = ParagraphStyle(
        'CustomHeading2',
        parent=styles['Heading2'],
        fontSize=15,
        textColor=colors.HexColor('#495057'),
        spaceAfter=12,
        spaceBefore=18,
        fontName='Helvetica-Bold',
        leading=18
    )

    heading3_style = ParagraphStyle(
        'CustomHeading3',
        parent=styles['Heading2'],
        fontSize=13,
        textColor=colors.HexColor('#495057'),
        spaceAfter=10,
        spaceBefore=14,
        fontName='Helvetica-Bold',
        leading=16
    )

    body_style = ParagraphStyle(
        'CustomBody',
        parent=styles['Normal'],
        fontSize=10.5,
        textColor=colors.HexColor('#212529'),
        spaceAfter=12,
        alignment=TA_JUSTIFY,
        leading=15
    )

    bullet_style = ParagraphStyle(
        'CustomBullet',
        parent=styles['Normal'],
        fontSize=10.5,
        textColor=colors.HexColor('#212529'),
        leftIndent=20,
        spaceAfter=8,
        leading=15
    )

    # Title Page with enhanced visual design
    elements.append(Spacer(1, 1.2*inch))

    # Decorative top bar
    title_decoration = Table([['']], colWidths=[6.5*inch])
    title_decoration.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#667eea')),
        ('LINEABOVE', (0, 0), (-1, 0), 4, colors.HexColor('#667eea')),
    ]))
    elements.append(title_decoration)
    elements.append(Spacer(1, 0.4*inch))

    elements.append(Paragraph("Finastra Exotic Option Macro", title_style))
    elements.append(Paragraph("User Guide & Technical Documentation", subtitle_style))
    elements.append(Spacer(1, 0.2*inch))

    # Version badge
    version_text = Paragraph("<font size=11 color='#6c757d'><b>Version 1.0</b> | January 2025</font>",
                            ParagraphStyle('version', alignment=TA_CENTER))
    elements.append(version_text)
    elements.append(Spacer(1, 0.5*inch))

    # Executive Summary Box with enhanced styling
    summary_data = [[Paragraph("<font size=13 color='#667eea'><b>📋 Executive Summary</b></font><br/><br/>"
        "The Finastra Exotic Option Macro is an automated tool that processes exotic option deals "
        "between bank SWIFT messages and Finastra system exports. It reduces manual processing time "
        "from hours to minutes while ensuring accuracy in deal matching and template application."
        "<br/><br/>"
        "<font color='#667eea'><b>Key Benefits:</b></font><br/>"
        "• <b>⚡ Speed</b>: Reduces processing time from hours to seconds<br/>"
        "• <b>✓ Accuracy</b>: Automated matching eliminates human error<br/>"
        "• <b>👁 Visibility</b>: Clear logging shows matched/unmatched deals with warnings<br/>"
        "• <b>📊 Compliance</b>: Ensures consistent template application", body_style)]]

    summary_table = Table(summary_data, colWidths=[6.5*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0f4ff')),
        ('BOX', (0, 0), (-1, -1), 3, colors.HexColor('#667eea')),
        ('LEFTPADDING', (0, 0), (-1, -1), 20),
        ('RIGHTPADDING', (0, 0), (-1, -1), 20),
        ('TOPPADDING', (0, 0), (-1, -1), 18),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 18),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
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

    # Before/After comparison table with enhanced styling
    header_before = ParagraphStyle('HeaderBefore', parent=body_style, fontSize=13, textColor=colors.white, fontName='Helvetica-Bold', alignment=TA_CENTER)
    header_after = ParagraphStyle('HeaderAfter', parent=body_style, fontSize=13, textColor=colors.white, fontName='Helvetica-Bold', alignment=TA_CENTER)

    comparison_data = [
        [Paragraph("❌ Before", header_before), Paragraph("✓ After", header_after)],
        [Paragraph("<b>Manual Processing:</b><br/>• Several hours of work<br/>• High effort required", body_style),
         Paragraph("<b>Automated Processing:</b><br/>• Completes in seconds<br/>• Minimal effort required", body_style)],
        [Paragraph("<b>Risk Areas:</b><br/>• Identifying matching deals<br/>• Applying correct templates<br/>• Tracking unmatched deals<br/>• Human error in data entry", body_style),
         Paragraph("<b>Automated Accuracy:</b><br/>• 100% accurate matching<br/>• Automatic template application<br/>• Complete audit trail<br/>• Error-free processing", body_style)]
    ]

    comparison_table = Table(comparison_data, colWidths=[3.25*inch, 3.25*inch])
    comparison_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#dc3545')),
        ('BACKGROUND', (1, 0), (1, 0), colors.HexColor('#198754')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10.5),
        ('BACKGROUND', (0, 1), (0, -1), colors.HexColor('#fff3cd')),
        ('BACKGROUND', (1, 1), (1, -1), colors.HexColor('#d1e7dd')),
        ('GRID', (0, 0), (-1, -1), 1.5, colors.HexColor('#dee2e6')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#495057')),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fff9e6'), colors.HexColor('#e8f5e9')]),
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

    # Bank templates table with enhanced styling and better readability
    header_style = ParagraphStyle(
        'TableHeader',
        parent=body_style,
        fontSize=9,
        textColor=colors.white,
        alignment=TA_CENTER,
        leading=11,
        fontName='Helvetica-Bold'
    )

    cell_style = ParagraphStyle(
        'TableCell',
        parent=body_style,
        fontSize=8.5,
        alignment=TA_CENTER,
        leading=10.5
    )

    bank_name_style = ParagraphStyle(
        'BankName',
        parent=body_style,
        fontSize=9,
        alignment=TA_CENTER,
        leading=11,
        fontName='Helvetica-Bold'
    )

    bank_template_data = [
        [Paragraph("<b>Bank</b>", header_style),
         Paragraph("<b>Mode</b>", header_style),
         Paragraph("<b>:14M:</b><br/><font size=7>Barrier<br/>Time Type</font>", header_style),
         Paragraph("<b>:29O:</b><br/><font size=7>Continuous<br/>Time Period</font>", header_style),
         Paragraph("<b>:29J:</b><br/><font size=7>Location/Time<br/>Start Date</font>", header_style),
         Paragraph("<b>:14O:</b><br/><font size=7>Barrier Det.<br/>Source</font>", header_style),
         Paragraph("<b>:14N:</b><br/><font size=7>Spot<br/>Market</font>", header_style),
         Paragraph("<b>:30I:</b><br/><font size=7>Barrier<br/>Monitor</font>", header_style)],
        [Paragraph("<b>SOCGEN</b>", bank_name_style), "DISC", "→DISC",
         Paragraph("→:29J:<br/><font size=7>trim last 4</font>", cell_style), "✓", "—", "—", "Smart"],
        [Paragraph("<b>SOCGEN</b>", bank_name_style), "CONT", "—", "Remove", "—", "—", "—", "—"],
        [Paragraph("<b>MLI</b>", bank_name_style), "DISC", "→DISC", "Remove", "—", "Add EXPI", "—", "Smart"],
        [Paragraph("<b>MLI</b>", bank_name_style), "CONT", "—", "Remove", "—", "—", "Add GLOB", "—"],
        [Paragraph("<b>BARCLAYS</b>", bank_name_style), "DISC", "→DISC",
         Paragraph("→:29J:<br/><font size=7>trim last 4</font>", cell_style), "✓", "—", "—", "—"],
        [Paragraph("<b>BARCLAYS</b>", bank_name_style), "CONT", "—", "—", "—", "—", "—", "—"],
        [Paragraph("<b>CITI</b>", bank_name_style), "CONT", "—", "Remove", "—", "—", "—", "—"],
        [Paragraph("<b>CITI</b>", bank_name_style), "DISC",
         Paragraph("<i>Not impl.</i>", cell_style), "—", "—", "—", "—", "—"],
        [Paragraph("<b>DEUT</b>", bank_name_style), "CONT", "—", "Remove", "—", "—", "Add GLOB", "Smart"],
        [Paragraph("<b>DEUT</b>", bank_name_style), "DISC",
         Paragraph("<i>Not impl.</i>", cell_style), "—", "—", "—", "—", "—"]
    ]

    bank_template_table = Table(bank_template_data, colWidths=[0.75*inch, 0.52*inch, 0.7*inch, 0.98*inch, 0.88*inch, 0.75*inch, 0.65*inch, 0.77*inch])
    bank_template_table.setStyle(TableStyle([
        # Header row styling with gradient effect
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#495057')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),

        # Data rows - improved color coding by bank
        ('BACKGROUND', (0, 1), (-1, 2), colors.HexColor('#e3f2fd')),   # SOCGEN (light blue)
        ('BACKGROUND', (0, 3), (-1, 4), colors.HexColor('#fff9e6')),   # MLI (light yellow)
        ('BACKGROUND', (0, 5), (-1, 6), colors.HexColor('#e8f5e9')),   # BARCLAYS (light green)
        ('BACKGROUND', (0, 7), (-1, 8), colors.HexColor('#ffe0b2')),   # CITI (light orange)
        ('BACKGROUND', (0, 9), (-1, 10), colors.HexColor('#e0f2f1')),  # DEUT (light teal)

        # Alternating row emphasis within banks
        ('LINEBELOW', (0, 2), (-1, 2), 1.5, colors.HexColor('#bdbdbd')),
        ('LINEBELOW', (0, 4), (-1, 4), 1.5, colors.HexColor('#bdbdbd')),
        ('LINEBELOW', (0, 6), (-1, 6), 1.5, colors.HexColor('#bdbdbd')),
        ('LINEBELOW', (0, 8), (-1, 8), 1.5, colors.HexColor('#bdbdbd')),

        # Font styling
        ('FONTSIZE', (0, 1), (-1, -1), 8.5),

        # Grid and borders
        ('GRID', (0, 0), (-1, -1), 0.75, colors.HexColor('#bdbdbd')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#495057')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#495057')),

        # Padding for better spacing
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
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

    # Enhanced step 1 table with better visual hierarchy
    step_num_style = ParagraphStyle(
        'StepNumber',
        parent=body_style,
        fontSize=16,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        alignment=TA_CENTER
    )

    step1_data = [
        [Paragraph("1", step_num_style),
         Paragraph("<b>📁 Required Files</b><br/>"
                  "• Export all exotic option deals to get <font face='Courier'>Export_*.sft</font> file<br/>"
                  "• Exotic Call file: <font face='Courier'>MisysExotic_Call_*.txt</font><br/>"
                  "• Exotic PUT file: <font face='Courier'>MisysExotic_Put_*.txt</font>", body_style)],
        [Paragraph("2", step_num_style),
         Paragraph("<b>▶ Run Matching</b><br/>"
                  "• Launch the Finastra Exotic Macro application<br/>"
                  "• Drag and drop all 3 files into the <b>Step 1</b> drop zone<br/>"
                  "• Click <b>\"Generate TXT\"</b> button", body_style)],
        [Paragraph("3", step_num_style),
         Paragraph("<b>📊 Review Results</b><br/>"
                  "• Click <b>\"View Log\"</b> to see detailed matching report<br/>"
                  "• Click <b>\"Copy References\"</b> to copy TGBV reference numbers<br/>"
                  "• Output file saved to: <font face='Courier'>Desktop\\Finastra Output\\MisysExotic_Call_*.txt</font>", body_style)],
        [Paragraph("4", step_num_style),
         Paragraph("<b>⬆ Upload to Finastra</b><br/>"
                  "• Import the matched output .txt file back into Finastra system", body_style)]
    ]

    step1_table = Table(step1_data, colWidths=[0.5*inch, 6.0*inch])
    step1_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (0, -1), 16),
        ('ROWBACKGROUNDS', (1, 0), (1, -1), [colors.HexColor('#f8f9fa'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 1.5, colors.HexColor('#dee2e6')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#667eea')),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 14),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
    ]))
    elements.append(step1_table)

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Step 2: Fix DISC/CONT", heading2_style))
    elements.append(Paragraph("<b>Purpose</b>: Apply bank-specific templates to deals that weren't matched in Step 1.", body_style))
    elements.append(Paragraph("<b>Instructions:</b>", body_style))

    # Enhanced step 2 table matching step 1 style
    step2_data = [
        [Paragraph("1", step_num_style),
         Paragraph("<b>📤 Export Unmatched Deals</b><br/>"
                  "• In Finastra, filter for unmatched deals<br/>"
                  "• Export these unmatched deals to new <font face='Courier'>Export_*.sft</font> file", body_style)],
        [Paragraph("2", step_num_style),
         Paragraph("<b>🔧 Run Template Processing</b><br/>"
                  "• Drag and drop the SFT file into <b>Step 2</b> drop zone<br/>"
                  "• Click <b>\"FIX\"</b> button<br/>"
                  "• System applies appropriate templates based on bank identifiers", body_style)],
        [Paragraph("3", step_num_style),
         Paragraph("<b>📊 Review Results</b><br/>"
                  "• Click <b>\"View Log\"</b> to see processing details<br/>"
                  "• Status shows how many deals were kept vs. dropped<br/>"
                  "• Output file saved to: <font face='Courier'>Desktop\\Finastra Output\\</font>", body_style)],
        [Paragraph("4", step_num_style),
         Paragraph("<b>⬆ Upload to Finastra</b><br/>"
                  "• Import the processed file back into Finastra system", body_style)]
    ]

    step2_table = Table(step2_data, colWidths=[0.5*inch, 6.0*inch])
    step2_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#198754')),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (0, -1), 16),
        ('ROWBACKGROUNDS', (1, 0), (1, -1), [colors.HexColor('#f8f9fa'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 1.5, colors.HexColor('#dee2e6')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#198754')),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 14),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 14),
    ]))
    elements.append(step2_table)

    elements.append(Spacer(1, 0.5*inch))

    # Technical Details Section
    elements.append(Paragraph("Technical Details", heading1_style))

    elements.append(Paragraph("Matching Criteria", heading2_style))
    elements.append(Paragraph("The system compares these SWIFT message fields:", body_style))

    # Enhanced matching criteria table
    table_header_style = ParagraphStyle(
        'TableHeaderWhite',
        parent=body_style,
        fontSize=11,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        alignment=TA_LEFT
    )

    criteria_data = [
        [Paragraph("<b>Field</b>", table_header_style),
         Paragraph("<b>Description</b>", table_header_style),
         Paragraph("<b>SWIFT Tag</b>", table_header_style)],
        [Paragraph("<b>Party A</b>", body_style), "Counterparty BIC/Name", Paragraph("<font face='Courier'><b>:82A:</b></font>", body_style)],
        [Paragraph("<b>Direction</b>", body_style), "Buy/Sell indicator", Paragraph("<font face='Courier'><b>:17V:</b></font>", body_style)],
        [Paragraph("<b>Call Amount</b>", body_style), "Call currency and amount", Paragraph("<font face='Courier'><b>:33B:</b></font>", body_style)],
        [Paragraph("<b>Put Amount</b>", body_style), "Put currency and amount", Paragraph("<font face='Courier'><b>:32B:</b></font>", body_style)],
        [Paragraph("<b>Expiry Date</b>", body_style), "Option expiration date", Paragraph("<font face='Courier'><b>:30X:</b></font>", body_style)],
        [Paragraph("<b>Settlement</b>", body_style), "Final settlement date", Paragraph("<font face='Courier'><b>:30F:</b></font>", body_style)]
    ]

    criteria_table = Table(criteria_data, colWidths=[1.5*inch, 3.2*inch, 1.8*inch])
    criteria_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (0, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'LEFT'),
        ('ALIGN', (2, 0), (2, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f8f9fa'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#667eea')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#667eea')),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(criteria_table)

    elements.append(Spacer(1, 0.2*inch))
    elements.append(Paragraph("Warning Types", heading2_style))

    # Enhanced warning types table
    warning_header_style = ParagraphStyle(
        'WarningHeader',
        parent=body_style,
        fontSize=11,
        textColor=colors.white,
        fontName='Helvetica-Bold',
        alignment=TA_LEFT
    )

    warning_data = [
        [Paragraph("<b>⚠ Warning Type</b>", warning_header_style),
         Paragraph("<b>Meaning</b>", warning_header_style),
         Paragraph("<b>Action Required</b>", warning_header_style)],
        [Paragraph("<b>Direction Mismatch</b>", body_style),
         "Buy/Sell indicator differs between systems",
         "Verify correct direction in Finastra"],
        [Paragraph("<b>Amounts Swapped</b>", body_style),
         "Call/Put amounts appear reversed",
         "Check if currency pairs are swapped"],
        [Paragraph("<b>Dates Swapped</b>", body_style),
         "Day and month appear reversed (e.g., 2/7 vs 7/2)",
         "Verify correct date format with bank"],
        [Paragraph("<b>Date Difference</b>", body_style),
         "One date differs by 1-3 days",
         "Confirm settlement/expiry date accuracy"]
    ]

    warning_table = Table(warning_data, colWidths=[1.8*inch, 2.4*inch, 2.3*inch])
    warning_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#fd7e14')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#fff3cd'), colors.HexColor('#fffaeb')]),
        ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
        ('BOX', (0, 0), (-1, -1), 2, colors.HexColor('#fd7e14')),
        ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#fd7e14')),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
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

    # Build PDF with custom canvas for page numbers
    doc.build(elements, canvasmaker=NumberedCanvas)
    print(f"✓ PDF created: {filename}")
    return filename

if __name__ == '__main__':
    create_pdf()
