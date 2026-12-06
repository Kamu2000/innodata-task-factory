#!/usr/bin/env python3
"""Build the Innodata solution deck PDF (11 slides, 16:9)."""
from reportlab.lib.pagesizes import landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import Paragraph
from reportlab.pdfgen import canvas

W, H = 960, 540  # 16:9 points

BG      = HexColor("#0D1526")
PANEL   = HexColor("#16233F")
PANEL2  = HexColor("#1B2C4E")
LINE    = HexColor("#2A3D63")
ACCENT  = HexColor("#38BDF8")
ACCENT2 = HexColor("#34D399")
WHITE   = HexColor("#F2F6FC")
BODY    = HexColor("#C4D2E4")
MUTED   = HexColor("#8496B3")
DARKTXT = HexColor("#0D1526")

OUT = "/home/hatch/workspace/innodata-submission/solution-deck.pdf"

def style(name, size, color, leading=None, bold=False, align=TA_LEFT, font=None):
    return ParagraphStyle(name, fontName=font or ("Helvetica-Bold" if bold else "Helvetica"),
                          fontSize=size, leading=leading or size * 1.32,
                          textColor=color, alignment=align)

S_H1    = style("h1", 40, WHITE, bold=True, leading=48)
S_H2    = style("h2", 27, WHITE, bold=True, leading=34)
S_SUB   = style("sub", 15.5, BODY, leading=22)
S_BODY  = style("body", 13.5, BODY, leading=19.5)
S_BODYB = style("bodyb", 13.5, WHITE, leading=19.5, bold=True)
S_SMALL = style("small", 11, MUTED, leading=15.5)
S_CELL  = style("cell", 12, BODY, leading=16)
S_CELLB = style("cellb", 12, WHITE, leading=16, bold=True)
S_MONO  = style("mono", 11.5, BODY, leading=17, font="Courier")
S_BIG   = style("big", 30, ACCENT, bold=True, leading=34, align=TA_CENTER)
S_BIGL  = style("bigl", 12, MUTED, leading=16, align=TA_CENTER)

def para(c, text, x, y_top, w, st):
    p = Paragraph(text, st)
    _, h = p.wrap(w, 1000)
    p.drawOn(c, x, y_top - h)
    return h

def base(c, num, kicker):
    c.setFillColor(BG); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(ACCENT); c.rect(0, H - 5, W, 5, stroke=0, fill=1)
    # footer
    c.setFont("Helvetica", 9.5); c.setFillColor(MUTED)
    c.drawString(40, 22, "TaskFactory — a Coding Task Factory for pallets/click")
    c.drawRightString(W - 40, 22, "Innodata AI Hackathon  ·  %d / 11" % num)
    # kicker + heading
    c.setFont("Helvetica-Bold", 11); c.setFillColor(ACCENT)
    c.drawString(40, H - 52, kicker.upper())

def heading(c, text, y=H - 66):
    h = para(c, text, 40, y, W - 80, S_H2)
    return y - h

def bullets(c, items, x, y_top, w, st=S_BODY, gap=9, marker_color=ACCENT):
    y = y_top
    for it in items:
        c.setFillColor(marker_color)
        c.circle(x + 4, y - 9, 2.6, stroke=0, fill=1)
        h = para(c, it, x + 16, y, w - 16, st)
        y -= h + gap
    return y

def panel(c, x, y_top, w, h, fill=PANEL):
    c.setFillColor(fill)
    c.roundRect(x, y_top - h, w, h, 8, stroke=0, fill=1)

