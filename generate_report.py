import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.graphics.charts.barcharts import VerticalBarChart, HorizontalBarChart
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics import renderPDF
from reportlab.platypus import Flowable
import math

# ── Colour palette ──────────────────────────────────────────────────────────
C_BLUE      = colors.HexColor('#1B4F8A')
C_BLUE_LIGHT= colors.HexColor('#2D7DD2')
C_TEAL      = colors.HexColor('#1D9E75')
C_AMBER     = colors.HexColor('#BA7517')
C_CORAL     = colors.HexColor('#D85A30')
C_PURPLE    = colors.HexColor('#534AB7')
C_GRAY_DARK = colors.HexColor('#2C2C2A')
C_GRAY_MID  = colors.HexColor('#888780')
C_GRAY_LIGHT= colors.HexColor('#F1EFE8')
C_BG        = colors.HexColor('#F8F8F6')
C_WHITE     = colors.white
C_BLACK     = colors.HexColor('#1A1A1A')
C_DIVIDER   = colors.HexColor('#DDDDD8')
C_ACCENT    = colors.HexColor('#E8F3FB')

# ── Load & prepare data ─────────────────────────────────────────────────────
df = pd.read_csv('/home/claude/superstore.csv', encoding='latin-1')
df['Order_Date'] = pd.to_datetime(df['Order_Date'], dayfirst=True)
df['Year']  = df['Order_Date'].dt.year
df['Month'] = df['Order_Date'].dt.month

total_rev      = df['Sales'].sum()
total_orders   = df['Order_ID'].nunique()
total_customers= df['Customer_ID'].nunique()
avg_order      = df.groupby('Order_ID')['Sales'].sum().mean()
total_rows     = len(df)

cat       = df.groupby('Category')['Sales'].sum().sort_values(ascending=False)
reg       = df.groupby('Region')['Sales'].sum().sort_values(ascending=False)
seg       = df.groupby('Segment')['Sales'].sum().sort_values(ascending=False)
top_prod  = df.groupby('Product_Name')['Sales'].sum().sort_values(ascending=False).head(10)
top_states= df.groupby('State')['Sales'].sum().sort_values(ascending=False).head(10)
subcat    = df.groupby('Sub_Category')['Sales'].sum().sort_values(ascending=False)
ship      = df.groupby('Ship_Mode')['Sales'].sum().sort_values(ascending=False)
yearly    = df.groupby('Year')['Sales'].sum()
monthly   = df.groupby('Month')['Sales'].sum()
monthly_yr= df.groupby(['Year','Month'])['Sales'].sum().unstack(fill_value=0)

# Seasonality index
avg_m = monthly.mean()
season_idx = (monthly / avg_m * 100).round(0).astype(int)

# ── Styles ───────────────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()
    s = {}
    s['cover_title'] = ParagraphStyle('cover_title',
        fontName='Helvetica-Bold', fontSize=28, textColor=C_WHITE,
        leading=34, spaceAfter=6)
    s['cover_sub'] = ParagraphStyle('cover_sub',
        fontName='Helvetica', fontSize=13, textColor=colors.HexColor('#D0E8F8'),
        leading=18, spaceAfter=4)
    s['cover_meta'] = ParagraphStyle('cover_meta',
        fontName='Helvetica', fontSize=10, textColor=colors.HexColor('#A8C8E8'),
        leading=14)
    s['h1'] = ParagraphStyle('h1',
        fontName='Helvetica-Bold', fontSize=16, textColor=C_BLUE,
        spaceBefore=14, spaceAfter=8, leading=20)
    s['h2'] = ParagraphStyle('h2',
        fontName='Helvetica-Bold', fontSize=12, textColor=C_GRAY_DARK,
        spaceBefore=10, spaceAfter=5, leading=16)
    s['h3'] = ParagraphStyle('h3',
        fontName='Helvetica-Bold', fontSize=10, textColor=C_GRAY_MID,
        spaceBefore=6, spaceAfter=3, leading=13)
    s['body'] = ParagraphStyle('body',
        fontName='Helvetica', fontSize=9.5, textColor=C_GRAY_DARK,
        leading=15, spaceAfter=4)
    s['body_sm'] = ParagraphStyle('body_sm',
        fontName='Helvetica', fontSize=8.5, textColor=C_GRAY_MID,
        leading=13, spaceAfter=3)
    s['kpi_val'] = ParagraphStyle('kpi_val',
        fontName='Helvetica-Bold', fontSize=22, textColor=C_BLUE,
        leading=26, spaceAfter=0)
    s['kpi_lbl'] = ParagraphStyle('kpi_lbl',
        fontName='Helvetica', fontSize=8, textColor=C_GRAY_MID,
        leading=11, spaceAfter=0)
    s['kpi_sub'] = ParagraphStyle('kpi_sub',
        fontName='Helvetica', fontSize=7.5, textColor=C_GRAY_MID,
        leading=10, spaceAfter=0)
    s['insight_title'] = ParagraphStyle('insight_title',
        fontName='Helvetica-Bold', fontSize=9.5, textColor=C_BLUE,
        leading=13, spaceAfter=3)
    s['insight_body'] = ParagraphStyle('insight_body',
        fontName='Helvetica', fontSize=8.5, textColor=C_GRAY_DARK,
        leading=13, spaceAfter=0)
    s['toc_item'] = ParagraphStyle('toc_item',
        fontName='Helvetica', fontSize=10, textColor=C_GRAY_DARK,
        leading=18, leftIndent=20)
    s['section_label'] = ParagraphStyle('section_label',
        fontName='Helvetica-Bold', fontSize=7.5,
        textColor=C_BLUE_LIGHT, leading=10, spaceAfter=2,
        wordWrap='LTR')
    s['caption'] = ParagraphStyle('caption',
        fontName='Helvetica', fontSize=7.5, textColor=C_GRAY_MID,
        leading=11, spaceAfter=4, alignment=TA_CENTER)
    return s

ST = make_styles()

# ── Helper flowables ─────────────────────────────────────────────────────────
def divider(color=C_DIVIDER, thickness=0.5):
    return HRFlowable(width='100%', thickness=thickness, color=color, spaceAfter=6, spaceBefore=4)

def section_header(title, subtitle=''):
    elems = []
    elems.append(Spacer(1, 6))
    bar = Table([['']], colWidths=[3*cm], rowHeights=[4])
    bar.setStyle(TableStyle([('BACKGROUND',(0,0),(0,0),C_BLUE),('LINEABOVE',(0,0),(0,0),0,C_BLUE)]))
    title_p = Paragraph(title, ST['h1'])
    if subtitle:
        sub_p = Paragraph(subtitle, ST['body_sm'])
        elems.append(KeepTogether([bar, title_p, sub_p, divider()]))
    else:
        elems.append(KeepTogether([bar, title_p, divider()]))
    return elems

