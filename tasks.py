"""VerifiableBench task generator.

Every task is produced programmatically from a seeded RNG, and its
ground truth is computed by construction at generation time - no
hand-written answer keys, no LLM judge anywhere in the loop. Each
task carries a deterministic checker that takes the model's raw
reply text and returns a verdict dict:

    {"passed": bool, "canonical": str, "detail": str}

``canonical`` is the normalized extracted answer, used for the
self-consistency and cross-provider agreement metrics: two calls
agree iff their canonical answers are identical strings.

Task families:
  A  structured extraction - strict JSON, exact field equality
  B  arithmetic word problems - numeric answer within tolerance
  C  instruction following - programmatic format validators
  D  code completion - hidden unit tests executed in a subprocess

Stdlib only.
"""

from __future__ import annotations

import json
import random
import re
import subprocess
import sys
import tempfile
import textwrap

SEED = 20261206

# ---------------------------------------------------------------- A: extraction

_FIRST = ["Asha", "Ravi", "Meera", "Kiran", "Lena", "Omar", "Nina", "Tara",
          "Vikram", "Zoya", "Peter", "Ines", "Marco", "Sana", "Dmitri", "Aiko"]
_LAST = ["Sharma", "Patel", "Iyer", "Khan", "Novak", "Garcia", "Kim", "Ali",
         "Rossi", "Chen", "Muller", "Das"]
_CITIES = ["Pune", "Oslo", "Lima", "Cairo", "Perth", "Quito"]


def _gen_extraction(rng: random.Random, idx: int) -> dict:
    n = rng.randint(6, 9)
    records = []
    used = set()
    for _ in range(n):
        name = f"{rng.choice(_FIRST)} {rng.choice(_LAST)}"
        if name in used:
            name = f"{name} {rng.choice('ABC')}"
        used.add(name)
        records.append({
            "name": name,
            "age": rng.randint(19, 64),
            "city": rng.choice(_CITIES),
            "score": rng.randint(40, 99),
        })
    kind = idx % 4
    if kind == 0:
        city = rng.choice(_CITIES)
        keep = [r for r in records if r["city"] == city]
        cond = f"whose city is {city}"
    elif kind == 1:
        age = rng.choice([25, 30, 35, 40])
        keep = [r for r in records if r["age"] >= age]
        cond = f"whose age is at least {age}"
    elif kind == 2:
        score = rng.choice([60, 70, 80])
        keep = [r for r in records if r["score"] > score]
        cond = f"whose score is greater than {score}"
    else:
        city = rng.choice(_CITIES)
        age = rng.choice([25, 30, 35])
        keep = [r for r in records if r["city"] == city and r["age"] >= age]
        cond = f"whose city is {city} and whose age is at least {age}"
    lines = "\n".join(
        f"- {r['name']}, age {r['age']}, city {r['city']}, score {r['score']}"
        for r in records)
    prompt = (
        "Here are records about people:\n"
        f"{lines}\n\n"
        f"Return a JSON array containing one object for each person {cond}. "
        "Each object must have exactly these keys: \"name\", \"age\", \"city\", "
        "\"score\", with the values copied exactly from the records above. "
        "Keep the objects in the same order as the records. "
        "Reply with only the JSON array, no other text."
    )
    truth = keep

    def check(reply: str) -> dict:
        m = re.search(r"\[.*\]", reply, re.DOTALL)
        if not m:
            return {"passed": False, "canonical": "PARSE_FAIL",
                    "detail": "no JSON array found"}
        try:
            got = json.loads(m.group(0))
        except json.JSONDecodeError as exc:
            return {"passed": False, "canonical": "PARSE_FAIL",
                    "detail": f"JSON parse error: {exc}"}
        canon = json.dumps(got, sort_keys=True)
        ok = got == truth
        return {"passed": ok, "canonical": canon,
                "detail": "exact match" if ok else
                          f"expected {len(truth)} objects, got "
                          f"{len(got) if isinstance(got, list) else 'non-list'}"}

    return {"id": f"A{idx + 1}", "family": "extraction", "prompt": prompt,
            "checker": check, "ground_truth": json.dumps(truth)}