# ---------------------------------------------------------------- slide 1
def s1(c):
    c.setFillColor(BG); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(ACCENT); c.rect(0, H - 5, W, 5, stroke=0, fill=1)
    c.setFillColor(ACCENT2); c.rect(0, 0, W, 5, stroke=0, fill=1)
    c.setFont("Helvetica-Bold", 13); c.setFillColor(ACCENT)
    c.drawCentredString(W/2, H - 120, "I N N O D A T A   A I   H A C K A T H O N   ·   C O D I N G   T A S K   F A C T O R Y")
    para(c, "TaskFactory", 0, H - 150, W, style("t", 64, WHITE, bold=True, leading=72, align=TA_CENTER))
    para(c, "A Coding Task Factory for <b>pallets/click</b>", 0, H - 230, W,
         style("t2", 22, BODY, leading=28, align=TA_CENTER))
    para(c, "An automated factory that turns a real open-source repository into<br/>"
           "Harbor-format feature-development task packages — generated, not handcrafted,<br/>"
           "and proven by a three-way validation matrix before any package ships.",
         60, H - 282, W - 120, style("t3", 14.5, BODY, leading=21, align=TA_CENTER))
    # stat strip
    stats = [("5", "Harbor task packages"), ("1,821", "oracle tests pass, 0 fail"),
             ("3 / 3", "validation checks, all tasks"), ("0", "harbor lint findings")]
    bw, gap, x0, ytop = 205, 14, (W - (4*205 + 3*14)) / 2, H - 348
    for i, (n, lab) in enumerate(stats):
        x = x0 + i * (bw + gap)
        panel(c, x, ytop, bw, 74)
        para(c, n, x, ytop - 8, bw, S_BIG)
        para(c, lab, x + 6, ytop - 46, bw - 12, S_BIGL)
    para(c, "Kamlesh Thakur (solo)  ·  Target: pallets/click 8.5.1  ·  Base commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
         40, 92, W - 80, style("t4", 11.5, MUTED, leading=16, align=TA_CENTER))

# ---------------------------------------------------------------- slide 2
def s2(c):
    base(c, 2, "Brief")
    y = heading(c, "The brief: benchmark tasks, produced by a factory — not by hand")
    y -= 14
    para(c, "TaskFactory turns the pallets/click repository (8.5.1) into Harbor-format "
            "feature-development task packages. A declarative <b>spec registry</b> binds, per task: an "
            "instruction file (the only file the evaluated AI sees), a reference solution patch, feature "
            "tests, a regression selection drawn from click's own suite, and a mutation patch.", 40, y, W - 80, S_BODY)
    y -= 108
    bullets(c, [
        "<b>Five different tasks</b>, each grep-verified absent from upstream before it was admitted — one planned task was swapped out when the check showed click already ships it.",
        "Every package carries SWE-bench-style <b>fail_to_pass / pass_to_pass</b> lists and a binary verifier: reward 1.0 if and only if every listed test passes.",
        "Every package is <b>validated three ways</b> before acceptance: nop (reward 0.0), oracle (reward 1.0), and mutation (a deliberate break the tests must catch).",
        "<b>Repeatable end to end:</b> <font face='Courier'>python3 factory.py all</font> regenerates and re-validates everything from a pristine checkout.",
    ], 40, y, W - 80)
    
# ---------------------------------------------------------------- slide 3
def s3(c):
    base(c, 3, "Opportunity")
    y = heading(c, "Good agent benchmarks are scarce, stale, and expensive to make")
    y -= 16
    cards = [
        ("Handcrafted tasks don't scale",
         "Each SWE-bench-style task needs a spec, a reference solution, feature tests, and a regression set. Written one by one, a handful of tasks costs days — and the set is exhausted as soon as models train on it."),
        ("Leaked tasks measure memory, not skill",
         "Static public task sets leak into training corpora. A factory that generates fresh tasks against a pinned real commit produces evaluation material models have never seen."),
        ("Unvalidated tasks mislead",
         "A task whose tests also pass on the untouched repo — or fail on a correct solution — silently corrupts every score built on it. Validation has to be part of production, not an afterthought."),
    ]
    bw, gap, x0 = 277, 14, 40
    for i, (t, b) in enumerate(cards):
        x = x0 + i * (bw + gap)
        panel(c, x, y, bw, 218)
        para(c, t, x + 16, y - 14, bw - 32, style("ct", 14.5, WHITE, bold=True, leading=19))
        para(c, b, x + 16, y - 62, bw - 32, style("cb", 12, BODY, leading=17.5))
    y -= 240
    para(c, "The opportunity: treat task production like manufacturing — a spec goes in, a validated, "
            "replayable task package comes out, at the cost of adding one registry entry.", 40, y, W - 80, S_BODYB)

