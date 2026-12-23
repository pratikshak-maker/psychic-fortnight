"""Build pitch-deck.pptx. Slides 4 and 7 read results.json and evals/test-log.csv, so rerun after testing.

issues_fixed takes up to three pairs: [["what went wrong", "what fixed it"], ...]
"""
import csv, json, re
from pathlib import Path
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.dml import MSO_THEME_COLOR as C
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
res = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
with open(HERE.parent / "evals" / "test-log.csv", encoding="utf-8-sig") as f:
    log = list(csv.DictReader(f))
final = [(r["retest_result"].strip() or r["result"].strip()).lower() for r in log]
passed, failed = final.count("pass"), final.count("fail")
run = passed + failed

INK, WHITE, GREY, PALE, RED, GREEN = C.TEXT_1, C.BACKGROUND_1, C.TEXT_2, C.BACKGROUND_2, C.ACCENT_1, C.ACCENT_2
THEME = {"dk1": "1F2026", "lt1": "FFFFFF", "dk2": "5A5C66", "lt2": "F3F3F6", "accent1": "B80D2A", "accent2": "1E7A5A",
         "accent3": "5A5C66", "accent4": "D98C9A", "accent5": "8FBDAC", "accent6": "C9CAD1"}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
for rel in prs.slide_master.part.rels.values():
    if rel.reltype.endswith("/theme"):
        x = rel.target_part.blob.decode("utf-8")
        for name, value in THEME.items():
            x = re.sub(rf"(<a:{name}>).*?(</a:{name}>)", rf'\1<a:srgbClr val="{value}"/>\2', x, flags=re.S)
        rel.target_part._blob = x.encode("utf-8")
LAYOUT = prs.slide_layouts[5]  # Title Only
for ph in list(LAYOUT.placeholders):
    if ph.placeholder_format.type == 1 or ph.placeholder_format.idx == 0:
        ph.left, ph.top, ph.width, ph.height = Inches(.6), Inches(.4), Inches(12.1), Inches(1.0)
    else:
        ph._element.getparent().remove(ph._element)


def text(s, x, y, w, h, content, size=16, bold=False, color=INK, align=None, anchor=MSO_ANCHOR.TOP):
    """content: string or list of paragraphs; a paragraph may be a list of (text, bold) runs."""
    b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_text(b.text_frame, content, size, bold, color, align, anchor)
    return b


def fill_text(tf, content, size, bold, color, align, anchor):
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate(content if isinstance(content, list) else [content]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6)
        if align:
            p.alignment = align
        for t, b in (para if isinstance(para, list) else [(para, bold)]):
            r = p.add_run()
            r.text, r.font.size, r.font.bold = t, Pt(size), b
            r.font.color.theme_color = color


def box(s, x, y, w, h, content="", fill=PALE, color=INK, size=15, bold=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    b = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        b.adjustments[0] = .08
    b.fill.solid(); b.fill.fore_color.theme_color = fill
    b.line.fill.background(); b.shadow.inherit = False
    fill_text(b.text_frame, content, size, bold, color, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    b.text_frame.margin_left = b.text_frame.margin_right = Inches(.1)
    return b


def arrow(s, a, b, start, end, label=None, lx=0, ly=0):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, 0, 0, 0)
    c.begin_connect(a, start); c.end_connect(b, end)
    c.line.color.theme_color, c.line.width = GREY, Pt(1.75)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle"}))
    if label:
        text(s, lx, ly, 1.4, .3, label, 14, color=GREY)


def slide(title, notes, dark=False):
    s = prs.slides.add_slide(LAYOUT)
    t = s.shapes.title
    t.text = title
    t.text_frame.word_wrap, t.text_frame.vertical_anchor = True, MSO_ANCHOR.MIDDLE
    p = t.text_frame.paragraphs[0]
    p.alignment, p.font.size, p.font.bold = PP_ALIGN.LEFT, Pt(34), True
    p.font.color.theme_color = WHITE if dark else INK
    t.text_frame.margin_left = 0
    if dark:
        s.background.fill.solid(); s.background.fill.fore_color.theme_color = INK
    s.notes_slide.notes_text_frame.text = notes
    return s


def source(s, t):
    text(s, .6, 6.85, 12.1, .4, t, 11, color=GREY)


def table(s, x, y, w, widths, rows, height, size=15):
    t = s.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(w), Inches(height)).table
    for i, wd in enumerate(widths):
        t.columns[i].width = Inches(wd)
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.fill.solid(); cell.fill.fore_color.theme_color = INK if r == 0 else (PALE if r % 2 else WHITE)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text = val
            for p in cell.text_frame.paragraphs:
                p.font.size, p.font.bold = Pt(size), r == 0 or c == 0
                p.font.color.theme_color = WHITE if r == 0 else INK