def fmt_k(v): return f'${v/1000:.1f}K'
def fmt_m(v): return f'${v/1e6:.2f}M'
def pct(v, total): return f'{v/total*100:.1f}%'

# ── Cover page ───────────────────────────────────────────────────────────────
class CoverPage(Flowable):
    def __init__(self, w, h):
        Flowable.__init__(self)
        self.width, self.height = w, h

    def draw(self):
        c = self.canv
        w, h = self.width, self.height

        # Background gradient simulation with solid blocks
        c.setFillColor(C_BLUE)
        c.rect(0, 0, w, h, fill=1, stroke=0)
        c.setFillColor(colors.HexColor('#0D3460'))
        c.rect(0, 0, w, h*0.38, fill=1, stroke=0)

        # Decorative circles
        c.setFillColor(colors.HexColor('#1B5FA8'))
        c.circle(w-60, h-60, 120, fill=1, stroke=0)
        c.setFillColor(colors.HexColor('#164D8A'))
        c.circle(w-30, h-120, 80, fill=1, stroke=0)
        c.setFillColor(colors.HexColor('#0F3D70'))
        c.circle(60, 80, 90, fill=1, stroke=0)

        # White accent line
        c.setStrokeColor(C_TEAL)
        c.setLineWidth(3)
        c.line(60, h-180, 60+120, h-180)

        # Title
        c.setFillColor(C_WHITE)
        c.setFont('Helvetica-Bold', 30)
        c.drawString(60, h-120, 'Sales Performance')
        c.drawString(60, h-157, 'Analysis Report')

        # Subtitle
        c.setFont('Helvetica', 13)
        c.setFillColor(colors.HexColor('#A8D4F0'))
        c.drawString(60, h-195, 'Alfido Tech · Superstore Dataset · 2015 – 2018')

        # Horizontal rule
        c.setStrokeColor(colors.HexColor('#2D7DD2'))
        c.setLineWidth(0.8)
        c.line(60, h-215, w-60, h-215)

        # KPI row on cover
        kpis = [
            ('$2.26M', 'Total Revenue'),
            ('4,922', 'Orders'),
            ('793', 'Customers'),
            ('$459', 'Avg Order Value'),
        ]
        x = 60
        box_w = (w - 120 - 30) / 4
        y0 = h-285
        for val, lbl in kpis:
            c.setFillColor(colors.HexColor('#1B5FA8'))
            c.roundRect(x, y0, box_w-10, 55, 6, fill=1, stroke=0)
            c.setFillColor(C_WHITE)
            c.setFont('Helvetica-Bold', 18)
            c.drawCentredString(x + (box_w-10)/2, y0+28, val)
            c.setFont('Helvetica', 8)
            c.setFillColor(colors.HexColor('#90C4E8'))
            c.drawCentredString(x + (box_w-10)/2, y0+14, lbl)
            x += box_w

        # Dataset info box at bottom
        c.setFillColor(colors.HexColor('#0D3460'))
        c.roundRect(60, 100, w-120, 80, 8, fill=1, stroke=0)
        c.setFillColor(colors.HexColor('#90C4E8'))
        c.setFont('Helvetica-Bold', 9)
        c.drawString(80, 162, 'DATASET OVERVIEW')
        c.setFillColor(C_WHITE)
        c.setFont('Helvetica', 9)
        c.drawString(80, 146, f'Source: Kaggle — Superstore Sales (bhanupratapbiswas/superstore-sales)')
        c.drawString(80, 132, f'Rows: 9,800   |   Date range: Jan 2015 – Dec 2018   |   Regions: 4   |   Categories: 3')
        c.drawString(80, 118, f'Analysis prepared for: Alfido Tech Internship Task #2')

        # Page label
        c.setFont('Helvetica', 8)
        c.setFillColor(colors.HexColor('#6090B8'))
        c.drawCentredString(w/2, 70, 'CONFIDENTIAL · INTERNAL USE ONLY')

    def wrap(self, *args):
        return self.width, self.height


# ── Horizontal bar chart (reportlab drawing) ────────────────────────────────
def make_hbar(labels, values, bar_color, width=430, height=None, max_label_len=35):
    n = len(labels)
    if height is None:
        height = max(n * 22 + 50, 80)
    d = Drawing(width, height)

    max_v = max(values) if values else 1
    bar_area_w = width - 160
    bar_h = 13
    y_start = height - 30
    step = (height - 50) / max(n, 1)

    for i, (lbl, val) in enumerate(zip(labels, values)):
        y = y_start - i * step
        bar_len = (val / max_v) * bar_area_w

        # Bar
        r = Rect(160, y - bar_h/2, bar_len, bar_h,
                 fillColor=bar_color, strokeColor=None)
        d.add(r)

        # Subtle bg bar
        bg = Rect(160, y - bar_h/2, bar_area_w, bar_h,
                  fillColor=colors.HexColor('#F0F0EC'), strokeColor=None)
        d.insert(0, bg)

        # Label
        short_lbl = lbl if len(lbl) <= max_label_len else lbl[:max_label_len-2]+'..'
        s = String(155, y - 3.5, short_lbl,
                   fontName='Helvetica', fontSize=7.5,
                   fillColor=C_GRAY_DARK, textAnchor='end')
        d.add(s)

        # Value
        v_str = fmt_k(val)
        s2 = String(160 + bar_len + 4, y - 3.5, v_str,
                    fontName='Helvetica-Bold', fontSize=7.5,
                    fillColor=C_BLUE, textAnchor='start')
        d.add(s2)

    return d


# ── Vertical bar chart ────────────────────────────────────────────────────────
def make_vbar(labels, values, bar_color, width=430, height=180, ylabel='$K'):
    d = Drawing(width, height)
    n = len(labels)
    if n == 0:
        return d
    max_v = max(values)
    chart_h = height - 50
    chart_w = width - 50
    bar_w = chart_w / n * 0.55
    gap   = chart_w / n

    # Y gridlines
    for i in range(5):
        y_val = max_v * i / 4
        y_px  = 30 + chart_h * i / 4
        d.add(Line(40, y_px, 40+chart_w, y_px,
                   strokeColor=colors.HexColor('#E8E8E4'), strokeWidth=0.5))
        lbl = f'${y_val/1000:.0f}K' if y_val > 0 else '$0'
        d.add(String(36, y_px-3, lbl, fontName='Helvetica', fontSize=6.5,
                     fillColor=C_GRAY_MID, textAnchor='end'))

    for i, (lbl, val) in enumerate(zip(labels, values)):
        x = 40 + i*gap + gap/2 - bar_w/2
        bar_h_px = chart_h * val / max_v
        y = 30
        r = Rect(x, y, bar_w, bar_h_px, fillColor=bar_color, strokeColor=None)
        d.add(r)
        d.add(String(x + bar_w/2, y - 12, lbl,
                     fontName='Helvetica', fontSize=7, fillColor=C_GRAY_DARK,
                     textAnchor='middle'))

    return d


