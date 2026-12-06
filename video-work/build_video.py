#!/usr/bin/env python3
import os, textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
OUT_DIR = os.path.expanduser("~/workspace/innodata-submission/video-work/frames")
os.makedirs(OUT_DIR, exist_ok=True)

BG = (11, 18, 32)
BG2 = (15, 23, 42)
WHITE = (248, 250, 252)
MUTED = (148, 163, 184)
GREEN = (34, 197, 94)
GREEN_L = (74, 222, 128)
BLUE = (56, 189, 248)
AMBER = (251, 191, 36)
RED = (248, 113, 113)
CARD = (30, 41, 59)
TERM_BG = (2, 6, 23)

SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONOB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def f(path, size): return ImageFont.truetype(path, size)

def wrap(draw, text, font, maxw):
    words = text.split()
    lines, cur = [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w_
    if cur: lines.append(cur)
    return lines

def centered(draw, text, y, font, color=WHITE, maxw=1100, lh=None):
    lines = wrap(draw, text, font, maxw)
    if lh is None:
        lh = int(font.size * 1.35)
    for i, ln in enumerate(lines):
        tw = draw.textlength(ln, font=font)
        draw.text(((W-tw)/2, y + i*lh), ln, font=font, fill=color)
    return y + len(lines)*lh

def base(accent=GREEN):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0,0,W,8], fill=accent)
    d.rectangle([0,H-8,W,H], fill=accent)
    return img, d

frame_idx = 0
def emit(img, seconds):
    global frame_idx
    n = int(round(seconds*FPS))
    for _ in range(n):
        img.save(os.path.join(OUT_DIR, f"frame_{frame_idx:05d}.jpg"), quality=88)
        frame_idx += 1

# ---------- 1 TITLE ----------
img, d = base(GREEN)
centered(d, "TaskFactory", 150, f(SANSB, 76), WHITE)
centered(d, "a Coding Task Factory", 250, f(SANSB, 44), GREEN_L)
centered(d, "for pallets/click", 315, f(SANSB, 44), WHITE)
d.line([(440,410),(840,410)], fill=BLUE, width=3)
centered(d, "Innodata AI Hackathon  •  Kamlesh Thakur", 445, f(SANS, 28), MUTED)
centered(d, "5 Harbor-format tasks  •  Generated, validated, leak-proof", 500, f(SANS, 24), MUTED)
centered(d, "click 8.5.1  •  cf19179e8e2fd54c601378cec9e0d21bb12b6fb1", 565, f(MONO, 20), BLUE)
emit(img, 7)

# ---------- 2 PROBLEM ----------
img, d = base(BLUE)
centered(d, "The problem", 55, f(SANSB, 48), WHITE)
bullets = [
    ("Benchmarks need tasks that are:", None),
    ("NOVEL", "— the feature must not already exist upstream"),
    ("SOLVABLE", "— a correct solution must exist and pass"),
    ("LEAK-PROOF", "— no solution hidden in the prompt"),
    ("Handcrafting tasks one by one doesn't scale.", None),
    ("And unvalidated tasks silently reward broken code.", None),
]
y = 145
for bold, rest in bullets:
    if rest is None:
        # full line
        if "Handcrafting" in bold or "unvalidated" in bold:
            y += 18
            centered(d, bold, y, f(SANSB, 30), AMBER if "Handcrafting" in bold else WHITE, maxw=1050)
            y += 48
        else:
            centered(d, bold, y, f(SANS, 30), MUTED)
            y += 52
    else:
        txt = f"•  {bold}  {rest}"
        centered(d, txt, y, f(SANS, 29), WHITE, maxw=1080)
        y += 58
centered(d, "So don't handcraft tasks. Build a factory that generates — and proves — them.", y+10, f(SANSB, 27), GREEN_L, maxw=1050)
emit(img, 14)

