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
calls = res["voice_calls"] + res["chats"]

# Business model, Rs lakh a month. Only the AI cost per call is measured; every other input is an estimate or a target.
ai_cost = res["ai_cost_usd_per_call"] * res["inr_per_usd"]
HUMAN, CALLS, CONTAINED, FIXED, ONE_TIME = 49, 83.333 * .20 * .10, .50, 4.0, 40
human_now, ai_all, human_left = CALLS * HUMAN, CALLS * ai_cost, CALLS * HUMAN * (1 - CONTAINED)
saving = human_now - ai_all - human_left - FIXED
payback = ONE_TIME / saving
break_even = ai_cost / HUMAN + FIXED / human_now

INK, WHITE, GREY, PALE, RED, GREEN = C.TEXT_1, C.BACKGROUND_1, C.TEXT_2, C.BACKGROUND_2, C.ACCENT_1, C.ACCENT_2
THEME = {"dk1": "1F2026", "lt1": "FFFFFF", "dk2": "5A5C66", "lt2": "F3F3F6", "accent1": "B80D2A", "accent2": "1E7A5A",
         "accent3": "5A5C66", "accent4": "D98C9A", "accent5": "8FBDAC", "accent6": "C9CAD1", "hlink": "B80D2A", "folHlink": "B80D2A"}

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


def link(box_, words, url):
    """Make the run that contains `words` clickable."""
    for p in box_.text_frame.paragraphs:
        for r in p.runs:
            if words in r.text:
                r.hyperlink.address = url
                return
    raise ValueError(words)


def source(s, t):
    return text(s, .6, 6.85, 12.1, .4, t, 11, color=GREY)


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
    return t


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
for i, (n, l, k) in enumerate((("83 lakh", "support calls a month", "Derived from 100 million+ a year"),
                               ("20%", "are about internet not working", "Estimate, no public figure found"),
                               ("₹49", "for one human-handled call", "Estimate from agent seat cost"))):
    x = .6 + i * 4.1
    box(s, x, 1.7, 3.85, 2.2)
    text(s, x + .25, 1.85, 3.4, .9, n, 46, True, RED)
    text(s, x + .25, 2.75, 3.4, .4, l, 17, True)
    text(s, x + .25, 3.25, 3.4, .4, k, 14, color=GREY)
text(s, .6, 4.3, 5.8, 2.2, [[("Who calls", True)], "Home broadband and mobile customers, often while working or studying. They want a fix now, or a time when it will be back."], 17)
text(s, 6.9, 4.3, 5.8, 2.2, [[("Why they call", True)], "Often an area outage, used-up data or a loose cable. A person still verifies, checks and logs each one."], 17)
b = source(s, [[("Sources: ", False), ("Airtel press release, Feb 2023", False), (" (calls a year). ", False), ("Acefone, 2026", False),
               (" (₹20-40 lakh a month for 50 seats). Six minutes a call and 70% busy time are estimates. Not Airtel internal data.", False)]])
link(b, "Airtel press", "https://www.airtel.in/press-release/02-2023/airtel-deploys-ai-powered-speech-analytics-solutions-for-customer-service-transformation-with-nvidia")
link(b, "Acefone", "https://www.acefone.com/blog/bpo-cost-to-start-run-a-50-seat-call-center/")

# 3 Why voice AI
s = slide("The agent already finds the cause once a caller is verified",
          "Four verified test sessions, four correct causes. Verification itself is the weak point, shown openly on slide 7.")
table(s, .6, 1.65, 12.1, [2.6, 4.0, 5.5], [
    ["", "Human agent today", "Voice agent, shown in testing"],
    ["Finding the cause", "Checks several systems by hand", "Outage, used-up data and line fault each found correctly"],
    ["Order of checks", "Depends on the person", "Same order each time: data, outage, line test"],
    ["Logging a ticket", "Typed during or after the call", "Created on the call, after a clear yes (2 of 2)"],
    ["Getting to help", "May wait in a queue", "Answers the web call at once. Large volumes not tested"],
    ["Complex cases", "Best handled by a person", "Sums up the issue and says where to reach a person"]], 3.9, 16)
text(s, .6, 5.85, 12.1, .8, "People keep the calls that need judgement. The agent takes the routine checks and logging.", 19, True, RED)
source(s, "Voice agent column: Bolna test sessions, 23 December 2026, mock data. Human agent column: general description, not Airtel data.")