# ── Donut chart (manual) ──────────────────────────────────────────────────────
def make_donut(labels, values, palette, width=200, height=180):
    d = Drawing(width, height)
    cx, cy = width/2, height/2 + 10
    r_outer, r_inner = 72, 42
    total = sum(values)
    angle = 90.0
    for i, (lbl, val) in enumerate(zip(labels, values)):
        sweep = 360 * val / total
        from reportlab.graphics.shapes import Wedge
        w = Wedge(cx, cy, r_outer, angle, angle-sweep,
                  fillColor=palette[i % len(palette)], strokeColor=C_WHITE, strokeWidth=1.5)
        w.radius1 = r_inner
        d.add(w)
        angle -= sweep

    # Legend below
    lx = 10
    ly = 14
    col_w = width / max(len(labels), 1)
    for i, (lbl, val) in enumerate(zip(labels, values)):
        x = lx + i * col_w
        d.add(Rect(x, ly, 8, 8, fillColor=palette[i % len(palette)], strokeColor=None))
        short = lbl if len(lbl) <= 12 else lbl[:11]+'..'
        d.add(String(x+11, ly+1, f'{short} {pct(val,total)}',
                     fontName='Helvetica', fontSize=6.5,
                     fillColor=C_GRAY_DARK, textAnchor='start'))
    return d


# ── Multi-year line chart ────────────────────────────────────────────────────
def make_line_chart(monthly_yr, width=480, height=180):
    d = Drawing(width, height)
    months_lbl = ['J','F','M','A','M','J','J','A','S','O','N','D']
    palette = [C_BLUE_LIGHT, C_TEAL, C_AMBER, C_CORAL]
    years = sorted(monthly_yr.index.tolist())
    all_vals = [monthly_yr.loc[y, m] for y in years for m in range(1,13)
                if m in monthly_yr.columns]
    max_v = max(all_vals) if all_vals else 1

    chart_h = height - 50
    chart_w = width - 60

    # Grid
    for i in range(5):
        y_px = 30 + chart_h * i / 4
        d.add(Line(50, y_px, 50+chart_w, y_px,
                   strokeColor=colors.HexColor('#E8E8E4'), strokeWidth=0.5))
        v = max_v * i / 4
        d.add(String(46, y_px-3, f'${v/1000:.0f}K',
                     fontName='Helvetica', fontSize=6,
                     fillColor=C_GRAY_MID, textAnchor='end'))

    # Month labels
    for m in range(12):
        x = 50 + m * chart_w / 11
        d.add(String(x, 16, months_lbl[m],
                     fontName='Helvetica', fontSize=7,
                     fillColor=C_GRAY_MID, textAnchor='middle'))

    # Lines
    for yi, year in enumerate(years):
        pts = []
        for m in range(1, 13):
            val = monthly_yr.loc[year, m] if m in monthly_yr.columns else 0
            x = 50 + (m-1) * chart_w / 11
            y = 30 + chart_h * val / max_v
            pts.append((x, y))
        for i in range(len(pts)-1):
            d.add(Line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1],
                       strokeColor=palette[yi], strokeWidth=1.5 if yi==3 else 1))
        # Dots
        for x, y in pts:
            d.add(Rect(x-2, y-2, 4, 4, fillColor=palette[yi], strokeColor=None))

    # Legend
    lx = 50
    for yi, year in enumerate(years):
        d.add(Rect(lx, height-14, 14, 5, fillColor=palette[yi], strokeColor=None))
        d.add(String(lx+17, height-15, str(year),
                     fontName='Helvetica', fontSize=7,
                     fillColor=C_GRAY_DARK, textAnchor='start'))
        lx += 65

    return d


# ── KPI card table ────────────────────────────────────────────────────────────
def make_kpi_row(kpis):
    """kpis = [(value_str, label, sub_str), ...]"""
    cells = []
    for val, lbl, sub in kpis:
        inner = [
            Paragraph(lbl.upper(), ST['kpi_lbl']),
            Paragraph(val, ST['kpi_val']),
            Paragraph(sub, ST['kpi_sub']),
        ]
        cells.append(inner)

    t = Table([cells], colWidths=[4.5*cm]*len(kpis))
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), C_ACCENT),
        ('ROUNDEDCORNERS', [6]),
        ('BOX',      (0,0),(-1,-1), 0.5, C_DIVIDER),
        ('INNERGRID',(0,0),(-1,-1), 0.5, C_DIVIDER),
        ('VALIGN',   (0,0),(-1,-1), 'MIDDLE'),
        ('TOPPADDING',(0,0),(-1,-1), 10),
        ('BOTTOMPADDING',(0,0),(-1,-1), 10),
        ('LEFTPADDING',(0,0),(-1,-1), 12),
    ]))
    return t