# ---------------------------------------------------------------- B: arithmetic

def _extract_number(reply: str):
    m = re.search(r"ANSWER:\s*\$?(-?[\d,]*\.?\d+)", reply)
    if m:
        return float(m.group(1).replace(",", ""))
    nums = re.findall(r"-?[\d,]*\.?\d+", reply)
    if nums:
        return float(nums[-1].replace(",", ""))
    return None


def _num_task(idx: int, prompt_body: str, answer: float, tol: float) -> dict:
    prompt = (prompt_body +
              "\nShow brief working if you like, but end your reply with a "
              "line of the form: ANSWER: <number>")

    def check(reply: str) -> dict:
        got = _extract_number(reply)
        if got is None:
            return {"passed": False, "canonical": "NO_NUMBER",
                    "detail": "no number extracted"}
        ok = abs(got - answer) <= tol
        return {"passed": ok, "canonical": repr(got),
                "detail": f"expected {answer} (tol {tol}), got {got}"}

    return {"id": f"B{idx + 1}", "family": "arithmetic", "prompt": prompt,
            "checker": check, "ground_truth": repr(answer)}


def _gen_arithmetic(rng: random.Random, idx: int) -> dict:
    kind = idx % 4
    if kind == 0:
        a, b, c, d = (rng.randint(8, 30), rng.randint(6, 24),
                      rng.randint(2, 7), rng.randint(15, 90))
        ans = a * b - c * b + d
        return _num_task(idx,
                         f"A warehouse holds {a} crates with {b} items in "
                         f"each crate. {c} full crates are shipped out, and "
                         f"then {d} loose items arrive. How many items are "
                         f"in the warehouse now?", float(ans), 0.001)
    if kind == 1:
        p = rng.choice([80, 120, 150, 200, 240, 300])
        disc = rng.choice([10, 15, 20, 25, 30])
        tax = rng.choice([5, 8, 10, 12])
        ans = round(p * (1 - disc / 100) * (1 + tax / 100), 2)
        return _num_task(idx,
                         f"A jacket is priced at ${p}. It is discounted by "
                         f"{disc}%, and then a sales tax of {tax}% is applied "
                         f"to the discounted price. What is the final price "
                         f"in dollars?", ans, 0.02)
    if kind == 2:
        speed = rng.choice([45, 55, 60, 75, 80, 90])
        hours = rng.choice([2.5, 3, 3.5, 4, 4.5])
        extra = rng.choice([15, 25, 40, 60])
        ans = speed * hours + extra
        return _num_task(idx,
                         f"A train travels at a constant {speed} km/h for "
                         f"{hours} hours, then a bus covers a further {extra} "
                         f"km on the same route. What is the total distance "
                         f"covered in km?", float(ans), 0.001)
    nums = [rng.randint(4, 60) for _ in range(5)]
    k = rng.choice([2, 3, 4])
    ans = (sum(nums) / len(nums)) * k
    return _num_task(idx,
                     f"The numbers are {', '.join(map(str, nums))}. "
                     f"Compute their average, then multiply the average "
                     f"by {k}. What is the result?", float(ans), 0.02)


# ------------------------------------------------------- C: instruction following

def _c_task(idx: int, prompt: str, validators) -> dict:
    def check(reply: str) -> dict:
        fails = [name for name, fn in validators if not fn(reply)]
        return {"passed": not fails,
                "canonical": reply.strip(),
                "detail": "all validators pass" if not fails else
                          "failed: " + ", ".join(fails)}

    return {"id": f"C{idx + 1}", "family": "instruction", "prompt": prompt,
            "checker": check, "ground_truth": "programmatic validators"}