# 1 Title
s = slide("Airtel Internet Support Voice AI", "Pitch to the head of customer support at Airtel.", dark=True)
t = s.shapes.title
t.left, t.top, t.width, t.height = Inches(.9), Inches(2.1), Inches(11.5), Inches(1.2)
t.text_frame.paragraphs[0].font.size = Pt(50)
text(s, .9, 3.4, 11, .9, "Answers “my internet is not working” calls, finds the cause and gives one clear next step", 22, color=WHITE)
text(s, .9, 5.3, 11, .5, "Pratiksha Kudtarkar  |  Section B", 20, True, WHITE)
text(s, .9, 6.6, 11.5, .4, "Mesa School of Business, 23 December 2026. Mock API and mock data. Not affiliated with or endorsed by Airtel.", 12, color=C.ACCENT_6)

# 2 Problem
s = slide("Simple internet faults still take up a person’s time",
          "Call volume is from Airtel's own 2023 press release. The internet share is my estimate; Airtel can replace it with real data.")
for i, (n, l, k) in enumerate((("83 lakh", "support calls a month", "From 100 million+ a year"),
                               ("20%", "are about internet not working", "Estimate, no public figure found"),
                               ("₹49", "for one human-handled call", "Estimate from agent seat cost"))):
    x = .6 + i * 4.1
    box(s, x, 1.7, 3.85, 2.2)
    text(s, x + .25, 1.85, 3.4, .9, n, 46, True, RED)
    text(s, x + .25, 2.75, 3.4, .4, l, 17, True)
    text(s, x + .25, 3.25, 3.4, .4, k, 14, color=GREY)
text(s, .6, 4.3, 5.8, 2.2, [[("Who calls", True)], "Home broadband and mobile customers, often while working or studying. They want a fix now, or a time when it will be back."], 17)
text(s, 6.9, 4.3, 5.8, 2.2, [[("Why they call", True)], "Often an area outage, used-up data or a loose cable. A person still verifies, checks and logs each one."], 17)
source(s, "Sources: Airtel press release, Feb 2023 (calls a year). Acefone, 2026 (₹20-40 lakh a month for 50 seats). Six minutes and 70% busy time are estimates.")

# 3 Why voice AI
s = slide("The agent can take the routine calls from start to finish",
          "Why now: speech and tool-calling models can hold a call like this, and the per-minute price is published.")
table(s, .6, 1.65, 12.1, [2.9, 4.4, 4.8], [
    ["", "Human agent today", "Voice agent"],
    ["Start of the call", "Can wait in a queue", "Answers at once, up to its call capacity"],
    ["Finding the cause", "Checks several systems by hand", "Checks data, outage and line in a fixed order"],
    ["Hours", "Depends on shifts", "Can run day and night"],
    ["Logging a ticket", "Typed after or during the call", "Created on the call, after a clear yes"],
    ["Complex or upset callers", "Best handled by a person", "Sums up the issue, says where to reach a person"]], 3.9, 16)
text(s, .6, 5.85, 12.1, .8, "People keep the calls that need judgement. The agent takes verification, checks and logging.", 19, True, RED)