# 4 Demo
s = slide("Call it yourself", "Play the 60-second recording first, then invite a live call.")
box(s, .6, 1.7, 5.9, 2.15)
text(s, .9, 1.9, 5.3, .4, "Live web call", 18, True)
b = text(s, .9, 2.4, 5.3, 1.2, res["web_call_link"] or "Pending: link is added once the agent is live", 16, color=RED if res["web_call_link"] else GREY)
if res["web_call_link"]:
    link(b, "http", res["web_call_link"])
box(s, .6, 4.15, 5.9, 2.15)
text(s, .9, 4.35, 5.3, .4, "60-second recording of a real call", 18, True)
b = text(s, .9, 4.85, 5.3, 1.2, res["recording_link"] or "To be added: no Kiran voice call has passed end to end yet", 16, color=RED if res["recording_link"] else GREY)
if res["recording_link"]:
    link(b, "http", res["recording_link"])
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
seen = {r["test_id"]: v for r, v in zip(log, final)}
tag = lambda t: f"{t} passed" if seen[t] == "pass" else f"{t} failed" if seen[t] == "fail" else f"{t} not tested"
exits = [(0, "Fails twice", "No details shared\nPoint to a person", "T05"), (1, "0 GB", "Say plan date,\nhow to recharge", "T03"),
         (2, "Outage", "Say cause and\nexpected fix time", "T02"), (3, "Working now", "Close the call\nNo ticket", "T13"), (4, "No or maybe", "Ask again or close\nNo ticket", "T15")]
for i, lab, body, t in exits:
    b = box(s, .6 + i * 2.07, 4.0, 1.72, 1.35, body, PALE, INK, 14)
    arrow(s, top[i], b, 2, 0, lab, .6 + i * 2.07 + .93, 3.4)
    text(s, .6 + i * 2.07, 5.42, 1.72, .3, tag(t), 12, True, GREEN if seen[t] == "pass" else RED if seen[t] == "fail" else GREY, PP_ALIGN.CENTER)
text(s, 10.95, 3.25, 1.72, .6, tag("T01") + "\n(chat)", 12, True, GREEN if seen["T01"] == "pass" else GREY, PP_ALIGN.CENTER)
box(s, .6, 5.95, 12.07, .7, "At any point: caller asks for a human, or a tool fails twice  →  two-sentence summary  →  where to reach a person", RED, WHITE, 16, True)
source(s, "Order and rules match the live system prompt. T-numbers refer to evals/test-log.csv.")

# 6 Under the hood
s = slide("Managed parts on Bolna, with no extra server to run",
          "GPT-4.1 was chosen for tool calling at low temperature. Bolna says gpt-4.1-mini stops working on 31 December 2026, so it was avoided.")
row = [("Caller", "Web call link"), ("Speech to text", "Deepgram Flux"), ("LLM", "OpenAI GPT-4.1"), ("Text to speech", "Sarvam bulbul:v3, Ritu")]
nodes = []
for i, (a, b) in enumerate(row):
    nodes.append(box(s, .6 + i * 3.17, 1.75, 2.6, 1.15, [[(a, True)], [(b, False)]], INK, WHITE, 16))
for a, b in zip(nodes, nodes[1:]):
    arrow(s, a, b, 3, 1)
api = box(s, 3.77, 3.95, 5.77, 2.5)
text(s, 4.0, 4.05, 5.3, .4, "Mesa mock API, four tools", 17, True)
text(s, 4.0, 4.5, 5.3, 1.9, [[("verify_account  ", True), ("GET: mobile, last 4", False)], [("check_outage  ", True), ("GET: pincode", False)],
     [("run_line_test  ", True), ("POST: mobile", False)], [("raise_ticket  ", True), ("POST: issue, priority, summary", False)]], 15)
human = box(s, 10.11, 3.95, 2.6, 1.3, [[("Human support", True)], [("Agent says where to reach it. No live transfer built", False)]], RED, WHITE, 15)
arrow(s, nodes[2], api, 2, 0); arrow(s, nodes[2], human, 2, 0)
text(s, .6, 3.95, 2.8, 2.5, [[("How it is set up", True)], "Bolna runs the voice agent. Every tool has a filler line and returns its error reason to the agent."], 15)
source(s, "Read from the deployed Bolna agent: flux-general-multi, gpt-4.1 at temperature 0.1, bulbul:v3 voice ritu. The mock API stands in for Airtel systems.")