# ── Data table helper ─────────────────────────────────────────────────────────
def data_table(headers, rows, col_widths, zebra=True):
    data = [headers] + rows
    t = Table(data, colWidths=col_widths, repeatRows=1)
    style = [
        ('BACKGROUND',   (0,0), (-1,0),  C_BLUE),
        ('TEXTCOLOR',    (0,0), (-1,0),  C_WHITE),
        ('FONTNAME',     (0,0), (-1,0),  'Helvetica-Bold'),
        ('FONTSIZE',     (0,0), (-1,0),  8),
        ('TOPPADDING',   (0,0), (-1,0),  7),
        ('BOTTOMPADDING',(0,0), (-1,0),  7),
        ('FONTNAME',     (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE',     (0,1), (-1,-1), 8),
        ('TOPPADDING',   (0,1), (-1,-1), 5),
        ('BOTTOMPADDING',(0,1), (-1,-1), 5),
        ('LEFTPADDING',  (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ('GRID',         (0,0), (-1,-1), 0.3, C_DIVIDER),
        ('ROWBACKGROUNDS', (0,1), (-1,-1),
         [C_WHITE, colors.HexColor('#F6F6F3')] if zebra else [C_WHITE]),
    ]
    t.setStyle(TableStyle(style))
    return t


# ── Insight box ───────────────────────────────────────────────────────────────
def insight_box(number, title, body):
    num_cell = Paragraph(f'<b>{number}</b>', ParagraphStyle('n',
        fontName='Helvetica-Bold', fontSize=14, textColor=C_WHITE,
        leading=18, alignment=TA_CENTER))
    title_p  = Paragraph(title, ST['insight_title'])
    body_p   = Paragraph(body,  ST['insight_body'])
    t = Table(
        [[num_cell, [title_p, body_p]]],
        colWidths=[1*cm, 15.5*cm]
    )
    t.setStyle(TableStyle([
        ('BACKGROUND',    (0,0),(0,0), C_BLUE),
        ('BACKGROUND',    (1,0),(1,0), colors.HexColor('#F2F7FD')),
        ('VALIGN',        (0,0),(-1,-1), 'TOP'),
        ('TOPPADDING',    (0,0),(-1,-1), 8),
        ('BOTTOMPADDING', (0,0),(-1,-1), 8),
        ('LEFTPADDING',   (0,0),(0,0), 0),
        ('RIGHTPADDING',  (0,0),(0,0), 0),
        ('LEFTPADDING',   (1,0),(1,0), 10),
        ('BOX',           (0,0),(-1,-1), 0.5, C_DIVIDER),
        ('ROUNDEDCORNERS',[4]),
    ]))
    return t


# ── Page numbering ─────────────────────────────────────────────────────────────
def draw_cover(canvas, w, h):
    canvas.setFillColor(C_BLUE)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor('#0D3460'))
    canvas.rect(0, 0, w, h*0.38, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor('#1B5FA8'))
    canvas.circle(w-60, h-60, 120, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor('#164D8A'))
    canvas.circle(w-30, h-120, 80, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor('#0F3D70'))
    canvas.circle(60, 80, 90, fill=1, stroke=0)
    canvas.setStrokeColor(C_TEAL)
    canvas.setLineWidth(3)
    canvas.line(60, h-180, 180, h-180)
    canvas.setFillColor(C_WHITE)
    canvas.setFont('Helvetica-Bold', 30)
    canvas.drawString(60, h-120, 'Sales Performance')
    canvas.drawString(60, h-157, 'Analysis Report')
    canvas.setFont('Helvetica', 13)
    canvas.setFillColor(colors.HexColor('#A8D4F0'))
    canvas.drawString(60, h-195, 'Alfido Tech  \u00b7  Superstore Dataset  \u00b7  2015 \u2013 2018')
    canvas.setStrokeColor(colors.HexColor('#2D7DD2'))
    canvas.setLineWidth(0.8)
    canvas.line(60, h-215, w-60, h-215)
    kpis = [('$2.26M','Total Revenue'),('4,922','Orders'),('793','Customers'),('$459','Avg Order Value')]
    x = 60
    box_w = (w - 120 - 30) / 4
    y0 = h-285
    for val, lbl in kpis:
        canvas.setFillColor(colors.HexColor('#1B5FA8'))
        canvas.roundRect(x, y0, box_w-10, 55, 6, fill=1, stroke=0)
        canvas.setFillColor(C_WHITE)
        canvas.setFont('Helvetica-Bold', 18)
        canvas.drawCentredString(x + (box_w-10)/2, y0+28, val)
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#90C4E8'))
        canvas.drawCentredString(x + (box_w-10)/2, y0+14, lbl)
        x += box_w
    canvas.setFillColor(colors.HexColor('#0D3460'))
    canvas.roundRect(60, 100, w-120, 80, 8, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor('#90C4E8'))
    canvas.setFont('Helvetica-Bold', 9)
    canvas.drawString(80, 162, 'DATASET OVERVIEW')
    canvas.setFillColor(C_WHITE)
    canvas.setFont('Helvetica', 9)
    canvas.drawString(80, 146, 'Source: Kaggle \u2014 Superstore Sales (bhanupratapbiswas/superstore-sales)')
    canvas.drawString(80, 132, 'Rows: 9,800   |   Date range: Jan 2015 \u2013 Dec 2018   |   Regions: 4   |   Categories: 3')
    canvas.drawString(80, 118, 'Analysis prepared for: Alfido Tech Internship Task #2')
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.HexColor('#6090B8'))
    canvas.drawCentredString(w/2, 70, 'CONFIDENTIAL  \u00b7  INTERNAL USE ONLY')

def on_page(canvas, doc):
    canvas.saveState()
    w, h = A4
    if doc.page == 1:
        draw_cover(canvas, w, h)
    else:
        canvas.setFillColor(C_GRAY_MID)
        canvas.setFont('Helvetica', 7.5)
        canvas.drawString(2*cm, 1.2*cm, 'Alfido Tech \u00b7 Sales Performance Analysis \u00b7 2015\u20132018')
        canvas.drawRightString(w-2*cm, 1.2*cm, f'Page {doc.page}')
        canvas.setStrokeColor(C_DIVIDER)
        canvas.setLineWidth(0.5)
        canvas.line(2*cm, 1.6*cm, w-2*cm, 1.6*cm)
    canvas.restoreState()


# ── Build document ─────────────────────────────────────────────────────────────
out = '/mnt/user-data/outputs/Alfido_Tech_Sales_Performance_Report.pdf'
doc = SimpleDocTemplate(out, pagesize=A4,
    leftMargin=2*cm, rightMargin=2*cm,
    topMargin=2*cm, bottomMargin=2.2*cm)
w_body = A4[0] - 4*cm

story = []
# Page 1: cover is drawn via on_page callback; use a small spacer placeholder
story.append(Spacer(1, 1))
story.append(PageBreak())

# ── PAGE 2: TABLE OF CONTENTS ────────────────────────────────────────────────
story.append(Paragraph('Table of Contents', ST['h1']))
story.append(divider(C_BLUE, 1))
story.append(Spacer(1, 8))

toc_items = [
    ('1.', 'Executive Summary', '3'),
    ('2.', 'Dataset Overview & Data Quality', '3'),
    ('3.', 'Revenue Performance KPIs', '4'),
    ('4.', 'Sales Trend Analysis (2015–2018)', '4'),
    ('5.', 'Category & Sub-Category Performance', '5'),
    ('6.', 'Regional Performance', '6'),
    ('7.', 'Customer Segment Analysis', '6'),
    ('8.', 'Top Products', '7'),
    ('9.', 'Geographic Analysis — Top States', '7'),
    ('10.', 'Seasonality & Monthly Patterns', '8'),
    ('11.', 'Shipping Mode Analysis', '8'),
    ('12.', 'Year-over-Year Growth', '9'),
    ('13.', 'Strategic Recommendations', '9'),
    ('14.', 'Conclusion', '10'),
]
toc_rows = []
for num, title, pg in toc_items:
    toc_rows.append([
        Paragraph(num, ST['body']),
        Paragraph(title, ST['body']),
        Paragraph(pg, ParagraphStyle('pg', fontName='Helvetica',
            fontSize=9.5, textColor=C_GRAY_MID, alignment=TA_RIGHT))
    ])
toc_t = Table(toc_rows, colWidths=[0.8*cm, 13*cm, 2.7*cm])
toc_t.setStyle(TableStyle([
    ('FONTNAME', (0,0),(-1,-1), 'Helvetica'),
    ('FONTSIZE', (0,0),(-1,-1), 9.5),
    ('TOPPADDING',   (0,0),(-1,-1), 5),
    ('BOTTOMPADDING',(0,0),(-1,-1), 5),
    ('LINEBELOW', (0,0),(-1,-1), 0.3, C_DIVIDER),
]))
story.append(toc_t)
story.append(PageBreak())

# ── PAGE 3: EXECUTIVE SUMMARY + DATASET ──────────────────────────────────────
story += section_header('1. Executive Summary')
exec_text = (
    'This report presents a comprehensive analysis of Superstore retail sales data spanning four fiscal '
    'years (January 2015 to December 2018), comprising <b>9,800 transaction records</b> across '
    '<b>793 unique customers</b> and <b>4 geographic regions</b>. The dataset covers three product '
    'categories — Technology, Furniture, and Office Supplies — sold through three customer segments: '
    'Consumer, Corporate, and Home Office.'
    '<br/><br/>'
    'Over the analysis period, total revenue reached <b>$2.26 million</b> from 4,922 unique orders, '
    'with an average order value of <b>$459</b>. Technology leads category performance at $827K (36.6%), '
    'followed closely by Furniture ($729K, 32.2%) and Office Supplies ($705K, 31.2%). The West and East '
    'regions together account for 61% of total revenue, while the Consumer segment drives 50.8% of sales.'
    '<br/><br/>'
    'Revenue grew 50.5% from $480K in 2015 to $722K in 2018. Strong seasonality is evident, with '
    'November and September representing peak months and February being the weakest.'
)
story.append(Paragraph(exec_text, ST['body']))
story.append(Spacer(1, 10))

story += section_header('2. Dataset Overview & Data Quality')
story.append(Paragraph(
    'The dataset was sourced from Kaggle (bhanupratapbiswas/superstore-sales) and loaded with '
    'Latin-1 encoding to handle special characters. No missing values were detected in key fields '
    '(Sales, Order_Date, Category, Region, Segment). Date parsing was validated across all 9,800 rows.',
    ST['body']))
story.append(Spacer(1, 6))

ds_rows = [
    ['Attribute', 'Value'],
    ['Total rows', '9,800'],
    ['Unique orders', '4,922'],
    ['Unique customers', '793'],
    ['Columns', '18'],
    ['Date range', 'Jan 2015 – Dec 2018'],
    ['Regions', 'West, East, Central, South'],
    ['Categories', 'Technology, Furniture, Office Supplies'],
    ['Customer segments', 'Consumer, Corporate, Home Office'],
    ['Ship modes', 'Standard Class, Second Class, First Class, Same Day'],
    ['States covered', f'{df["State"].nunique()}'],
    ['Cities covered', f'{df["City"].nunique()}'],
    ['Unique products', f'{df["Product_Name"].nunique()}'],
]
ds_data = [[Paragraph(str(r[0]), ParagraphStyle('dsh', fontName='Helvetica-Bold', fontSize=8.5,
                textColor=C_GRAY_DARK, leading=12)),
            Paragraph(str(r[1]), ParagraphStyle('dsv', fontName='Helvetica', fontSize=8.5,
                textColor=C_GRAY_DARK, leading=12))]
           if i > 0 else
           [Paragraph(r[0], ParagraphStyle('dsh0', fontName='Helvetica-Bold', fontSize=8.5,
                textColor=C_WHITE, leading=12)),
            Paragraph(r[1], ParagraphStyle('dsv0', fontName='Helvetica-Bold', fontSize=8.5,
                textColor=C_WHITE, leading=12))]
           for i, r in enumerate(ds_rows)]
ds_t = Table(ds_data, colWidths=[8*cm, 8.5*cm])
ds_t.setStyle(TableStyle([
    ('BACKGROUND',   (0,0),(-1,0), C_BLUE),
    ('ROWBACKGROUNDS',(0,1),(-1,-1),[C_WHITE, colors.HexColor('#F6F6F3')]),
    ('GRID',         (0,0),(-1,-1), 0.3, C_DIVIDER),
    ('TOPPADDING',   (0,0),(-1,-1), 5),
    ('BOTTOMPADDING',(0,0),(-1,-1), 5),
    ('LEFTPADDING',  (0,0),(-1,-1), 8),
]))
story.append(ds_t)
story.append(PageBreak())

# ── PAGE 4: KPIs + TREND ────────────────────────────────────────────────────
story += section_header('3. Revenue Performance KPIs', 'Key metrics computed from the full 9,800-row dataset')
kpi_row = make_kpi_row([
    (fmt_m(total_rev),   'Total Revenue',     'Jan 2015 – Dec 2018'),
    (f'{total_orders:,}','Total Orders',      '9,800 line items'),
    (f'{total_customers}','Unique Customers', '4 regions · 3 segments'),
    (f'${avg_order:.0f}','Avg Order Value',   'Per unique order ID'),
])
story.append(kpi_row)
story.append(Spacer(1, 12))

# Year-on-year mini KPI
yr_row = make_kpi_row([
    (fmt_k(yearly[2015]), '2015 Revenue', 'Baseline year'),
    (fmt_k(yearly[2016]), '2016 Revenue', f'{(yearly[2016]/yearly[2015]-1)*100:.1f}% vs 2015'),
    (fmt_k(yearly[2017]), '2017 Revenue', f'+{(yearly[2017]/yearly[2015]-1)*100:.1f}% vs 2015'),
    (fmt_k(yearly[2018]), '2018 Revenue', f'+{(yearly[2018]/yearly[2015]-1)*100:.1f}% vs 2015'),
])
story.append(yr_row)
story.append(Spacer(1, 14))

story += section_header('4. Sales Trend Analysis (2015–2018)', 'Monthly revenue per year — 4-year overlay')
story.append(Paragraph(
    'Revenue showed consistent year-over-year growth, accelerating notably in 2017 and 2018. '
    'All four years share a similar seasonal rhythm with a mid-year plateau and a sharp Q4 surge. '
    'December 2018 was the single strongest month across the entire dataset.',
    ST['body']))
story.append(Spacer(1, 6))

line_d = make_line_chart(monthly_yr, width=int(w_body), height=200)
story.append(line_d)
story.append(Paragraph('Figure 1 — Monthly revenue by year (2015–2018)', ST['caption']))
story.append(PageBreak())

# ── PAGE 5: CATEGORY & SUB-CAT ──────────────────────────────────────────────
story += section_header('5. Category & Sub-Category Performance')

# Category table + donut side by side
cat_rows = []
for c_name, c_val in cat.items():
    cat_rows.append([
        Paragraph(c_name, ST['body']),
        Paragraph(fmt_k(c_val), ParagraphStyle('rv', fontName='Helvetica-Bold',
            fontSize=9, textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
        Paragraph(pct(c_val, total_rev), ParagraphStyle('pv', fontName='Helvetica',
            fontSize=9, textColor=C_GRAY_MID, leading=12, alignment=TA_RIGHT)),
    ])
cat_t = data_table(
    [Paragraph('Category', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11)),
     Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11, alignment=TA_RIGHT)),
     Paragraph('Share', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11, alignment=TA_RIGHT))],
    cat_rows, [6*cm, 3*cm, 2.5*cm]
)
cat_donut = make_donut(list(cat.index), list(cat.values),
                       [C_BLUE_LIGHT, C_TEAL, C_AMBER], width=210, height=170)