# ---------------------------------------------------------------- slide 4
def s4(c):
    base(c, 4, "Features — the five generated tasks")
    y = heading(c, "Five features click doesn't have — verified by grep, not by assumption")
    y -= 12
    rows = [
        ("command-aliases", "Aliases for Group commands: dispatch, help listing, shell completion", "13", "178"),
        ("duration-type", "click.Duration — parses \"1h30m\" into a timedelta parameter value", "27", "68"),
        ("choice-prefix-matching", "Opt-in unambiguous prefix matching for Choice values", "10", "744"),
        ("toml-config-defaults", "click.toml_config_option — option defaults loaded from a TOML file section", "11", "722"),
        ("json-schema-export", "click.to_json_schema — introspect a CLI into a JSON Schema document", "10", "39"),
    ]
    x0, wtot = 40, W - 80
    colw = [215, 465, 100, 100]
    hdr = ["Task", "Feature (all new to click 8.5.1)", "fail_to_pass", "pass_to_pass"]
    ry = y
    c.setFillColor(PANEL2); c.roundRect(x0, ry - 30, wtot, 30, 5, stroke=0, fill=1)
    cx = x0 + 12
    for j, htxt in enumerate(hdr):
        para(c, htxt, cx, ry - 6, colw[j] - 16, S_CELLB); cx += colw[j]
    ry -= 30
    for i, r in enumerate(rows):
        rh = 44
        if i % 2 == 0:
            c.setFillColor(PANEL); c.roundRect(x0, ry - rh, wtot, rh, 5, stroke=0, fill=1)
        cx = x0 + 12
        for j, val in enumerate(r):
            st = style("c%d" % j, 12, WHITE if j == 0 else BODY, leading=16, font="Courier" if j == 0 else "Helvetica")
            para(c, val, cx, ry - 8, colw[j] - 16, st); cx += colw[j]
        ry -= rh + 4
    ry -= 8
    para(c, "Substantively different surfaces: name resolution, value parsing, value-resolution semantics, "
            "configuration plumbing, and introspection. The planned \"deprecated marking\" task was swapped for "
            "Choice prefix matching after grep showed click 8.5.1 already ships <font face='Courier'>deprecated=</font>.",
         40, ry, W - 80, S_SMALL)

# ---------------------------------------------------------------- slide 5
def s5(c):
    base(c, 5, "Process flow")
    y = heading(c, "From pinned repository to validated package in six stages")
    y -= 18
    steps = [
        ("1 · PIN", "Baseline frozen", "pallets/click 8.5.1 at commit cf19179e — suite green: 2,434 passed"),
        ("2 · GATE", "Novelty check", "grep proves each candidate feature is absent upstream before admission"),
        ("3 · SPEC", "Spec registry", "TaskSpec binds instruction, patch, tests, regression set, mutation"),
        ("4 · EMIT", "Package builder", "factory.py emits the Harbor package: instruction, solution, tests, env, task.toml"),
        ("5 · PROVE", "Validation matrix", "nop → 0.0 · oracle → 1.0 · mutation → break caught, for every package"),
        ("6 · LINT", "Static gate", "harbor lint (0.25.0): zero findings on all five packages"),
    ]
    bw, gap, x0 = 140, 8, 40
    for i, (k, t, b) in enumerate(steps):
        x = x0 + i * (bw + gap)
        panel(c, x, y, bw, 196)
        c.setFont("Helvetica-Bold", 10.5); c.setFillColor(ACCENT)
        c.drawString(x + 10, y - 22, k)
        para(c, t, x + 10, y - 30, bw - 20, style("st", 13, WHITE, bold=True, leading=17))
        para(c, b, x + 10, y - 66, bw - 20, style("sb", 10.5, BODY, leading=14.5))
        if i < 5:
            c.setFillColor(ACCENT); c.setFont("Helvetica-Bold", 14)
            c.drawCentredString(x + bw + gap/2, y - 104, "›")
    y -= 222
    panel(c, 40, y, W - 80, 64, PANEL2)
    para(c, "<b>One command, whole pipeline:</b>  <font face='Courier'>python3 factory.py all</font>  re-emits every package from the "
            "registry and re-runs the full validation matrix from a pristine checkout — deterministic and re-runnable.",
         56, y - 10, W - 112, S_BODY)