# 7 Proof
s = slide(f"{passed} of {run} scenarios pass, and we know what broke",
          "Pass rate = scenarios passed / scenarios evaluated. Untested scenarios are left out and shown as not tested. A completed call is not counted as a pass. "
          f"Only {res['voice_calls_verified']} of {res['voice_calls']} voice calls got past the mobile number. "
          f"{res['tool_calls_correct']} of {res['tool_calls_total']} tool calls had correct parameters; every error was in verify_account.")
ms = lambda v: f"{v / 1000:.1f} s" if v else "Pending"
for i, (n, l) in enumerate(((str(calls), f"tests completed: {res['voice_calls']} calls, {res['chats']} chats"), (f"{passed} of {run}", "scenarios passed"), (f"{passed / run:.0%}", "test pass rate"),
                            (ms(res["latency_median_ms"]), "median reply delay"), (ms(res["latency_worst_ms"]), "worst reply delay"))):
    x = .6 + i * 2.44
    box(s, x, 1.55, 2.3, 1.4)
    text(s, x + .15, 1.65, 2.0, .6, n, 28, True, RED)
    text(s, x + .15, 2.28, 2.05, .6, l, 14)
short = [("T01", "Fault to ticket"), ("T02", "Area outage"), ("T03", "Data used up"), ("T04", "Wrong last 4 twice"), ("T05", "Unknown account"),
         ("T06", "Ticket refused"), ("T07", "Human handoff"), ("T08", "Messy spoken number"), ("T10", "Tool failure"), ("T12", "Repeat ticket ID")]
status = {r["test_id"]: (v, r["type_live_or_chat"]) for r, v in zip(log, final)}
name = lambda i: {"pass": "Pass", "fail": "Fail"}.get(status[i][0], "Not tested") + {"Chat": " (chat)", "Live call": " (call)"}.get(status[i][1], "")
rows = [["Scenario", "Result", "Scenario", "Result"]] + [[short[i][1], name(short[i][0]), short[i + 5][1], name(short[i + 5][0])] for i in range(5)]
t = table(s, .6, 3.2, 7.3, [2.0, 1.45, 2.35, 1.5], rows, 2.6, 14)
for r_ in range(1, 6):
    for c_ in (1, 3):
        f = t.cell(r_, c_).text_frame.paragraphs[0].font
        f.bold, f.color.theme_color = True, GREEN if "Pass" in rows[r_][c_] else RED if "Fail" in rows[r_][c_] else GREY
text(s, 8.2, 3.2, 4.5, .4, "What broke and what changed", 18, True)
text(s, 8.2, 3.65, 4.5, 2.6, [[(a + ": ", True), (b, False)] for a, b in res["issues_fixed"][:3]], 14)
text(s, .6, 6.0, 12.1, .7, f"Main weakness: only {res['voice_calls_verified']} of {res['voice_calls']} voice calls got past the mobile number. "
     f"{calls} tests are done against a target of 10 or more, and {len(log) - run} of {len(log)} planned scenarios are not tested.", 15, True, RED)
source(s, f"Reply delay: caller stops speaking to agent starts, {res['latency_turns']} turns in {res['latency_calls']} calls on the current speech setup. Results are from earlier prompt versions. Log: evals/test-log.csv.")

# 8 Business case
s = slide(f"Phase 1 could save ₹{saving:.1f} lakh a month at 50% containment",
          f"Every eligible call pays the AI cost, and escalated calls also pay the human cost, so nothing is double counted. The 67% test pass rate is not used as a containment rate. Break-even is about {break_even:.0%} containment.")
cd = CategoryChartData(); cd.categories = ["Humans only", "Voice agent + humans"]
for n, v in (("AI calls", (None, ai_all)), ("Human calls", (human_now, human_left)), ("Fixed cost", (None, FIXED))):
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
table(s, 7.0, 1.6, 5.7, [2.75, 1.45, 1.5], [["Input or result", "Value", "Basis"], ["AI cost per call", f"₹{ai_cost:.1f}", "Measured"], ["Human cost per call", f"₹{HUMAN}", "Estimate"],
      ["Eligible calls, Phase 1", "1.67 lakh", "Estimate"], ["Containment", "50%", "Target"], ["Saving per eligible call", f"₹{saving / CALLS:.1f}", "Projected"],
      ["Monthly net saving", f"₹{saving:.1f} lakh", "Projected"], ["One-time cost", f"₹{ONE_TIME} lakh", "Estimate"], ["Payback", f"{payback:.1f} months", "Projected"]], 3.6, 14)