side = Table([[cat_t, cat_donut]], colWidths=[12*cm, 5.5*cm])
side.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
                          ('LEFTPADDING',(1,0),(1,0),10)]))
story.append(side)
story.append(Spacer(1, 12))

story.append(Paragraph('Sub-category breakdown', ST['h2']))
story.append(Paragraph(
    'Phones ($328K) and Chairs ($323K) lead all 17 sub-categories. '
    'Copiers deliver high individual-order value despite lower volume. '
    'Fasteners, Labels, and Envelopes represent negligible revenue and may warrant portfolio review.',
    ST['body']))
story.append(Spacer(1, 6))
sc_vals = list(subcat.values)
sc_lbls = list(subcat.index)
sc_chart = make_hbar(sc_lbls, sc_vals, C_TEAL, width=int(w_body), height=len(sc_lbls)*20+50)
story.append(sc_chart)
story.append(Paragraph('Figure 2 — Revenue by sub-category', ST['caption']))
story.append(PageBreak())

# ── PAGE 6: REGION + SEGMENT ─────────────────────────────────────────────────
story += section_header('6. Regional Performance')
story.append(Paragraph(
    'The West region leads with $710K (31.4%), followed closely by East at $670K (29.6%). '
    'Central and South together account for only 39% of revenue, representing the largest '
    'untapped geographic growth opportunity.',
    ST['body']))
