from datetime import datetime
import html
from io import BytesIO
from pathlib import Path
import unicodedata
from xml.sax.saxutils import escape as xml_escape
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    CondPageBreak,
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from utils import FLAT_THRESHOLD_PCT, RISK_TOLERANCE, TIME_HORIZON, TIMEZONE

GREEN, RED, AMBER = "#4ade80", "#f87171", "#fbbf24"
TAG_STYLES = {
    "Potential positive catalyst": ("#4ade80", "#12301d"),
    "Potential negative catalyst": ("#f97316", "#3a1a0c"),
    "Broader market factor":       ("#fbbf24", "#3a2e0c"),
    "Informational":               ("#a1a1aa", "#27272a"),
}
REC_STYLES = {"BUY NOW": GREEN, "SELL NOW": RED, "WAIT": AMBER}

CSS = """
<style>
.brief{font-family:'Segoe UI',system-ui,-apple-system,sans-serif;color:#f4f4f5;max-width:860px}
.brief .card{background:#000;border:1px solid #2a2a2a;border-radius:16px;padding:22px 24px;margin:0 0 20px}
.brief h2{font-size:20px;margin:0 0 14px;color:#f4f4f5}
.brief h3{font-size:17px;margin:0;color:#f4f4f5}
.brief .muted{color:#a1a1aa;font-size:13px}
.brief .row{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.brief .big{font-size:26px;font-weight:600}
.brief hr{border:0;border-top:1px solid #222;margin:18px 0}
.brief .idx{display:flex;flex-wrap:wrap;gap:10px;margin:12px 0}
.brief .tile{border:1px solid #2a2a2a;border-radius:10px;padding:8px 12px;min-width:150px}
.brief .dev{display:grid;grid-template-columns:28px 1fr;margin-bottom:16px}
.brief .num{color:#d4d4d8;font-size:16px}
.brief .devbody{border-left:2px solid #333;padding-left:12px}
.brief .dev:last-child .devbody{border-left-color:transparent}
.brief .devtitle{font-weight:600;font-size:16px}
.brief .pill{display:inline-block;border-radius:999px;padding:3px 12px;font-size:13px;margin-top:8px}
.brief a{color:#93c5fd}
.brief .rec{border-radius:999px;padding:6px 16px;font-weight:700;font-size:15px;border:2px solid}
.brief .cols{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.brief ul{margin:6px 0 0;padding-left:18px;line-height:1.5}
.brief p{line-height:1.55;margin:6px 0}
@media (max-width:640px){.brief .cols{grid-template-columns:1fr}}
</style>
"""

e = lambda s: html.escape(str(s if s is not None else ""))


def now_label() -> str:
    try:
        return datetime.now(ZoneInfo(TIMEZONE)).strftime("%d %b %Y, %H:%M")
    except Exception:
        return datetime.now().strftime("%d %b %Y, %H:%M")


def move_color(change, flat=FLAT_THRESHOLD_PCT):
    if change is None:
        return "#a1a1aa"
    return GREEN if change > flat else RED if change < -flat else AMBER


def render_market(snapshot, summary):
    main = next((r for r in snapshot if r["symbol"] == "^GSPC" and r["available"]), None)
    if main:
        c = main["change_pct"]
        label = (
            "Better than the previous session" if c > FLAT_THRESHOLD_PCT else
            "Worse than the previous session" if c < -FLAT_THRESHOLD_PCT else
            "Roughly flat vs. the previous session"
        )
        head = (
            f'<span class="big" style="color:{move_color(c)}">&#9679; {label}</span>'
            f'<span class="muted">S&amp;P 500, as of {e(main["as_of"])}</span>'
        )
    else:
        head = '<span class="muted">Index data unavailable today.</span>'
    tiles = ""
    for r in snapshot:
        if not r["available"]:
            tiles += f'<div class="tile"><div class="muted">{e(r["name"])}</div>n/a</div>'
            continue
        c = r["change_pct"]
        col = move_color(-c if r["symbol"] == "^VIX" else c)
        tiles += (
            f'<div class="tile"><div class="muted">{e(r["name"])}</div>'
            f'{r["close"]:,} <b style="color:{col}">{c:+.2f}%</b></div>'
        )
    return (
        f'<div class="card"><h2>Current market conditions</h2>'
        f'<div class="row">{head}</div><div class="idx">{tiles}</div>'
        f'<p>{e(summary)}</p></div>'
    )