# ---------- 3 TERMINAL ----------
# Real captured output
term_raw = [
    ("$ ls tasks/", "cmd"),
    ("choice-prefix-matching", "out"),
    ("command-aliases", "out"),
    ("duration-type", "out"),
    ("json-schema-export", "out"),
    ("toml-config-defaults", "out"),
    ("", "out"),
    ("$ ls tasks/command-aliases/", "cmd"),
    ("environment  instruction.md  solution  task.toml  tests", "out"),
    ("", "out"),
    ("$ python3 factory.py validate", "cmd"),
    ("command-aliases: nop(feature_failed=13, regression_failed=0) oracle(feature=13p/0f, regression=177p/0f) mutation(feature_failed=8) -> PASS", "pass"),
    ("duration-type: nop(feature_failed=27, regression_failed=0) oracle(feature=27p/0f, regression=68p/0f) mutation(feature_failed=4) -> PASS", "pass"),
    ("choice-prefix-matching: nop(feature_failed=10, regression_failed=0) oracle(feature=10p/0f, regression=744p/0f) mutation(feature_failed=5) -> PASS", "pass"),
    ("toml-config-defaults: nop(feature_failed=11, regression_failed=0) oracle(feature=11p/0f, regression=722p/0f) mutation(feature_failed=6) -> PASS", "pass"),
    ("json-schema-export: nop(feature_failed=2, regression_failed=0) oracle(feature=10p/0f, regression=39p/0f) mutation(feature_failed=1) -> PASS", "pass"),
    ("", "out"),
    ("wrote /home/hatch/workspace/innodata-submission/task-factory/validation/SUMMARY.md", "out"),
    ("", "out"),
    ("$ harbor lint tasks/command-aliases", "cmd"),
    ("(no output — zero findings, exit 0)", "out"),
    ("", "out"),
    ("$ cat validation/SUMMARY.md", "cmd"),
    ("| command-aliases        | 13 failed / 177 passed | 190 passed, 0 failed | 8 failed | PASS |", "out"),
    ("| duration-type          | 27 failed / 68 passed  |  95 passed, 0 failed | 4 failed | PASS |", "out"),
    ("| choice-prefix-matching | 10 failed / 744 passed | 754 passed, 0 failed | 5 failed | PASS |", "out"),
    ("| toml-config-defaults   | 11 failed / 722 passed | 733 passed, 0 failed | 6 failed | PASS |", "out"),
    ("| json-schema-export     |  2 failed / 39 passed  |  49 passed, 0 failed | 1 failed | PASS |", "out"),
]

# Pre-wrap long lines for mono font 17
mono_f = f(MONO, 17)
mono_b = f(MONOB, 17)
# wrap width: terminal inner width 1140, char width approx
wrapped = []  # list of (text, style)
tmp_img = Image.new("RGB",(W,H),BG)
tmp_d = ImageDraw.Draw(tmp_img)
for text, style in term_raw:
    if len(text) <= 92:
        wrapped.append((text, style))
    else:
        # wrap by character width using textwrap with width 92
        parts = textwrap.wrap(text, width=92, subsequent_indent="    ", break_long_words=False, break_on_hyphens=False)
        for p in parts:
            wrapped.append((p, style))

def terminal_frame(visible_lines):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # window
    d.rounded_rectangle([40,35,W-40,H-35], radius=14, fill=TERM_BG, outline=(51,65,85), width=2)
    d.rounded_rectangle([40,35,W-40,85], radius=14, fill=(30,41,59))
    d.rectangle([40,60,W-40,85], fill=(30,41,59))
    for i, col in enumerate([(248,113,113),(251,191,36),(34,197,94)]):
        d.ellipse([65+i*28,52,81+i*28,68], fill=col)
    title = "task-factory — python3 factory.py validate  (real run)"
    tw = d.textlength(title, font=f(SANS,18))
    d.text(((W-tw)/2, 50), title, font=f(SANS,18), fill=MUTED)
    y = 105
    lh = 24
    for text, style in visible_lines:
        if style == "cmd":
            d.text((65, y), text, font=mono_b, fill=GREEN_L)
        elif style == "pass":
            # PASS in green, rest white-ish
            if text.strip().endswith("PASS") or "PASS" in text:
                d.text((65, y), text, font=mono_f, fill=(226,232,240))
            else:
                d.text((65, y), text, font=mono_f, fill=(226,232,240))
        else:
            d.text((65, y), text, font=mono_f, fill=(203,213,225))
        y += lh
    # cursor
    if visible_lines:
        last_y = 105 + (len(visible_lines)-1)*lh
        # cursor after last line approx
        d.rectangle([65, last_y+22, 77, last_y+24], fill=GREEN_L)
    return img