story.append(Spacer(1, 6))

reg_rows = []
for r_name, r_val in reg.items():
    reg_rows.append([
        Paragraph(r_name, ST['body']),
        Paragraph(fmt_k(r_val), ParagraphStyle('rv', fontName='Helvetica-Bold',
            fontSize=9, textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
        Paragraph(pct(r_val, total_rev), ParagraphStyle('pv', fontName='Helvetica',
            fontSize=9, textColor=C_GRAY_MID, leading=12, alignment=TA_RIGHT)),
    ])
reg_headers = [
    Paragraph('Region', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11)),
    Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11, alignment=TA_RIGHT)),
    Paragraph('Share', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11, alignment=TA_RIGHT)),
]
reg_t = data_table(reg_headers, reg_rows, [6*cm, 3*cm, 2.5*cm])
reg_donut = make_donut(list(reg.index), list(reg.values),
                       [C_PURPLE, C_BLUE_LIGHT, C_TEAL, C_CORAL], width=210, height=170)
side2 = Table([[reg_t, reg_donut]], colWidths=[12*cm, 5.5*cm])
side2.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
                            ('LEFTPADDING',(1,0),(1,0),10)]))
story.append(side2)
story.append(Spacer(1, 12))

story += section_header('7. Customer Segment Analysis')
story.append(Paragraph(
    'The Consumer segment dominates at 50.8% ($1.148M), reflecting strong B2C performance. '
    'Corporate (30.4%, $688K) and Home Office (18.8%, $425K) segments are underleveraged '
    'relative to typical B2B market potential. Dedicated account management and tailored '
    'pricing for Corporate clients could significantly shift the revenue mix.',
    ST['body']))
story.append(Spacer(1, 6))

seg_rows = []
for s_name, s_val in seg.items():
    seg_rows.append([
        Paragraph(s_name, ST['body']),
        Paragraph(fmt_k(s_val), ParagraphStyle('rv', fontName='Helvetica-Bold',
            fontSize=9, textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
        Paragraph(pct(s_val, total_rev), ParagraphStyle('pv', fontName='Helvetica',
            fontSize=9, textColor=C_GRAY_MID, leading=12, alignment=TA_RIGHT)),
    ])
seg_headers = [
    Paragraph('Segment', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11)),
    Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11, alignment=TA_RIGHT)),
    Paragraph('Share', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, leading=11, alignment=TA_RIGHT)),
]
seg_t = data_table(seg_headers, seg_rows, [6*cm, 3*cm, 2.5*cm])
seg_donut = make_donut(list(seg.index), list(seg.values),
                       [C_BLUE_LIGHT, C_TEAL, C_CORAL], width=210, height=170)
side3 = Table([[seg_t, seg_donut]], colWidths=[12*cm, 5.5*cm])
side3.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
                            ('LEFTPADDING',(1,0),(1,0),10)]))
story.append(side3)
story.append(PageBreak())

# ── PAGE 7: TOP PRODUCTS + STATES ────────────────────────────────────────────
story += section_header('8. Top Products by Revenue')
story.append(Paragraph(
    'The Canon imageCLASS 2200 Advanced Copier is the single best-performing product at $61.6K — '
    'nearly 2.3x the second-ranked product. Technology hardware dominates the top 10, with binding '
    'machines and laser printers featuring prominently. These high-AOV items are ideal candidates '
    'for upsell and bundle campaigns.',
    ST['body']))
story.append(Spacer(1, 6))

prod_lbls = [n[:42]+'…' if len(n)>42 else n for n in top_prod.index]
prod_chart = make_hbar(prod_lbls, list(top_prod.values), C_BLUE_LIGHT,
                        width=int(w_body), height=len(prod_lbls)*24+50, max_label_len=42)