def render_stock(item):
    stock, sig, rep = item["stock"], item["signals"], item["report"]
    title = f'Research output: {e(stock["company"])} ({e(stock["ticker"])})'
    if rep is None:
        return (
            f'<div class="card"><h2>{title}</h2><p class="muted">The analyst '
            f'did not return valid JSON. Raw output:</p><pre style="white-space:'
            f'pre-wrap">{e(item["raw"])}</pre></div>'
        )

    if sig.get("available"):
        c = sig["change_1d_pct"]
        bench = ""
        if "benchmark_change_1d_pct" in sig:
            bench = (
                f' Sector benchmark {e(sig["benchmark"])}: '
                f'{sig["benchmark_change_1d_pct"]:+.2f}%.'
            )
        move = (
            f'<div class="row" style="margin-bottom: 12px;">'
            f'<h3>Daily stock movement</h3>'
            f'<span class="big" style="color:{move_color(c)}">{c:+.2f}%</span>'
            f'</div>'
            f'<div class="muted">'
            f'Close {sig["last_close"]:,} on {e(sig["as_of"])}. '
            f'<span style="margin-left: 1.5em;">{e(sig["trend"])}.{bench}</span>'
            f'</div>'
        )
    else:
        move = '<h3>Daily stock movement</h3><div class="muted">Price data unavailable.</div>'

    devs = ""
    for i, d in enumerate(rep.get("developments", []), 1):
        fg, bg = TAG_STYLES.get(d.get("tag"), TAG_STYLES["Informational"])
        link = (
            f' <a href="{e(d.get("url"))}" target="_blank">{e(d.get("source") or "source")}</a>'
            if d.get("url") else ""
        )
        devs += (
            f'<div class="dev"><div class="num">{i}</div><div class="devbody">'
            f'<div class="devtitle">{e(d.get("title"))}</div>'
            f'<p>{e(d.get("summary"))}</p>'
            f'<div class="muted">{e(d.get("published"))}{link}</div>'
            f'<span class="pill" style="color:{fg};background:{bg}">{e(d.get("tag"))}</span>'
            f'</div></div>'
        )
    if not devs:
        devs = '<p class="muted">No distinct news found in the last 24 hours.</p>'

    rec = rep.get("recommendation", "WAIT")
    rc = REC_STYLES.get(rec, AMBER)
    bullets = lambda xs: "".join(f"<li>{e(x)}</li>" for x in (xs or []))

    return f"""
<div class="card">
  <h2>{title}</h2>
  {move}
  <hr><h3 style="margin-bottom:14px">Potential contributing developments</h3>
  {devs}
  <hr>
  <div class="row"><h3>Recommendation</h3>
    <span class="rec" style="color:{rc};border-color:{rc}">{e(rec)}</span></div>
  <p>{e(rep.get("verdict"))}</p>
  <div class="muted">Confidence: {e(rep.get("confidence"))}. Risk tolerance: {e(RISK_TOLERANCE)}.
    Horizon: {e(TIME_HORIZON)}.</div>
  <div class="cols" style="margin-top:14px">
    <div><b style="color:{GREEN}">Key investing reasons</b><ul>{bullets(rep.get("key_investing_reasons"))}</ul></div>
    <div><b style="color:{RED}">Key risks</b><ul>{bullets(rep.get("key_risks"))}</ul></div>
  </div>
  <p style="margin-top:12px"><b>Price signals:</b> {e(rep.get("price_signal_read"))}</p>
  <hr><h3>Research conclusion</h3>
  <p>{e(rep.get("research_conclusion"))}</p>
</div>"""


def render_briefing(snapshot, summary, reports, stamp=None):
    stamp = stamp or now_label()
    body = render_market(snapshot, summary) + "".join(render_stock(r) for r in reports)
    footer = (
        '<p class="muted">Generated by an AI research crew from public news '
        'and market data. Not financial advice; verify before acting.</p>'
    )
    return (
        f'{CSS}<div class="brief"><p class="muted">Daily portfolio briefing, '
        f'{stamp} ({e(TIMEZONE)})</p>{body}{footer}</div>'
    )


def save_html_report(html_content: str, output_path: str | Path = "briefing.html") -> Path:
    path = Path(output_path)
    path.write_text(html_content, encoding="utf-8")
    return path


# ---- PDF export (ReportLab) -------------------------------------------------

P_GREEN, P_RED, P_AMBER, P_GREY = "#15803d", "#b91c1c", "#b45309", "#6b7280"
P_INK, P_LINE = "#18181b", "#d4d4d8"
P_TAGS = {
    "Potential positive catalyst": ("#166534", "#dcfce7"),
    "Potential negative catalyst": ("#9a3412", "#ffedd5"),
    "Broader market factor":       ("#92400e", "#fef3c7"),
    "Informational":               ("#52525b", "#f4f4f5"),
}
P_REC = {"BUY NOW": P_GREEN, "SELL NOW": P_RED, "WAIT": P_AMBER}
HC = colors.HexColor


def _pdf_text(s) -> str:
    s = unicodedata.normalize("NFKC", str(s if s is not None else ""))
    s = s.encode("cp1252", "replace").decode("cp1252")
    return xml_escape(s)