# Animate: reveal one wrapped line every ~0.9s, scroll window of 24 lines
max_visible = 24
# build reveal sequence
total_term_seconds = 55
steps = len(wrapped)
# frames per step
# emit initial empty 1s
emit(terminal_frame([]), 1)
for i in range(1, steps+1):
    vis = wrapped[max(0,i-max_visible):i]
    # duration per line: longer for validate command section
    emit(terminal_frame(vis), 1.55)
# hold final
emit(terminal_frame(wrapped[-max_visible:]), 4)

# ---------- 4 THE 5 TASKS ----------
img, d = base(GREEN)
centered(d, "Five generated tasks — all absent upstream", 45, f(SANSB, 40), WHITE)
centered(d, "Each verified by grep against click 8.5.1 before it was admitted", 100, f(SANS, 23), MUTED)
tasks = [
    ("1  command-aliases", "Aliases for Group commands — dispatch, help & completion"),
    ("2  duration-type", 'click.Duration — parses "1h30m" into timedelta'),
    ("3  choice-prefix-matching", "Opt-in unambiguous prefix matching for Choice"),
    ("4  toml-config-defaults", "click.toml_config_option — defaults from a TOML section"),
    ("5  json-schema-export", "click.to_json_schema — CLI structure to JSON Schema"),
]
y = 165
for name, desc in tasks:
    d.rounded_rectangle([70, y, W-70, y+82], radius=10, fill=CARD)
    d.text((95, y+10), name, font=f(MONOB, 26), fill=GREEN_L)
    d.text((95, y+45), desc, font=f(SANS, 22), fill=WHITE)
    y += 98
centered(d, "Every package: instruction.md  •  solution/  •  tests/  •  environment/  •  task.toml", y+5, f(MONO, 20), BLUE)
emit(img, 24)

# ---------- 5 VALIDATION ----------
img, d = base(AMBER)
centered(d, "Validation — all 5 tasks pass all 3 checks", 50, f(SANSB, 42), WHITE)
rows = [
    ("NOP  —  no solution applied", "Reward 0.0", "Feature tests FAIL, regressions PASS", RED),
    ("ORACLE  —  reference solution", "Reward 1.0", "1,821 tests pass, 0 failed", GREEN_L),
    ("MUTATION  —  deliberate break", "Caught every time", "8 / 4 / 5 / 6 / 1 feature failures", AMBER),
    ("HARBOR LINT  —  Harbor 0.25.0", "Zero findings", "All five packages, static check clean", BLUE),
]
y = 150
for title, big, desc, col in rows:
    d.rounded_rectangle([70, y, W-70, y+105], radius=12, fill=CARD)
    d.text((95, y+12), title, font=f(SANSB, 24), fill=WHITE)
    d.text((95, y+52), desc, font=f(SANS, 22), fill=MUTED)
    # big on right
    tw = d.textlength(big, font=f(SANSB, 28))
    d.text((W-95-tw, y+35), big, font=f(SANSB, 28), fill=col)
    y += 122
centered(d, "71 feature tests  •  2,251 regression test IDs  •  nop / oracle / mutation matrix", y+8, f(SANS, 22), MUTED)
emit(img, 30)

# ---------- 6 CLOSING ----------
img, d = base(GREEN)
centered(d, "Generated, not handcrafted.", 180, f(SANSB, 52), WHITE)
centered(d, "The factory is the product.", 260, f(SANSB, 52), GREEN_L)
d.line([(440,360),(840,360)], fill=BLUE, width=3)
centered(d, "Add a spec + assets — the factory emits and proves the next task.", 395, f(SANS, 26), MUTED, maxw=1000)
centered(d, "github.com/Kamu2000/innodata-task-factory", 480, f(MONOB, 30), BLUE)
centered(d, "Kamlesh Thakur  •  Innodata AI Hackathon", 545, f(SANS, 24), MUTED)
emit(img, 14)

print(f"frames={frame_idx} duration={frame_idx/FPS:.1f}s")