# ---------------------------------------------------------------- slide 6
def s6(c):
    base(c, 6, "Package anatomy (wireframes slot)")
    y = heading(c, "Inside one generated package: what the AI sees vs. what stays hidden")
    y -= 14
    panel(c, 40, y, 500, 268)
    para(c, "tasks/choice-prefix-matching/", 58, y - 12, 460, style("m0", 12.5, ACCENT, bold=True, leading=17, font="Courier"))
    tree = ("instruction.md&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# the ONLY file the evaluated AI sees<br/>"
            "task.toml&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# Harbor metadata: repo, base commit, license<br/>"
            "solution/<br/>"
            "&nbsp;&nbsp;solution.patch&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# reference implementation (git patch)<br/>"
            "&nbsp;&nbsp;solve.sh&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# applies the patch to the base commit<br/>"
            "tests/<br/>"
            "&nbsp;&nbsp;test_*.py&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# new feature tests<br/>"
            "&nbsp;&nbsp;fail_to_pass.json&nbsp;&nbsp;&nbsp;# must fail before, pass after<br/>"
            "&nbsp;&nbsp;pass_to_pass.json&nbsp;&nbsp;&nbsp;# regression IDs from click's own suite<br/>"
            "&nbsp;&nbsp;test.sh&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# verifier: reward 1.0 iff all listed pass<br/>"
            "environment/Dockerfile&nbsp;&nbsp;# click at base commit, pytest 8.3.4")
    para(c, tree, 58, y - 44, 470, S_MONO)
    x2 = 564
    bullets(c, [
        "<b>Seen by the AI:</b> instruction.md only — it pins the exact public API (names, signatures, error messages, edge cases) while leaving the implementation free.",
        "<b>Hidden:</b> the reference patch, the feature tests, and both test-ID lists — nothing to memorise or game.",
        "<b>Binary and total:</b> any listed regression failure scores 0.0, exactly as the task guide requires.",
    ], x2, y, W - 40 - x2, style("s6b", 12.5, BODY, leading=18), gap=12)

# ---------------------------------------------------------------- slide 7
def s7(c):
    base(c, 7, "Architecture")
    y = heading(c, "One generic pipeline; tasks are data, not code")
    y -= 14
    comps = [
        ("Spec registry — factory.py", "A TaskSpec declaratively binds slug, title, difficulty, instruction file, solution patch, feature tests, regression selection, and mutation patch. Adding a task = adding assets + one registry entry."),
        ("Emitter", "Rebuilds every package from assets/ and re-collects fail_to_pass / pass_to_pass IDs from the baseline suite with pytest --collect-only — the regression set is the real suite, not a hand-picked sample."),
        ("Validator", "Reproduces Harbor reward semantics locally with pytest against pristine baseline copies: nop, oracle, and mutation runs, with per-case logs preserved as evidence."),
        ("Methodology core — VerifiableBench", "The factory applies the same discipline as the VerifiableBench prototype: generate, check deterministically (no LLM judge), keep replayable evidence. Live run tonight: 28/28 scored calls."),
    ]
    yy = y
    for t, b in comps:
        panel(c, 40, yy, W - 80, 66)
        para(c, t, 56, yy - 8, W - 112, style("a1", 13.5, WHITE, bold=True, leading=17))
        para(c, b, 56, yy - 30, W - 112, style("a2", 11.5, BODY, leading=15.5))
        yy -= 76

# ---------------------------------------------------------------- slide 8
def s8(c):
    base(c, 8, "Technologies")
    y = heading(c, "Technology stack")
    y -= 14
    left = [
        "<b>Python 3.12</b> — factory, reference implementations, feature tests (standard library + pytest; stdlib tomllib powers the TOML task)",
        "<b>Harbor 0.25.0 format</b> — task.toml authored against <font face='Courier'>harbor task schema</font>, gated by <font face='Courier'>harbor lint</font> (zero findings)",
        "<b>Docker per task</b> — python:3.12.7-slim-bookworm, click installed editable at the base commit, pytest==8.3.4",
    ]
    right = [
        "<b>pallets/click 8.5.1</b> (BSD-3-Clause) @ cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 — target repo and source of all regression tests",
        "<b>SWE-bench conventions</b> — fail_to_pass / pass_to_pass test-ID lists; git patches as the solution and mutation representation",
        "<b>pytest as validation engine</b> — reproduces Harbor nop / oracle reward semantics locally; declared tooling: Muse (Kai) assisted authoring",
    ]
    bullets(c, left, 40, y, (W - 100) / 2, style("t8", 12.5, BODY, leading=18), gap=14)
    bullets(c, right, 500, y, (W - 100) / 2, style("t8b", 12.5, BODY, leading=18), gap=14)
    y -= 218
    panel(c, 40, y, W - 80, 58, PANEL2)
    para(c, "<b>Declared honestly:</b> the build machine has no Docker, so Harbor trials were not executed — "
            "<font face='Courier'>harbor check</font> aborts on the missing docker binary. Documented in validation/HARBOR_CHECKS.md, not hidden.",
         56, y - 9, W - 112, style("t8c", 12, BODY, leading=17))