def _pdf_move_color(change, invert=False) -> str:
    if change is None:
        return P_GREY
    if invert:
        change = -change
    return (
        P_GREEN if change > FLAT_THRESHOLD_PCT
        else P_RED if change < -FLAT_THRESHOLD_PCT
        else P_AMBER
    )


def _pdf_styles():
    base = ParagraphStyle("base", fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=HC(P_INK))
    return {
        "base": base,
        "muted": ParagraphStyle("muted", parent=base, fontSize=8.5, leading=12, textColor=HC(P_GREY)),
        "title": ParagraphStyle("title", parent=base, fontName="Helvetica-Bold", fontSize=19, leading=23),
        "h2": ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=14, leading=18, spaceAfter=4),
        "h3": ParagraphStyle("h3", parent=base, fontName="Helvetica-Bold", fontSize=11, leading=15),
        "bullet": ParagraphStyle("bullet", parent=base, leftIndent=10, bulletIndent=0, spaceAfter=2),
    }


def _pdf_pill(text: str, fg: str, bg: str, bold: bool = False, border: bool = False):
    font = "Helvetica-Bold" if bold else "Helvetica"
    size = 10.5 if bold else 8.5
    w = stringWidth(text, font, size) + 24
    p = Paragraph(
        _pdf_text(text),
        ParagraphStyle("pill", fontName=font, fontSize=size, leading=size + 2.5, textColor=HC(fg)),
    )
    t = Table([[p]], colWidths=[w], hAlign="LEFT")
    cmds = [
        ("BACKGROUND", (0, 0), (-1, -1), HC(bg)),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("ROUNDEDCORNERS", [7, 7, 7, 7]),
    ]
    if border:
        cmds.append(("BOX", (0, 0), (-1, -1), 1.4, HC(fg)))
    t.setStyle(TableStyle(cmds))
    return t, w


