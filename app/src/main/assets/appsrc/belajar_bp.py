"""Blueprint Kelas TPA: modul -> bab -> sub-lesson, progres disimpan di browser."""
import json
import re
from pathlib import Path

from flask import Blueprint, abort, render_template
from markupsafe import Markup, escape

BASE = Path(__file__).resolve().parent
MODUL_DIR = BASE / "modul"
KONTEN_DIR = MODUL_DIR / "konten"

belajar_bp = Blueprint("belajar", __name__)


@belajar_bp.app_template_filter("hl")
def hl(text):
    safe = str(escape(text))
    return Markup(re.sub(r"\*\*(.+?)\*\*", r"<mark>\1</mark>", safe))


def _read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _konten_path(mid, slug):
    return KONTEN_DIR / mid / f"{slug}.json"


def _decorate(md):
    """Tambahkan penanda 'ready', daftar slug berurutan, dan total."""
    flat = []
    for bab in md.get("bab", []):
        for s in bab.get("subs", []):
            s["ready"] = _konten_path(md["id"], s["slug"]).is_file()
            s["bab_no"] = bab["no"]
            flat.append(s)
        bab["slugs"] = [s["slug"] for s in bab.get("subs", [])]
    md["flat"] = flat
    md["slugs"] = [s["slug"] for s in flat]
    md["total"] = len(flat)
    md["ready"] = sum(1 for s in flat if s["ready"])
    return md


def _all_moduls():
    items = []
    if MODUL_DIR.is_dir():
        for f in sorted(MODUL_DIR.glob("*.json")):
            md = _read(f)
            if md and md.get("id"):
                items.append(_decorate(md))
    items.sort(key=lambda m: m.get("no", 99))
    return items


def _get_modul(mid):
    return next((m for m in _all_moduls() if m["id"] == mid), None)


@belajar_bp.route("/belajar")
def belajar_index():
    return render_template("belajar_index.html", moduls=_all_moduls())


@belajar_bp.route("/belajar/<mid>")
def belajar_modul(mid):
    md = _get_modul(mid)
    if not md:
        abort(404)
    return render_template("belajar_modul.html", md=md)


@belajar_bp.route("/belajar/<mid>/<slug>")
def belajar_lesson(mid, slug):
    md = _get_modul(mid)
    if not md:
        abort(404)
    flat = md["flat"]
    idx = next((i for i, s in enumerate(flat) if s["slug"] == slug), None)
    if idx is None:
        abort(404)
    cur = flat[idx]
    konten = _read(_konten_path(mid, slug)) if cur["ready"] else None
    bab = next(b for b in md["bab"] if b["no"] == cur["bab_no"])
    return render_template(
        "belajar_lesson.html",
        md=md,
        cur=cur,
        bab=bab,
        m=konten,
        pos=idx + 1,
        prev=flat[idx - 1] if idx > 0 else None,
        nxt=flat[idx + 1] if idx + 1 < len(flat) else None,
    )