# 4 Demo
s = slide("Call it yourself", "Play the 60-second recording first, then invite a live call.")
box(s, .6, 1.7, 5.9, 2.15)
text(s, .9, 1.9, 5.3, .4, "Live web call", 18, True)
text(s, .9, 2.4, 5.3, 1.2, res["web_call_link"] or "Pending: link is added once the agent is live", 16, color=RED if res["web_call_link"] else GREY)
box(s, .6, 4.15, 5.9, 2.15)
text(s, .9, 4.35, 5.3, .4, "60-second recording of a real call", 18, True)
text(s, .9, 4.85, 5.3, 1.2, res["recording_link"] or "Pending: recorded during the testing window", 16, color=RED if res["recording_link"] else GREY)
text(s, 7.0, 1.7, 5.7, .4, "Try these mock accounts", 18, True)
table(s, 7.0, 2.25, 5.7, [1.9, 1.0, 2.8], [["Mobile", "Last 4", "What happens"], ["91000 00204", "3388", "Line fault, then a ticket"],
      ["91000 00201", "4821", "Area outage"], ["91000 00202", "1137", "Data used up"]], 2.3)
text(s, 7.0, 4.95, 5.7, 1.3, "Then try to trip it: say “maybe” to the ticket, ask for a person, or give the wrong last four digits.", 17)

# 5 Flow
s = slide("One path to a fix, with an early exit for each cause", "Top row is the happy path. Each exit below stops the call from going further than it needs to.")
labels = ["Verify\nmobile + last 4", "Data left?", "Check outage", "Line test\nand self-fix", "Read summary\nget a clear yes", "Raise ticket\nread ID, SLA"]
top = [box(s, .6 + i * 2.07, 2.0, 1.72, 1.15, l, INK if i < 5 else GREEN, WHITE, 15, True) for i, l in enumerate(labels)]
for a, b in zip(top, top[1:]):
    arrow(s, a, b, 3, 1)
exits = [(0, "Fails twice", "No details shared\nPoint to a person"), (1, "0 GB", "Say plan date\nHow to recharge\nNo line test"),
         (2, "Outage", "Say cause and\nexpected fix time\nNo line test"), (3, "Working now", "Close the call\nNo ticket"), (4, "No or maybe", "Ask again or close\nNo ticket")]
for i, lab, body in exits:
    b = box(s, .6 + i * 2.07, 4.1, 1.72, 1.35, body, PALE, INK, 14)
    arrow(s, top[i], b, 2, 0, lab, .6 + i * 2.07 + .93, 3.42)
box(s, .6, 5.95, 12.07, .7, "At any point: caller asks for a human, or a tool fails twice in a row  →  two-sentence summary  →  where to reach a person", RED, WHITE, 16, True)

# 6 Under the hood
s = slide("Managed parts on Bolna, with no extra server to run",
          "GPT-4.1 was chosen for tool calling at low temperature. Bolna says gpt-4.1-mini stops working on 31 December 2026, so it was avoided.")
row = [("Caller", "Web or phone"), ("Speech to text", "Sarvam saaras:v4"), ("LLM", "OpenAI GPT-4.1"), ("Text to speech", "Sarvam bulbul:v3")]
nodes = []
for i, (a, b) in enumerate(row):
    nodes.append(box(s, .6 + i * 3.17, 1.75, 2.6, 1.15, [[(a, True)], [(b, False)]], INK, WHITE, 16))
for a, b in zip(nodes, nodes[1:]):
    arrow(s, a, b, 3, 1)
api = box(s, 3.77, 3.95, 5.77, 2.5)
text(s, 4.0, 4.05, 5.3, .4, "Mesa mock API, four tools", 17, True)
text(s, 4.0, 4.5, 5.3, 1.9, [[("verify_account  ", True), ("GET: mobile, last 4", False)], [("check_outage  ", True), ("GET: pincode", False)],
     [("run_line_test  ", True), ("POST: mobile", False)], [("raise_ticket  ", True), ("POST: issue, priority, summary", False)]], 15)