def _gen_instruction(rng: random.Random, idx: int) -> dict:
    kind = idx % 4
    if kind == 0:
        word = rng.choice(["benchmark", "receipt", "verifier", "dataset"])
        validators = [
            ("exactly 3 lines",
             lambda r: len([ln for ln in r.strip().splitlines() if ln.strip()]) == 3),
            ("every line starts with '- '",
             lambda r: all(ln.startswith("- ")
                           for ln in r.strip().splitlines() if ln.strip())),
            (f"word '{word}' appears exactly once",
             lambda r: len(re.findall(rf"\b{word}\b", r.lower())) == 1),
            ("no line over 12 words",
             lambda r: all(len(ln.split()) <= 12
                           for ln in r.strip().splitlines() if ln.strip())),
        ]
        return _c_task(idx,
                       f"Write exactly 3 bullet lines about model evaluation. "
                       f"Every line must start with '- '. The word '{word}' "
                       f"must appear exactly once in your whole reply. No line "
                       f"may contain more than 12 words. Reply with only the "
                       f"3 bullet lines.", validators)
    if kind == 1:
        validators = [
            ("entire reply is lowercase",
             lambda r: r.strip() == r.strip().lower()),
            ("exactly 2 sentences",
             lambda r: len([s for s in re.split(r"[.!?]", r.strip()) if s.strip()]) == 2),
            ("contains the word 'engine'",
             lambda r: bool(re.search(r"\bengine\b", r))),
            ("second sentence ends with the word 'today'",
             lambda r: r.strip().rstrip(".!?").strip().endswith("today")),
        ]
        return _c_task(idx,
                       "Write exactly two sentences about evaluation tools. "
                       "Use only lowercase letters (no capital letters at all). "
                       "One of the sentences must contain the word 'engine'. "
                       "The second sentence must end with the word 'today' "
                       "(a final period after it is allowed).", validators)
    if kind == 2:
        validators = [
            ("exactly 5 comma-separated items",
             lambda r: len(r.strip().split(",")) == 5),
            ("items in alphabetical order",
             lambda r: [i.strip().lower() for i in r.strip().split(",")] ==
                       sorted(i.strip().lower() for i in r.strip().split(","))),
            ("every item is a single lowercase word",
             lambda r: all(re.fullmatch(r"[a-z]+", i.strip())
                           for i in r.strip().split(","))),
            ("no item repeated",
             lambda r: len({i.strip().lower() for i in r.strip().split(",")}) == 5),
        ]
        return _c_task(idx,
                       "Reply with a single line listing exactly 5 fruits, "
                       "separated by commas, in alphabetical order. Each fruit "
                       "must be a single lowercase word and no fruit may be "
                       "repeated. Reply with only the list.", validators)
    validators = [
        ("reply starts with 'RESULT:'",
         lambda r: r.strip().startswith("RESULT:")),
        ("reply ends with 'END'",
         lambda r: r.strip().endswith("END")),
        ("contains exactly one number",
         lambda r: len(re.findall(r"\d+", r)) == 1),
        ("total length at most 200 characters",
         lambda r: len(r.strip()) <= 200),
    ]
    return _c_task(idx,
                   "Summarize in one short statement how many of the 12 "
                   "checks passed, assuming all of them did. Your reply must "
                   "start with 'RESULT:' and end with the word 'END'. It must "
                   "contain exactly one number and be at most 200 characters "
                   "long.", validators)


# ---------------------------------------------------------------------- D: code

