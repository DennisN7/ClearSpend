"""Build the PDF report."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

STYLES = getSampleStyleSheet()
NAVY = colors.HexColor("#0B1F3A")


def p(text, style="BodyText"):
    return Paragraph(escape(str(text)), STYLES[style])


def table(header, rows, widths):
    data = [header] + [[p(cell) for cell in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return t


def build_pdf(name, df, flags, s):
    out = BytesIO()
    story = [
        p(f"{name}: procurement review", "Title"),
        p(f"Period: {df.date.min():%d %b %Y} to {df.date.max():%d %b %Y}"),
        p("Summary", "Heading2"),
        p(f"KES {s['total']:,.0f} was spent across {s['count']:,} transactions. The five largest suppliers "
          f"received {s['top5_share']:.0f}% of it. {s['flagged_count']} transactions, worth "
          f"KES {s['flagged_value']:,.0f}, need a closer look. A flag is a reason to check, not proof of wrongdoing."),
    ]
    for title, key, frame in [("Top 10 suppliers", "supplier", s["suppliers"].head(10)),
                              ("Spending by department", "department", s["departments"])]:
        story += [p(title, "Heading2"), table([key.title(), "KES", "Share"],
                  [[r[key], f"{r.amount_kes:,.0f}", f"{r['share_%']}%"] for _, r in frame.iterrows()],
                  [270, 130, 60])]
    story += [p("Monthly spending", "Heading2"), table(["Month", "KES"],
              [[r.month, f"{r.amount_kes:,.0f}"] for r in s["monthly"].itertuples()], [150, 150])]
    story.append(p("Findings and recommendations", "Heading2"))
    if not s["checks"]:
        story.append(p("None of the checks flagged a transaction."))
    for check, count, value, meaning, action in s["checks"]:
        story += [p(f"{check}: {count} transactions, KES {value:,.0f}", "Heading3"),
                  p(f"{meaning} Recommended action: {action}")]
    if len(flags):
        story += [p("Transactions to investigate", "Heading2"),
                  table(["Date", "Supplier", "Invoice", "KES", "Why"],
                        [[f"{r.date:%d %b %y}", r.supplier, r.invoice_number, f"{r.amount_kes:,.0f}", r.reasons]
                         for r in flags.itertuples()], [58, 125, 72, 65, 140])]
    story += [Spacer(1, 12), p("Categories can overlap, so the finding totals should not be added together.", "Italic")]
    SimpleDocTemplate(out, leftMargin=40, rightMargin=40, title="Procurement review").build(story)
    return out.getvalue()