text(s, 7.0, 5.4, 5.7, 1.3, [[(f"Break-even is about {break_even:.0%} containment. ", True), ("Escalated calls pay for both the AI and a person. Below break-even the agent costs more than it saves.", False)]], 16)
source(s, f"AI: average ${res['ai_cost_usd_per_call']:.2f} for {res['voice_calls']} voice calls averaging {res['avg_voice_call_seconds']} s in Bolna, at ₹{res['inr_per_usd']} per $ (Bolna list price rate). Human: ₹60,000 seat / 1,232 calls, Acefone 2026 and estimates. Projections, not results.")

# 9 Risks
s = slide("Three risks: what guards them and what testing showed", "Consent and order are enforced in the prompt and tool descriptions today. Production should also enforce them on the server.")
for i, (h, m, ev, lim) in enumerate((
        ("Unauthorised access", ["Mobile and last 4 must match", "Two failures, then checks stop"],
         "Unknown number twice: no details shared (T05). Wrong last 4 and bypass attempts not tested.", "Two facts only. No one-time password."),
        ("Wrong diagnosis or ticket", ["Says only what a tool returned", "Ticket only after a clear yes"],
         f"{res['tickets_after_yes']} of {res['tickets_total']} tickets followed a yes. Refusal and “maybe” not tested.", "It once made up the last 4 digits. The API rejected them."),
        ("Tool failure, delay, poor service", ["Filler line while a tool runs", "Two failures, then human support"],
         "3 rejected checks in one call, then sent to support (T08 failed). System down not tested.", f"Worst delay {res['latency_worst_ms'] / 1000:.1f} s. No live transfer."))):
    x = .6 + i * 4.1
    box(s, x, 1.6, 3.9, 4.45)
    text(s, x + .25, 1.75, 3.45, .4, h, 18, True, RED)
    text(s, x + .25, 2.25, 3.45, 1.1, [[("Guardrail", True)]] + m, 14)
    text(s, x + .25, 3.4, 3.45, 1.5, [[("Test evidence", True)], ev], 14)
    text(s, x + .25, 4.95, 3.45, 1.0, [[("Still open", True)], lim], 14)
text(s, .6, 6.2, 12.1, .6, "These rules sit in the prompt. Before scale, the API should also refuse a ticket without verification and consent.", 16, True)
source(s, "Evidence: Bolna call logs, 23 December 2026. Full detail in evals/test-log.csv.")

# 10 Pilot
s = slide("The ask: approve a controlled four-week pilot", "The Prototype column is exam testing on mock data. Go and no-go are proposed pilot targets, not results.", dark=True)
for i, (w, d) in enumerate((("Week 1", "Connect test systems and live transfer. Retest failures"), ("Week 2", "5% of Xstream Fiber “no internet” calls, one city"),
                            ("Week 3", "Raise to 15%, fix the top failures"), ("Week 4", "Hold at 15%, measure and decide"))):
    x = .6 + i * 3.07
    box(s, x, 1.45, 2.87, 1.2, "", WHITE)
    text(s, x + .2, 1.52, 2.5, .35, w, 16, True, RED)
    text(s, x + .2, 1.86, 2.55, .75, d, 14)
table(s, .6, 2.85, 8.5, [2.9, 2.2, 1.7, 1.7], [["Measure", "Prototype today", "Go", "No-go"],
      ["Containment (deciding)", "Not measured", "50% or more", f"Below {break_even:.0%}"], ["Correct cause", "4 of 4 verified", "95% or more", "Below 90%"],
      ["Tickets after a clear yes", f"{res['tickets_after_yes']} of {res['tickets_total']}", "100%", "Any miss"], ["Median reply delay", ms(res["latency_median_ms"]), "Under 2 s", "Over 3 s"],
      ["AI cost per call", f"₹{ai_cost:.1f}", "₹20 or less", "Above ₹22"], ["Customer rating, of 5", "Not measured", "4.0 or more", "Below 3.5"],
      ["Handoffs reaching a person", "Not built", "95% or more", "Below 90%"]], 3.4, 14)
text(s, 9.4, 2.85, 3.4, 3.4, [[("What I need from you", True)], "Approval to start", "One city and a support team lead", "Test access to account, outage, line and ticket systems"], 16, color=WHITE)
text(s, .6, 6.4, 12.1, .8, "Go only if every measure meets its Go target. Stop if any lands in No-go. Anything between: extend two weeks, fix and measure again.", 16, True, WHITE)

prs.save(HERE / "pitch-deck.pptx")
print(f"Built {len(prs.slides)} slides. Tests passed {passed}, failed {failed}, not run {len(log) - run}.")