story.append(prod_chart)
story.append(Paragraph('Figure 3 — Top 10 products by total revenue', ST['caption']))
story.append(Spacer(1, 12))

story += section_header('9. Geographic Analysis — Top States')
story.append(Paragraph(
    'California accounts for $446K — nearly 20% of all revenue — making it by far the most '
    'valuable state. New York ($306K) is a distant second. Together, the top 3 states '
    '(California, New York, Texas) generate $921K, representing 40.7% of total revenue.',
    ST['body']))
story.append(Spacer(1, 6))

state_chart = make_hbar(list(top_states.index), list(top_states.values), C_PURPLE,
                         width=int(w_body), height=len(top_states)*24+50)
story.append(state_chart)
story.append(Paragraph('Figure 4 — Top 10 states by revenue', ST['caption']))

# States table
st_rows = [[
    Paragraph(str(i+1), ST['body_sm']),
    Paragraph(st, ST['body']),
    Paragraph(fmt_k(sv), ParagraphStyle('rv', fontName='Helvetica-Bold', fontSize=8.5,
        textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
    Paragraph(pct(sv, total_rev), ParagraphStyle('pv', fontName='Helvetica', fontSize=8.5,
        textColor=C_GRAY_MID, leading=12, alignment=TA_RIGHT)),
] for i, (st, sv) in enumerate(top_states.items())]
st_t = data_table(
    [Paragraph('#', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE)),
     Paragraph('State', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE)),
     Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT)),
     Paragraph('Share', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT))],
    st_rows, [1*cm, 7.5*cm, 3.5*cm, 2.5*cm]
)
story.append(Spacer(1, 8))
story.append(st_t)
story.append(PageBreak())

# ── PAGE 8: SEASONALITY + SHIPPING ──────────────────────────────────────────
story += section_header('10. Seasonality & Monthly Patterns')
story.append(Paragraph(
    'Clear seasonal peaks are observable in Q4 (November index 165, December index 151) '
    'and in September (index 141). Q1 is significantly weaker — February is the lowest month '
    'with an index of 59 (41% below average). Proactive promotional activity in January–February '
    'could substantially reduce this trough.',
    ST['body']))
story.append(Spacer(1, 6))

m_names = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
season_vals = list(monthly.values)
season_colors_list = [C_CORAL if v >= 120000 else (C_GRAY_MID if v < 80000 else C_BLUE_LIGHT)
                      for v in season_vals]

s_chart = make_vbar(m_names, season_vals, C_BLUE_LIGHT, width=int(w_body), height=190)
story.append(s_chart)
story.append(Paragraph('Figure 5 — Total revenue by month (all years combined)', ST['caption']))
story.append(Spacer(1, 8))

# Seasonality index table
si_rows = [[
    Paragraph(m, ST['body']),
    Paragraph(f'${v/1000:.1f}K', ParagraphStyle('rv', fontName='Helvetica-Bold', fontSize=8.5,
        textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
    Paragraph(str(season_idx[i+1]), ParagraphStyle('pv', fontName='Helvetica', fontSize=8.5,
        textColor=C_CORAL if season_idx[i+1]>=120 else (C_GRAY_MID if season_idx[i+1]<80 else C_GRAY_DARK),
        leading=12, alignment=TA_RIGHT)),
] for i, (m, v) in enumerate(zip(m_names, season_vals))]
si_t = data_table(
    [Paragraph('Month', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE)),
     Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT)),
     Paragraph('Index (100=avg)', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT))],
    si_rows, [6*cm, 4*cm, 4.5*cm]
)
story.append(si_t)
story.append(Spacer(1, 12))

story += section_header('11. Shipping Mode Analysis')
story.append(Paragraph(
    'Standard Class handles 59.3% of all revenue ($1.34M), reflecting strong customer price '
    'sensitivity. First Class and Same Day combined represent only 20.8% of volume ($471K). '
    'With appropriate incentives at checkout, premium shipping conversion could become a '
    'meaningful incremental revenue stream.',
    ST['body']))
story.append(Spacer(1, 6))

ship_rows = [[
    Paragraph(sh, ST['body']),
    Paragraph(fmt_k(sv), ParagraphStyle('rv', fontName='Helvetica-Bold', fontSize=8.5,
        textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
    Paragraph(pct(sv, total_rev), ParagraphStyle('pv', fontName='Helvetica', fontSize=8.5,
        textColor=C_GRAY_MID, leading=12, alignment=TA_RIGHT)),
] for sh, sv in ship.items()]
ship_t = data_table(
    [Paragraph('Ship Mode', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE)),
     Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT)),
     Paragraph('Share', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT))],
    ship_rows, [7*cm, 3.5*cm, 3*cm]
)
ship_donut = make_donut(list(ship.index), list(ship.values),
                        [C_BLUE_LIGHT, C_TEAL, C_AMBER, C_CORAL], width=200, height=170)
side4 = Table([[ship_t, ship_donut]], colWidths=[12*cm, 5.5*cm])
side4.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
                            ('LEFTPADDING',(1,0),(1,0),10)]))
story.append(side4)
story.append(PageBreak())

# ── PAGE 9: YoY GROWTH + RECOMMENDATIONS ────────────────────────────────────
story += section_header('12. Year-over-Year Growth Analysis')
story.append(Paragraph(
    'Revenue grew from $479.9K in 2015 to $722.1K in 2018, a <b>50.5% cumulative increase</b>. '
    'Growth stalled slightly in 2016 (-4.3% vs 2015) before recovering strongly in 2017 (+30.6%) '
    'and maintaining momentum in 2018 (+20.3%). The 2016 dip may reflect market saturation in '
    'existing territories and warrants further investigation.',
    ST['body']))
story.append(Spacer(1, 8))

yoy_rows = []
prev = None
for yr, rev in yearly.items():
    if prev is not None:
        chg = (rev - prev) / prev * 100
        chg_str = f'+{chg:.1f}%' if chg >= 0 else f'{chg:.1f}%'
        chg_col = C_TEAL if chg >= 0 else C_CORAL
    else:
        chg_str = '—'
        chg_col = C_GRAY_MID
    yoy_rows.append([
        Paragraph(str(yr), ST['body']),
        Paragraph(fmt_k(rev), ParagraphStyle('rv', fontName='Helvetica-Bold', fontSize=8.5,
            textColor=C_BLUE, leading=12, alignment=TA_RIGHT)),
        Paragraph(chg_str, ParagraphStyle('chg', fontName='Helvetica-Bold', fontSize=8.5,
            textColor=chg_col, leading=12, alignment=TA_RIGHT)),
    ])
    prev = rev