def build_pdf(snapshot, summary, reports, stamp=None) -> bytes:
    """Returns the briefing PDF as bytes."""
    st = _pdf_styles()
    W = A4[0] - 36 * mm - 12
    story = []
    stamp = stamp or now_label()

    story += [
        Paragraph("Daily portfolio briefing", st["title"]),
        Paragraph(
            _pdf_text(
                f"{stamp} ({TIMEZONE}). Risk tolerance: {RISK_TOLERANCE}. "
                f"Horizon: {TIME_HORIZON}."
            ),
            st["muted"],
        ),
        Spacer(1, 8),
        HRFlowable(width="100%", color=HC(P_LINE)),
        Spacer(1, 8),
    ]

    story.append(Paragraph("Current market conditions", st["h2"]))
    main = next((r for r in snapshot if r["symbol"] == "^GSPC" and r["available"]), None)
    if main:
        c = main["change_pct"]
        label = (
            "Better than the previous session" if c > FLAT_THRESHOLD_PCT else
            "Worse than the previous session" if c < -FLAT_THRESHOLD_PCT else
            "Roughly flat vs. the previous session"
        )
        story.append(
            Paragraph(
                f'<font color="{_pdf_move_color(c)}"><b>{label}</b></font> '
                f'<font color="{P_GREY}">(S&amp;P 500, as of {_pdf_text(main["as_of"])})</font>',
                st["base"],
            )
        )
    else:
        story.append(Paragraph("Index data unavailable today.", st["muted"]))
    story.append(Spacer(1, 6))

    rows = [[
        Paragraph("<b>Index</b>", st["base"]),
        Paragraph("<b>Close</b>", st["base"]),
        Paragraph("<b>Change</b>", st["base"]),
    ]]
    for r in snapshot:
        if not r["available"]:
            rows.append([Paragraph(_pdf_text(r["name"]), st["base"]), "n/a", ""])
            continue
        col = _pdf_move_color(r["change_pct"], invert=(r["symbol"] == "^VIX"))
        rows.append([
            Paragraph(_pdf_text(r["name"]), st["base"]),
            Paragraph(f'{r["close"]:,}', st["base"]),
            Paragraph(f'<font color="{col}"><b>{r["change_pct"]:+.2f}%</b></font>', st["base"]),
        ])
    t = Table(rows, colWidths=[W * 0.5, W * 0.25, W * 0.25], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, HC(P_LINE)),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story += [t, Spacer(1, 6), Paragraph(_pdf_text(summary), st["base"]), Spacer(1, 10)]

    for item in reports:
        stock, sig, rep = item["stock"], item["signals"], item["report"]
        story += [
            CondPageBreak(110 * mm),
            HRFlowable(width="100%", color=HC(P_LINE)),
            Spacer(1, 8),
            Paragraph(_pdf_text(f'Research output: {stock["company"]} ({stock["ticker"]})'), st["h2"]),
        ]
        if rep is None:
            story.append(Paragraph("The analyst did not return a valid report for this stock.", st["muted"]))
            story.append(Paragraph(_pdf_text(item["raw"][:600]), st["muted"]))
            continue

        if sig.get("available") and sig.get("change_1d_pct") is not None:
            c = sig["change_1d_pct"]
            head = Table(
                [[
                    Paragraph("Daily stock movement", st["h3"]),
                    Paragraph(
                        f'<font color="{_pdf_move_color(c)}"><b>{c:+.2f}%</b></font>',
                        ParagraphStyle("mv", parent=st["h2"], alignment=2, spaceAfter=0),
                    ),
                ]],
                colWidths=[W * 0.7, W * 0.3],
                hAlign="LEFT",
            )
            head.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]))
            bench = (
                f' Sector benchmark {sig["benchmark"]}: {sig["benchmark_change_1d_pct"]:+.2f}%.'
                if "benchmark_change_1d_pct" in sig else ""
            )
            story += [
                head,
                Paragraph(
                    _pdf_text(f'Close {sig["last_close"]:,} on {sig["as_of"]}. {sig["trend"]}.{bench}'),
                    st["muted"],
                ),
            ]
        else:
            story.append(Paragraph("Daily stock movement: price data unavailable.", st["muted"]))

        story += [Spacer(1, 8), Paragraph("Potential contributing developments", st["h3"]), Spacer(1, 6)]
        devs = rep.get("developments") or []
        if not devs:
            story.append(Paragraph("No distinct news found in the last 24 hours.", st["muted"]))
        for i, d in enumerate(devs, 1):
            fg, bg = P_TAGS.get(d.get("tag"), P_TAGS["Informational"])
            url = str(d.get("url") or "")
            link = (
                f' <a href="{xml_escape(url)}" color="#1d4ed8">{_pdf_text(d.get("source") or "source")}</a>'
                if url.startswith("http") else ""
            )
            pill, _ = _pdf_pill(str(d.get("tag") or "Informational"), fg, bg)
            body = [
                Paragraph(f'<b>{_pdf_text(d.get("title"))}</b>', st["base"]),
                Paragraph(_pdf_text(d.get("summary")), st["base"]),
                Paragraph(_pdf_text(d.get("published")) + link, st["muted"]),
                Spacer(1, 3),
                pill,
            ]
            row = Table([[Paragraph(str(i), st["base"]), body]], colWidths=[8 * mm, W - 8 * mm], hAlign="LEFT")
            row.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBEFORE", (1, 0), (1, 0), 1.2, HC(P_LINE)),
                ("LEFTPADDING", (1, 0), (1, 0), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(row)

        rec = str(rep.get("recommendation", "WAIT"))
        rc = P_REC.get(rec, P_AMBER)
        badge, bw = _pdf_pill(rec, rc, "#ffffff", bold=True, border=True)
        rec_row = Table([[Paragraph("Recommendation", st["h3"]), badge]], colWidths=[W - bw, bw], hAlign="LEFT")
        rec_row.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story += [
            Spacer(1, 4),
            HRFlowable(width="100%", color=HC(P_LINE)),
            Spacer(1, 6),
            rec_row,
            Spacer(1, 4),
            Paragraph(_pdf_text(rep.get("verdict")), st["base"]),
            Paragraph(_pdf_text(f'Confidence: {rep.get("confidence")}.'), st["muted"]),
            Spacer(1, 6),
        ]

        def bullets(title, color, items):
            cell = [Paragraph(f'<font color="{color}"><b>{title}</b></font>', st["base"]), Spacer(1, 3)]
            cell += [Paragraph(_pdf_text(x), st["bullet"], bulletText="\u2022") for x in (items or [])]
            return cell

        cols = Table(
            [[
                bullets("Key investing reasons", P_GREEN, rep.get("key_investing_reasons")),
                bullets("Key risks", P_RED, rep.get("key_risks")),
            ]],
            colWidths=[W / 2, W / 2],
            hAlign="LEFT",
        )
        cols.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        story += [
            cols,
            Spacer(1, 6),
            Paragraph(f'<b>Price signals:</b> {_pdf_text(rep.get("price_signal_read"))}', st["base"]),
            Spacer(1, 8),
            Paragraph("Research conclusion", st["h3"]),
            Paragraph(_pdf_text(rep.get("research_conclusion")), st["base"]),
            Spacer(1, 12),
        ]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(HC(P_GREY))
        canvas.drawString(
            18 * mm,
            9 * mm,
            "Generated by an AI research crew from public news and market data. "
            "Not financial advice; verify before acting.",
        )
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Page {doc.page}")
        canvas.restoreState()

    buf = BytesIO()
    SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=17 * mm,
        title="Daily portfolio briefing",
    ).build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()