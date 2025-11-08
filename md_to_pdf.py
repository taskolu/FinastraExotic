#!/usr/bin/env python3
"""
Convert markdown to PDF with page break support.
Add <!-- PAGEBREAK --> anywhere in the markdown to force a page break.
"""

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib import colors
from datetime import datetime
import re

def parse_markdown_to_pdf():
    """Read markdown file and convert to PDF"""

    # Read markdown
    with open('FINASTRA_EXOTIC_MACRO_GUIDE.md', 'r', encoding='utf-8') as f:
        md_content = f.read()

    # Create PDF
    filename = "FINASTRA_EXOTIC_MACRO_GUIDEeee.pdf"
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        rightMargin=0.75*inch,
        leftMargin=0.75*inch,
        topMargin=0.75*inch,
        bottomMargin=0.75*inch
    )

    elements = []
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

    # Split by page breaks first
    sections = md_content.split('<!-- PAGEBREAK -->')

    for section_idx, section in enumerate(sections):
        # Process each section
        lines = section.split('\n')

        i = 0
        while i < len(lines):
            line = lines[i].strip()

            if not line:
                i += 1
                continue

            # Check for table (starts with |)
            if line.startswith('|'):
                # Collect all table lines
                table_lines = []
                while i < len(lines) and lines[i].strip().startswith('|'):
                    table_lines.append(lines[i].strip())
                    i += 1

                # Parse table
                table_data = []
                for row_idx, row in enumerate(table_lines):
                    # Skip separator line (contains only |, -, and spaces)
                    if re.match(r'^[\|\-\s:]+$', row):
                        continue

                    # Split by | and clean
                    cells = [cell.strip() for cell in row.split('|')[1:-1]]

                    # Convert markdown formatting
                    formatted_cells = []
                    for cell in cells:
                        # Bold
                        cell = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', cell)
                        # Code
                        cell = re.sub(r'`(.+?)`', r'<font face="Courier">\1</font>', cell)
                        formatted_cells.append(cell)

                    # Use Paragraph for first row (headers)
                    if len(table_data) == 0:
                        table_data.append([Paragraph(f"<b>{cell}</b>", body_style) for cell in formatted_cells])
                    else:
                        table_data.append(formatted_cells)

                # Create table
                if table_data:
                    # Calculate column widths based on number of columns
                    num_cols = len(table_data[0])
                    col_width = 6.5*inch / num_cols

                    table = Table(table_data, colWidths=[col_width] * num_cols)
                    table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, -1), 9),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f8f9fa')),
                        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
                        ('LEFTPADDING', (0, 0), (-1, -1), 6),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                        ('TOPPADDING', (0, 0), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                    ]))
                    elements.append(table)
                    elements.append(Spacer(1, 0.2*inch))
                continue

            # Title (first H1)
            if line.startswith('# ') and section_idx == 0 and i < 3:
                elements.append(Spacer(1, 0.5*inch))
                elements.append(Paragraph(line[2:], title_style))
                i += 1
                continue

            # Subtitle (first H2)
            if line.startswith('## ') and section_idx == 0 and i < 5:
                elements.append(Paragraph(line[3:], subtitle_style))
                i += 1
                continue

            # H2 - Main sections
            if line.startswith('## '):
                elements.append(Paragraph(line[3:], heading1_style))
                i += 1
                continue

            # H3 - Subsections
            if line.startswith('### '):
                elements.append(Paragraph(line[4:], heading2_style))
                i += 1
                continue

            # H4 - Sub-subsections
            if line.startswith('#### '):
                elements.append(Paragraph(line[5:], heading3_style))
                i += 1
                continue

            # Horizontal rules
            if line.startswith('---'):
                elements.append(Spacer(1, 0.2*inch))
                i += 1
                continue

            # Bullet points
            if line.startswith('- ') or line.startswith('• '):
                text = line[2:]
                # Convert markdown bold
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
                elements.append(Paragraph('• ' + text, bullet_style))
                i += 1
                continue

            # Numbered lists
            if re.match(r'^\d+\.\s', line):
                text = re.sub(r'^\d+\.\s', '', line)
                # Convert markdown bold
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
                elements.append(Paragraph(text, bullet_style))
                i += 1
                continue

            # Regular paragraphs
            if line:
                # Convert markdown bold
                text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
                # Convert markdown code
                text = re.sub(r'`(.+?)`', r'<font face="Courier">\1</font>', text)
                elements.append(Paragraph(text, body_style))

            i += 1

        # Add page break between sections (except after the last one)
        if section_idx < len(sections) - 1:
            elements.append(PageBreak())

    # Build PDF
    doc.build(elements)
    print(f"✓ PDF created: {filename}")
    return filename

if __name__ == '__main__':
    parse_markdown_to_pdf()
