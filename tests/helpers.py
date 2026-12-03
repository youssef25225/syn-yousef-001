import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BRIEF = ROOT / "brief" / "sample_brief.json"

def load_module(name, relpath):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def load_brief():
    return json.loads(BRIEF.read_text(encoding="utf-8"))

LENGTH_RATIO_BOUNDS = (0.95, 1.05)

def fold(s):
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[ً-ْٰـ]", "", s)

def norm(s):
    return re.sub(r"\s+", " ", fold(s)).strip()

def exact_contains(fact, text):
    return fact in text

def canon(s):
    return re.sub(r"[^\w0-9.,]", "", fold(s))

def is_date(fact):
    return re.fullmatch(r"\d{1,2} \S+ \d{4}", fact) is not None

def txt_contains(fact, text):
    return norm(fact) in norm(text)

def pdf_contains(fact, text):
    if is_date(fact):
        return canon(fact) in canon(text)
    return norm(fact) in norm(text)
