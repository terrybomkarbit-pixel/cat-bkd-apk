"""Blueprint materi: lesson kaya (TL;DR, tabel, trik, contoh) dari folder materi/*.json."""
import json
import re
from pathlib import Path

from flask import Blueprint, abort, render_template
from markupsafe import Markup, escape

BASE = Path(__file__).resolve().parent
MATERI_DIR = BASE / "materi"
BANK = BASE / "bank_soal" / "master_soal.json"

materi_bp = Blueprint("materi", __name__)


def _load_all():
    items = []
    if MATERI_DIR.is_dir():
        for f in sorted(MATERI_DIR.glob("*.json")):
            try:
                items.append(json.loads(f.read_text(encoding="utf-8")))
            except (OSError, json.JSONDecodeError):
                continue
    return items


def _bank_stat(cfg):
    """Hitung berapa soal bank yang memakai pola materi ini."""
    if not cfg:
        return None
    try:
        raw = json.loads(BANK.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    sub = [q for q in raw if q.get("subkategori") == cfg.get("subkategori")]
    pola = (cfg.get("pola") or "").lower()
    cocok = [q for q in sub if pola in (q.get("pertanyaan") or "").lower()]
    return {"cocok": len(cocok), "total": len(sub)}


@materi_bp.app_template_filter("hl")
def hl(text):
    """**teks** -> <mark>teks</mark> (aman dari HTML injection)."""
    safe = str(escape(text))
    return Markup(re.sub(r"\*\*(.+?)\*\*", r"<mark>\1</mark>", safe))


@materi_bp.app_context_processor
def inject_materi():
    return {"materi_list": _load_all()}


@materi_bp.route("/materi")
def materi_index():
    return render_template("materi_index.html", items=_load_all())


@materi_bp.route("/materi/<slug>")
def materi_detail(slug):
    item = next((m for m in _load_all() if m.get("slug") == slug), None)
    if not item:
        abort(404)
    return render_template("materi.html", m=item, stat=_bank_stat(item.get("bank")))