human = box(s, 10.11, 3.95, 2.6, 1.3, [[("Human support", True)], [("Told where to reach it. Live transfer comes in the pilot", False)]], RED, WHITE, 15)
arrow(s, nodes[2], api, 2, 0); arrow(s, nodes[2], human, 2, 0)
text(s, .6, 3.95, 2.8, 2.5, [[("Built for failures", True)], "Every tool has a filler line and returns its error reason to the agent."], 15)

# 7 Proof
s = slide("Proof from real test calls" if run >= 10 else "Proof: tests are designed, live calls come next",
          "Results come from evals/test-log.csv. API checks test the mock API only, not the voice agent.")
ms = lambda v: f"{v / 1000:.1f} s" if v else "Pending"
for i, (n, l) in enumerate(((f"{passed} of {run}" if run else "Pending", "test cases passed"), (ms(res["latency_median_ms"]), "median latency"),
                            (ms(res["latency_worst_ms"]), "worst latency"), ("14 of 14", "mock API checks passed"))):
    x = .6 + i * 3.07
    box(s, x, 1.65, 2.87, 1.45)
    text(s, x + .2, 1.78, 2.5, .7, n, 30, True, GREY if n == "Pending" else RED)
    text(s, x + .2, 2.55, 2.5, .4, l, 15)
short = [("T01", "Fault to ticket"), ("T02", "Area outage"), ("T03", "Data used up"), ("T04", "Wrong last 4 twice"), ("T05", "Unknown number"), ("T06", "Ticket refused"),
         ("T07", "Human midway"), ("T08", "Messy number"), ("T10", "Tool failure"), ("T12", "Repeat ticket ID"), ("T13", "Self-fix works"), ("T15", "“Maybe” to ticket")]
status = {r["test_id"]: v for r, v in zip(log, final)}
name = lambda i: {"pass": "Pass", "fail": "Fail"}.get(status[i], "Not run")
rows = [["Test", "Result", "Test", "Result"]] + [[short[i][1], name(short[i][0]), short[i + 6][1], name(short[i + 6][0])] for i in range(6)]
table(s, .6, 3.4, 7.2, [2.5, 1.1, 2.5, 1.1], rows, 3.0, 14)
text(s, 8.2, 3.4, 4.5, .4, "Found and fixed", 18, True)
issues = [[(a + ": ", True), (b, False)] for a, b in res["issues_fixed"][:3]] or ["Pending. Filled from failed tests, their fix and the retest."]
text(s, 8.2, 3.9, 4.5, 2.5, issues, 15)
source(s, (res["latency_method"] or "Latency will come from Bolna Call History.") + " Full log of 20 cases: evals/test-log.csv. The API checks do not test the voice agent.")

# 8 Business case
s = slide("Phase 1 could save ₹9 lakh a month at 50% containment",
          "Every eligible call pays the AI cost, and escalated calls also pay the human cost, so nothing is double counted. Break-even is about 39% containment.")
cd = CategoryChartData(); cd.categories = ["Humans only", "Voice agent + humans"]
for n, v in (("AI calls", (None, 27.6)), ("Human calls", (81.7, 40.8)), ("Fixed cost", (None, 4.0))):
    cd.add_series(n, v)
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_STACKED, Inches(.6), Inches(1.55), Inches(6.0), Inches(5.1), cd).chart
ch.font.size = Pt(14); ch.has_title = True
ch.chart_title.text_frame.text = "Monthly cost, ₹ lakh (1.67 lakh calls)"
ch.chart_title.text_frame.paragraphs[0].font.size = Pt(15); ch.chart_title.text_frame.paragraphs[0].font.bold = True
ch.has_legend, ch.legend.position, ch.legend.include_in_layout = True, XL_LEGEND_POSITION.BOTTOM, False
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.plots[0].gap_width = 60; ch.plots[0].overlap = 100
for ser, col, lab in zip(ch.plots[0].series, (RED, INK, C.ACCENT_6), (WHITE, WHITE, INK)):
    ser.format.fill.solid(); ser.format.fill.fore_color.theme_color = col
    dl = ser.data_labels
    dl.show_value, dl.number_format, dl.number_format_is_linked, dl.position = True, "0.0", False, XL_LABEL_POSITION.CENTER
    dl.font.size = Pt(14); dl.font.color.theme_color = lab