# ---------------------------------------------------------------- slide 9
def s9(c):
    base(c, 9, "Cost structure")
    y = heading(c, "Cost structure: one VM, one evening, near-zero marginal cost per task")
    y -= 16
    cards = [
        ("Build cost", "The factory, all five reference implementations, tests, and the full validation matrix were built and run on a single commodity VM in one session. The only spend was LLM API usage for assisted authoring — no GPU, no paid datasets, no licensed components."),
        ("Run cost", "Validation is plain pytest on one machine: the full matrix (15 runs across 5 tasks, 1,821 oracle test executions) completes in minutes of ordinary CPU time. Packages target standard Docker infrastructure."),
        ("Marginal cost", "Task number six costs one registry entry plus its assets — instruction, patch, tests, mutation. No pipeline changes. That is the factory economics: cost grows with tasks authored, not with infrastructure."),
    ]
    bw, gap, x0 = 277, 14, 40
    for i, (t, b) in enumerate(cards):
        x = x0 + i * (bw + gap)
        panel(c, x, y, bw, 226)
        para(c, t, x + 16, y - 14, bw - 32, style("c9t", 14.5, WHITE, bold=True, leading=19))
        para(c, b, x + 16, y - 46, bw - 32, style("c9b", 12, BODY, leading=17.5))
    y -= 248
    para(c, "All components are open source (click is BSD-3-Clause; Harbor and pytest are open source) — zero licence cost at any scale.",
         40, y, W - 80, S_BODYB)

# ---------------------------------------------------------------- slide 10
def s10(c):
    base(c, 10, "Deliverables")
    y = heading(c, "Deliverables — and the evidence they pass")
    y -= 12
    bullets(c, [
        "<b>task-factory/factory.py</b> — spec registry + emitter + validator; <font face='Courier'>python3 factory.py all</font> regenerates and re-validates everything.",
        "<b>task-factory/tasks/</b> — the five generated Harbor packages (instruction, solution, tests, environment, task.toml).",
        "<b>task-factory/validation/</b> — SUMMARY.md, per-case pytest logs, HARBOR_CHECKS.md: the full replayable evidence trail.",
        "<b>README.md + TECHNICAL_EXPLANATION.md</b> — design decisions, the task swap, assumptions, and tool/model declarations.",
    ], 40, y, W - 80, style("d1", 12.5, BODY, leading=18), gap=8)
    y -= 196
    panel(c, 40, y, W - 80, 96, PANEL2)
    para(c, "<b>Validation results (measured, not estimated):</b> nop — feature tests fail, regressions pass on all 5 tasks (reward 0.0) · "
            "oracle — 1,821 tests pass, 0 failed (reward 1.0) · mutation — deliberate breaks caught by 8 / 4 / 5 / 6 / 1 feature-test "
            "failures · harbor lint — zero findings on all 5 packages.", 56, y - 10, W - 112, style("d2", 12.5, BODY, leading=18))
    y -= 112
    para(c, "Remaining step on a Docker-capable machine: <font face='Courier'>harbor run</font> with nop and oracle agents — the one check this VM could not execute.",
         40, y, W - 80, S_SMALL)

# ---------------------------------------------------------------- slide 11
def s11(c):
    c.setFillColor(BG); c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(ACCENT); c.rect(0, H - 5, W, 5, stroke=0, fill=1)
    c.setFillColor(ACCENT2); c.rect(0, 0, W, 5, stroke=0, fill=1)
    para(c, "Thank you", 0, H - 150, W, style("th", 54, WHITE, bold=True, leading=62, align=TA_CENTER))
    para(c, "TaskFactory — five validated Harbor task packages for pallets/click,<br/>"
           "generated by a factory and proven three ways: nop, oracle, mutation.",
         60, H - 216, W - 120, style("th2", 15, BODY, leading=22, align=TA_CENTER))
    para(c, "1,821 oracle tests pass · 0 regressions · 0 lint findings · fully re-runnable from one command",
         40, H - 300, W - 80, style("th3", 13, ACCENT, bold=True, leading=18, align=TA_CENTER))
    para(c, "Kamlesh Thakur (solo)  ·  Innodata AI Hackathon — Coding Task Factory<br/>"
           "Reference implementations and tests authored with Muse (Kai) assistance, as declared in the submission.",
         40, 120, W - 80, style("th4", 11.5, MUTED, leading=17, align=TA_CENTER))

def main():
    c = canvas.Canvas(OUT, pagesize=(W, H))
    for fn in (s1, s2, s3, s4, s5, s6, s7, s8, s9, s10, s11):
        fn(c); c.showPage()
    c.save()
    print("wrote", OUT)

if __name__ == "__main__":
    main()
