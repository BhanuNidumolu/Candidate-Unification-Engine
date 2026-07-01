"""
Programmatic compiler for the Technical Design PDF.
Generates an A4 Landscape System Architecture Design Specification
inspired by Stripe Engineering and Google DeepMind documentation.
Saves to 'NidumoluBhanuPrasad_bhanunidumolu@gmail.com_Eightfold.pdf'.
"""

import os
import sys

def draw_pipeline_diagram():
    from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
    from reportlab.lib import colors
    
    # 770 wide, 30 high (Prominent horizontal flowchart)
    d = Drawing(770, 30)
    
    # Background container for the diagram
    d.add(Rect(0, 0, 770, 30, fillColor=colors.HexColor("#F8FAFC"), strokeColor=colors.HexColor("#E2E8F0"), strokeWidth=0.5, rx=4, ry=4))
    
    box_height = 16
    y = 7
    
    # Progressive Colors mapping
    # Ingest -> grey, Detect/Extract -> Blue, Norm/Merge -> Teal, Score -> Indigo, Project/Validate -> Slate, JSON -> Blue light
    color_map = [
        ("#F1F5F9", "#475569", "#64748B"),  # Ingest
        ("#2563EB", "#FFFFFF", "#1D4ED8"),  # Detect
        ("#2563EB", "#FFFFFF", "#1D4ED8"),  # Extract
        ("#0D9488", "#FFFFFF", "#0F766E"),  # Normalize
        ("#0D9488", "#FFFFFF", "#0F766E"),  # Merge
        ("#4F46E5", "#FFFFFF", "#4338CA"),  # Score
        ("#1E293B", "#FFFFFF", "#0F172A"),  # Project
        ("#1E293B", "#FFFFFF", "#0F172A"),  # Validate
        ("#EFF6FF", "#2563EB", "#3B82F6")   # Output JSON
    ]
    
    steps = [
        "📄 SOURCES", 
        "🔍 DETECT", 
        "📥 EXTRACT", 
        "⚙️ NORM", 
        "🔀 MERGE", 
        "⭐ SCORE", 
        "🎯 PROJECT", 
        "✔ VALIDATE", 
        "📄 JSON OUT"
    ]
    
    box_width = 56
    gap = 24
    start_x = 35
    
    for i, step in enumerate(steps):
        x = start_x + i * (box_width + gap)
        bg, text_color, border = color_map[i]
        
        # Rounded border box
        d.add(Rect(x, y, box_width, box_height, fillColor=colors.HexColor(bg), strokeColor=colors.HexColor(border), strokeWidth=0.6, rx=2, ry=2))
        d.add(String(x + box_width/2, y + 5.5, step, fontName="Helvetica-Bold", fontSize=4.8, textAnchor="middle", fillColor=colors.HexColor(text_color)))
        
        # Connecting Arrow to next step
        if i < len(steps) - 1:
            arrow_x = x + box_width
            arrow_y = y + box_height/2
            d.add(Line(arrow_x, arrow_y, arrow_x + gap, arrow_y, strokeColor=colors.HexColor("#CBD5E1"), strokeWidth=0.8))
            d.add(Polygon([
                arrow_x + gap, arrow_y, 
                arrow_x + gap - 4, arrow_y + 1.8, 
                arrow_x + gap - 4, arrow_y - 1.8
            ], fillColor=colors.HexColor("#CBD5E1"), strokeColor=colors.HexColor("#CBD5E1")))
            
    return d