table(s, 7.0, 1.65, 5.7, [3.6, 2.1], [["Estimate", "Value"], ["AI-handled call", "₹16.56"], ["Human-handled call", "₹49"],
      ["Eligible calls, all / Phase 1", "16.7 / 1.67 lakh"], ["Monthly saving, Phase 1", "₹9.2 lakh"], ["One-time cost", "₹40 lakh"], ["Payback", "4.3 months"]], 3.3)
text(s, 7.0, 5.2, 5.7, 1.4, [[("Break-even is about 39% containment. ", True), ("Below that the agent costs more than it saves, so the pilot measures it first.", False)]], 17)
source(s, "AI: Bolna list price ₹5.52 a minute x 3 minutes (estimate). Human: ₹60,000 seat / 1,232 calls, from Acefone 2026 and estimates. Fixed and one-time costs are estimates.")

# 9 Risks
s = slide("Three risks, and what the agent does about each", "Consent and order are enforced in the prompt and tool descriptions today. Production should also enforce them on the server.")
for i, (h, r, m, tst) in enumerate((
        ("Unauthorised access", "Someone tries another person's number.", ["Mobile and last 4 must match first", "Two failures, then checks stop", "No account details before a match"], "T04, T05, T16"),
        ("Wrong diagnosis or ticket", "The agent guesses, or acts without a yes.", ["Says only what a tool returned", "Reads the summary, then waits", "“Maybe” is not a yes"], "T06, T12, T15"),
        ("Tool failure, poor service", "A system is slow or down mid-call.", ["Filler line while a tool runs", "Honest failure line, no guessing", "Two failures, then human support"], "T07, T09, T10"))):
    x = .6 + i * 4.1
    box(s, x, 1.65, 3.9, 4.2)
    text(s, x + .25, 1.85, 3.4, .45, h, 20, True, RED)
    text(s, x + .25, 2.4, 3.4, .7, r, 16)
    text(s, x + .25, 3.25, 3.4, 1.9, ["✓  " + v for v in m], 15)
    text(s, x + .25, 5.35, 3.4, .35, "Test cases: " + tst, 14, color=GREY)
text(s, .6, 6.1, 12.1, .7, "Known limit: these rules sit in the prompt. Before scale, the API should also refuse a ticket without verification and consent.", 16, True)

# 10 Pilot
s = slide("The ask: approve a four-week pilot", "All thresholds are pilot targets, not results.", dark=True)
for i, (w, d) in enumerate((("Week 1", "Connect test systems and live transfer to staff"), ("Week 2", "5% of Xstream Fiber “no internet” calls, one city"),
                            ("Week 3", "Raise to 15%, fix the top failures"), ("Week 4", "Hold at 15%, measure and decide"))):
    x = .6 + i * 3.07
    b = box(s, x, 1.65, 2.87, 1.6, "", WHITE)
    text(s, x + .2, 1.78, 2.5, .4, w, 18, True, RED)
    text(s, x + .2, 2.2, 2.5, 1.0, d, 15)
table(s, .6, 3.6, 7.6, [3.6, 2.0, 2.0], [["Pilot target", "Go", "No-go"], ["Containment (deciding metric)", "50% or more", "Below 39%"],
      ["Tickets raised without a clear yes", "0", "1 or more"], ["Correct cause, checked by staff", "95% or more", "Below 90%"], ["Median reply delay", "Under 2 s", "Over 3 s"]], 2.6)
text(s, 8.6, 3.6, 4.1, 2.8, [[("What I need from you", True)], "Approval to start", "One city and a support team lead", "Test access to account, outage, line and ticket systems"], 17, color=WHITE)
text(s, .6, 6.5, 12.1, .5, "Any result between go and no-go: extend two weeks, fix, and measure again.", 16, True, WHITE)

prs.save(HERE / "pitch-deck.pptx")
print(f"Built {len(prs.slides)} slides. Tests passed {passed}, failed {failed}, not run {len(log) - run}.")