_CODE_TASKS = [
    {
        "sig": "def count_upper(s):",
        "spec": "Return the number of uppercase letters in the string s.",
        "tests": [
            ('assert count_upper("Hello World") == 2',),
            ('assert count_upper("abc") == 0',),
            ('assert count_upper("") == 0',),
            ('assert count_upper("ABCdefG") == 4',),
        ],
    },
    {
        "sig": "def second_largest(nums):",
        "spec": ("Return the second largest DISTINCT value in the list of "
                 "numbers nums. You may assume at least two distinct values."),
        "tests": [
            ('assert second_largest([1, 5, 3, 5, 2]) == 3',),
            ('assert second_largest([10, 10, 9]) == 9',),
            ('assert second_largest([-5, -1, -3]) == -3',),
            ('assert second_largest([7, 7, 7, 2, 7]) == 2',),
        ],
    },
    {
        "sig": "def is_palindrome_word(w):",
        "spec": ("Return True if the string w reads the same forwards and "
                 "backwards when only its letters are considered and case "
                 "is ignored; otherwise return False."),
        "tests": [
            ('assert is_palindrome_word("Racecar") is True',),
            ('assert is_palindrome_word("hello") is False',),
            ('assert is_palindrome_word("A man") is False',),
            ('assert is_palindrome_word("Noon!") is True',),
            ('assert is_palindrome_word("Was it a car") is False',),
        ],
    },
    {
        "sig": "def merge_counts(a, b):",
        "spec": ("a and b are dicts mapping strings to integer counts. "
                 "Return a NEW dict with the counts summed for keys present "
                 "in either dict. Do not modify the inputs."),
        "tests": [
            ('assert merge_counts({"x": 1, "y": 2}, {"y": 3, "z": 5}) == '
             '{"x": 1, "y": 5, "z": 5}',),
            ('assert merge_counts({}, {"a": 4}) == {"a": 4}',),
            ('assert merge_counts({"a": 1}, {}) == {"a": 1}',),
            ('_a = {"k": 2}; merge_counts(_a, {"k": 1}); '
             'assert _a == {"k": 2}',),
        ],
    },
]


def _gen_code(rng: random.Random, idx: int) -> dict:
    spec = _CODE_TASKS[idx % 4]
    prompt = (
        f"Write a Python function with this exact signature:\n\n"
        f"    {spec['sig']}\n\n"
        f"Specification: {spec['spec']}\n\n"
        "Reply with only the function definition inside a single "
        "```python code block. No explanation, no example calls."
    )
    test_src = "\n".join(t[0] for t in spec["tests"])

    def check(reply: str) -> dict:
        m = re.search(r"```(?:python)?\s*\n(.*?)```", reply, re.DOTALL)
        code = m.group(1) if m else reply
        runner = code.rstrip() + "\n\n" + test_src + "\nprint('ALL_TESTS_PASSED')\n"
        try:
            with tempfile.NamedTemporaryFile(
                    "w", suffix=".py", delete=False) as fh:
                fh.write(runner)
                path = fh.name
            proc = subprocess.run([sys.executable, path],
                                  capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired:
            return {"passed": False, "canonical": "TIMEOUT",
                    "detail": "execution timed out after 10s"}
        except Exception as exc:  # defensive: checker itself must not crash
            return {"passed": False, "canonical": "CHECKER_ERROR",
                    "detail": f"checker error: {exc}"}
        ok = proc.returncode == 0 and "ALL_TESTS_PASSED" in proc.stdout
        detail = "all hidden tests pass" if ok else (
            (proc.stderr.strip().splitlines() or ["nonzero exit"])[-1][:200])
        canon = "\n".join(ln.rstrip() for ln in code.strip().splitlines()
                          if ln.strip())
        return {"passed": ok, "canonical": canon, "detail": detail}

    return {"id": f"D{idx + 1}", "family": "code", "prompt": prompt,
            "checker": check, "ground_truth": "hidden unit tests"}


# ------------------------------------------------------------------ task assembly

_GENERATORS = [_gen_extraction, _gen_arithmetic, _gen_instruction, _gen_code]


def generate_tasks(per_family: int = 4) -> list[dict]:
    """Generate ``per_family`` tasks per family (16 by default)."""
    rng = random.Random(SEED)
    tasks: list[dict] = []
    for gen in _GENERATORS:
        for i in range(per_family):
            tasks.append(gen(rng, i))
    return tasks


if __name__ == "__main__":
    for t in generate_tasks():
        print(f"== {t['id']} [{t['family']}] truth: {t['ground_truth'][:80]}")
        print(textwrap.shorten(t["prompt"].replace("\n", " "), 300))