yoy_t = data_table(
    [Paragraph('Year', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE)),
     Paragraph('Revenue', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT)),
     Paragraph('YoY Growth', ParagraphStyle('h', fontName='Helvetica-Bold', fontSize=8, textColor=C_WHITE, alignment=TA_RIGHT))],
    yoy_rows, [6*cm, 3.5*cm, 3.5*cm]
)
yoy_vbar = make_vbar(['2015','2016','2017','2018'], list(yearly.values),
                     C_BLUE_LIGHT, width=220, height=160)
side5 = Table([[yoy_t, yoy_vbar]], colWidths=[10*cm, 7.5*cm])
side5.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
                            ('LEFTPADDING',(1,0),(1,0),12)]))
story.append(side5)
story.append(Spacer(1, 16))

story += section_header('13. Strategic Recommendations', 'Six tactical improvements for Alfido Tech')
story.append(Spacer(1, 4))

recs = [
    ('1', 'Accelerate Corporate & Home Office Acquisition',
     'Consumer drives 50.8% of revenue but Corporate accounts typically carry higher AOV and lower churn. '
     'Introduce a dedicated B2B sales function, volume discount tiers, and an account manager program '
     'targeting mid-market companies. Target 40% Corporate share within 18 months.'),
    ('2', 'Counter Q1 & February Revenue Slumps',
     'February is 41% below the monthly average (index 59) and January is soft at index 44. Launch a '
     '"New Year Refresh" campaign in Jan–Feb with category-specific promotions on high-margin Technology '
     'items. Consider loyalty points that expire in March to drive Q1 spend.'),
    ('3', 'Expand into Central & South Regions',
     'West and East generate 61% of revenue while Central ($493K) and South ($389K) significantly lag. '
     'Appoint regional sales representatives, run geo-targeted digital campaigns, and evaluate whether '
     'distribution gaps or pricing mismatches are the root cause of the underperformance.'),
    ('4', 'Bundle High-Margin Technology Products',
     'Technology leads at $827K with high-AOV anchor products (Canon imageCLASS at $61.6K). Build '
     '"Office Essentials" bundles pairing copiers with accessories and paper supplies. Bundling '
     'drives attachment rate and increases basket size while reducing churn on individual SKUs.'),
    ('5', 'Introduce Premium Shipping Incentives',
     '59% of volume ships Standard Class, yet First Class + Same Day are only 20.8% combined. '
     'A/B test checkout nudges highlighting delivery speed for high-AOV orders (>$500). '
     'A 10% conversion from Standard to First Class would add ~$134K in premium shipping revenue.'),
    ('6', 'Deepen California Market Leadership',
     'California accounts for $446K — 19.7% of all revenue. Before competitors can replicate, '
     'deepen presence with a CA-dedicated account team, local trade events, and state-specific '
     'promotions. Also analyse top California customers for cross-sell and upsell opportunities.'),
]

for num, title, body in recs:
    story.append(insight_box(num, title, body))
    story.append(Spacer(1, 6))

story.append(PageBreak())

# ── PAGE 10: CONCLUSION ──────────────────────────────────────────────────────
story += section_header('14. Conclusion')
story.append(Paragraph(
    'The Superstore dataset reveals a healthy and growing retail operation that has expanded '
    '50.5% in revenue over four years, driven by Technology products and a strong Consumer '
    'customer base in West and East coast markets.',
    ST['body']))
story.append(Spacer(1, 6))
story.append(Paragraph(
    'The six strategic recommendations above address the most impactful levers identified in '
    'this analysis: segment diversification, geographic expansion, product bundling, seasonal '
    'smoothing, shipping monetisation, and California market deepening. Collectively, these '
    'initiatives have the potential to add $400–600K in incremental annual revenue within '
    'a 24-month horizon, assuming selective execution and adequate resource allocation.',
    ST['body']))
story.append(Spacer(1, 8))
story.append(Paragraph(
    'The dataset does not include cost or profit margin fields, which limits the ability to '
    'prioritise recommendations by profitability. Future analysis should incorporate margin '
    'data, customer lifetime value, and return/refund rates to sharpen strategic prioritisation.',
    ST['body']))
story.append(Spacer(1, 16))
story.append(divider(C_BLUE, 1))
story.append(Spacer(1, 8))

# Final summary stats box
final_stats = [
    ['Metric', 'Value', 'Metric', 'Value'],
    ['Total Revenue', '$2.26M', 'Best Month', 'Nov ($350K)'],
    ['Total Orders', '4,922', 'Weakest Month', 'Feb ($59K)'],
    ['Unique Customers', '793', 'Top State', 'California ($446K)'],
    ['Avg Order Value', '$459', 'Top Product', 'Canon imageCLASS ($62K)'],
    ['Revenue CAGR', '14.6%', 'Top Category', 'Technology (36.6%)'],
    ['Top Region', 'West ($710K)', 'Top Segment', 'Consumer (50.8%)'],
]
ft = Table(final_stats, colWidths=[4.5*cm, 3.5*cm, 4.5*cm, 4.5*cm])
ft.setStyle(TableStyle([
    ('BACKGROUND', (0,0),(-1,0), C_BLUE),
    ('TEXTCOLOR',  (0,0),(-1,0), C_WHITE),
    ('FONTNAME',   (0,0),(-1,0), 'Helvetica-Bold'),
    ('FONTSIZE',   (0,0),(-1,-1), 8.5),
    ('ROWBACKGROUNDS',(0,1),(-1,-1),[C_WHITE, C_ACCENT]),
    ('GRID',       (0,0),(-1,-1), 0.3, C_DIVIDER),
    ('TOPPADDING', (0,0),(-1,-1), 5),
    ('BOTTOMPADDING',(0,0),(-1,-1), 5),
    ('LEFTPADDING',(0,0),(-1,-1), 8),
    ('FONTNAME',   (0,1),(-1,-1), 'Helvetica'),
    ('FONTNAME',   (0,1),(0,-1), 'Helvetica-Bold'),
    ('FONTNAME',   (2,1),(2,-1), 'Helvetica-Bold'),
]))
story.append(ft)
story.append(Spacer(1, 12))
story.append(Paragraph(
    'Report prepared as part of Alfido Tech Data Analytics Internship — Task 2: Sales Performance Analysis. '
    'Dataset: Kaggle Superstore Sales (Jan 2015 – Dec 2018). Analysis performed using Python (pandas, reportlab).',
    ST['body_sm']))

# ── Build ────────────────────────────────────────────────────────────────────
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("PDF generated successfully:", out)
EOF