def generate_design_document():
    try:
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    except ImportError:
        print("reportlab is not installed. Skipping PDF compilation.", file=sys.stderr)
        return

    output_filename = "NidumoluBhanuPrasad_bhanunidumolu@gmail.com_Eightfold.pdf"
    current_dir = os.path.dirname(os.path.abspath(__file__)) if __file__ else "."
    output_path = os.path.join(current_dir, output_filename)

    # Margins setup - 0.5 inch margins for clean landscape layout
    margin = 36
    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin
    )

    styles = getSampleStyleSheet()
    
    # Premium Colors
    c_primary = colors.HexColor("#2563EB")     # Electric Blue
    c_dark = colors.HexColor("#0F172A")        # Dark Navy
    c_gray = colors.HexColor("#64748B")        # Muted Gray
    c_bg = colors.HexColor("#FFFFFF")          # Card Background
    c_light_bg = colors.HexColor("#F8FAFC")    # Highlight Panel Background
    c_border = colors.HexColor("#E2E8F0")      # Separators and Card borders

    # Typography Styling
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=c_dark,
        spaceAfter=1
    )

    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=c_primary,
        spaceAfter=5
    )

    meta_text = ParagraphStyle(
        'Meta',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.8,
        textColor=c_gray
    )

    section_header_style = ParagraphStyle(
        'SecHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        textColor=c_primary,
        spaceAfter=4
    )

    cell_bold = ParagraphStyle(
        'CBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7,
        leading=9.2,
        textColor=c_dark
    )

    cell_body = ParagraphStyle(
        'CBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=6.8,
        leading=9.2,
        textColor=c_dark
    )

    story = []

    # 1. HEADER TITLE SECTION (Slightly reduced font sizes to guarantee 1-page fit)
    story.append(Paragraph("Candidate Profile Unification Pipeline", title_style))
    story.append(Paragraph("TECHNICAL DESIGN & SYSTEM SPECIFICATION", subtitle_style))
    
    # Metadata horizontal grid (Stripe style)
    meta_row = (
        "👤 <b>Candidate:</b> Nidumolu Bhanu Prasad &nbsp;&bull;&nbsp; "
        "📧 <b>Email:</b> bhanunidumolu@gmail.com &nbsp;&bull;&nbsp; "
        "🏷 <b>Assignment:</b> Eightfold AI Coding Challenge &nbsp;&bull;&nbsp; "
        "Version v1.0 &nbsp;&bull;&nbsp; "
        "📅 July 1, 2026"
    )
    story.append(Paragraph(meta_row, meta_text))
    story.append(Spacer(1, 4))
    
    # Thin divider line below header
    divider = Table([[""]], colWidths=[770])
    divider.setStyle(TableStyle([
        ('LINEABOVE', (0,0), (-1,-1), 0.5, c_border),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(divider)
    story.append(Spacer(1, 6))

    # Highlighted Callout Box: Problem Statement
    problem_flow = []
    problem_flow.append(Paragraph(
        "<b>Problem Statement:</b> Build a configurable pipeline that ingests heterogeneous candidate profiles "
        "from structured (JSON) and unstructured (PDF, TXT) inputs, extracts and normalizes entities, matches duplicates "
        "under prioritized identities, and delivers runtime-projected outputs validated against Draft-7 JSON schemas.",
        cell_body
    ))
    callout_table = Table([[problem_flow]], colWidths=[770])
    callout_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_light_bg),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 0.5, c_border),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(callout_table)
    story.append(Spacer(1, 8))

    # 2. VECTOR TIMELINE FLOWCHART
    story.append(draw_pipeline_diagram())
    story.append(Spacer(1, 10))

    # Helper function to construct rounded section cards
    def make_design_card(title, flowables, card_width=370):
        content_wrapper = []
        content_wrapper.append(Paragraph(title, section_header_style))
        content_wrapper.append(Spacer(1, 4))
        content_wrapper.extend(flowables)
        
        card_table = Table([[content_wrapper]], colWidths=[card_width])
        card_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), c_bg),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('BOX', (0,0), (-1,-1), 0.5, c_border),
            ('TOPPADDING', (0,0), (-1,-1), 8),
            ('BOTTOMPADDING', (0,0), (-1,-1), 8),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        return card_table

    # --- CARD 1 (Top-Left): Pipeline Stages (Checklist layout) ---
    c1_items = [
        ("✓ DETECT", "Resolves format types (PDF, JSON, TXT) via extensions & magic bytes."),
        ("✓ EXTRACT", "Direct JSON ingestion. Uses pdfplumber + spaCy NER/Regex for text."),
        ("✓ NORMALIZE", "Converts dates to ISO 8601, phones to E.164, and skill abbreviations."),
        ("✓ MERGE", "Clusters candidate profiles. Merges lists and resolves text conflicts."),
        ("✓ SCORE & VALID", "Averages confidence ratings and validates shapes against target schemas.")
    ]
    c1_flow = []
    for label, desc in c1_items:
        c1_flow.append(Paragraph(f"<b>{label}</b> &mdash; {desc}", cell_body))
        c1_flow.append(Spacer(1, 3))
    card_1 = make_design_card("⚙️ Pipeline Processing Stages", c1_flow, 370)

    # --- CARD 2 (Top-Right): Merge Strategy (Clean bullet lists) ---
    c2_items = [
        ("• Matching Priority:", "Checks Email overlap &rarr; Phone overlap &rarr; Name checks (case-insensitive)."),
        ("• Conflict Resolution:", "Resolves string fields to the source with the highest confidence value."),
        ("• Deduplication:", "Computes set unions on flat lists (skills, emails, phones) cased."),
        ("• Separation:", "Profiles sharing zero identifiers are separated into separate candidate outputs.")
    ]
    c2_flow = []
    for label, desc in c2_items:
        c2_flow.append(Paragraph(f"<b>{label}</b> {desc}", cell_body))
        c2_flow.append(Spacer(1, 3.8))
    card_2 = make_design_card("🤝 Match & Merge Resolution Policy", c2_flow, 370)

    # --- CARD 3 (Bottom-Left): Canonical Schema (Checklist Layout) ---
    c3_items = [
        ("✓ full_name:", "Candidate string name representation."),
        ("✓ emails & phones:", "Standardized E.164 phone array and lowercased emails."),
        ("✓ links map:", "URL mapping records for Github and LinkedIn social links."),
        ("✓ skills list:", "Expanded cased canonical technology dictionary strings."),
        ("✓ education & experience:", "Nested lists containing titles, institutions, GPAs, and dates."),
        ("✓ provenance & confidence:", "Audit logs mapping fields to file sources, with field weights.")
    ]
    c3_flow = []
    for label, desc in c3_items:
        c3_flow.append(Paragraph(f"<b>{label}</b> {desc}", cell_body))
        c3_flow.append(Spacer(1, 3.2))
    card_3 = make_design_card("📊 Canonical Schema Specifications", c3_flow, 370)

    # --- CARD 4 (Bottom-Right): Runtime Projection (Checklist Layout) ---
    c4_items = [
        ("✓ 🧩 Path Mapping:", "Evaluates nested dots (links.linkedin) and list indexes (emails[0])."),
        ("✓ 🔄 Remapping:", "Renames canonical properties into target keys dynamically."),
        ("✓ 📦 JSON Projection:", "Converts stable canonical records to dynamic target layouts."),
        ("✓ ✔ Validation:", "Validation checks run after projection, ensuring schema correctness."),
        ("✓ ⚠️ Missing Values:", "on_missing options: 'null' (assigns null), 'omit' (skips), or 'error' (logs error).")
    ]
    c4_flow = []
    for label, desc in c4_items:
        c4_flow.append(Paragraph(f"<b>{label}</b> {desc}", cell_body))
        c4_flow.append(Spacer(1, 4.4))
    card_4 = make_design_card("🎯 Output Projection Specifications", c4_flow, 370)

    # 3. 2x2 MAIN GRID TABLE
    grid_rows = [
        [card_1, "", card_2],
        ["", "", ""],
        [card_3, "", card_4]
    ]
    # Spacing row height = 10pt
    grid_table = Table(grid_rows, colWidths=[370, 30, 370], rowHeights=[115, 8, 115])
    grid_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(grid_table)
    story.append(Spacer(1, 8))

    # 4. SAFETY, SCALABILITY & TRADE-OFFS PANEL (Full landscape width box)
    safety_c1 = [
        Paragraph("<b>🛡️ Handled Safety Cases</b>", cell_bold),
        Paragraph("✓ Corrupt Ingest Recovery", cell_body),
        Paragraph("✓ Malformed Phone defaults", cell_body),
        Paragraph("✓ Default Year-Only dates", cell_body)
    ]
    safety_c2 = [
        Paragraph("<b>✖ Deliberate Out-of-Scope</b>", cell_bold),
        Paragraph("✖ AI Semantic entity matching", cell_body),
        Paragraph("✖ OCR scanning for images", cell_body),
        Paragraph("✖ Direct database connections", cell_body)
    ]
    safety_c3 = [
        Paragraph("<b>⚡ Engine Complexity & Scale</b>", cell_bold),
        Paragraph("⚡ Deterministic O(N) Complexity", cell_body),
        Paragraph("⚡ Parallel worker threads scaling", cell_body),
        Paragraph("⚡ Independent pipeline stages", cell_body)
    ]
    
    t_safety = Table([[safety_c1, safety_c2, safety_c3]], colWidths=[250, 250, 250])
    t_safety.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), c_light_bg),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOX', (0,0), (-1,-1), 0.5, c_border),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
        ('RIGHTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(t_safety)
    story.append(Spacer(1, 8))

    # Divider line above footer
    divider2 = Table([[""]], colWidths=[770])
    divider2.setStyle(TableStyle([
        ('LINEABOVE', (0,0), (-1,-1), 0.5, c_border),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(divider2)
    story.append(Spacer(1, 4))
    
    # 5. FOOTER NOTE
    footer_text = ParagraphStyle('Foot', parent=styles['Normal'], fontName='Helvetica-Oblique', fontSize=6.5, textColor=c_gray)
    footer_table = Table([
        [
            Paragraph("Technical Design and System Architecture Summary  |  Confidential", footer_text),
            Paragraph("Prepared in Python using ReportLab A4 landscape flowables", ParagraphStyle('FootR', parent=footer_text, alignment=TA_RIGHT))
        ]
    ], colWidths=[385, 385])
    footer_table.setStyle(TableStyle([
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))
    story.append(footer_table)

    # Build PDF
    doc.build(story)
    print("PDF Generation complete.", file=sys.stderr)

if __name__ == "__main__":
    generate_design_document()
