from flask import Flask, render_template, request, redirect, url_for, jsonify
from database import get_db, init_db
from textclean import clean as clean_text
from datetime import datetime
import json
import random
import re
import time

app = Flask(__name__)
app.secret_key = "cat-cpns-local-secret"

# Selalu muat ulang template & file statis supaya tampilan tidak nyangkut versi lama
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.jinja_env.auto_reload = True

from materi_bp import materi_bp
app.register_blueprint(materi_bp)

from belajar_bp import belajar_bp
app.register_blueprint(belajar_bp)


app.jinja_env.filters["clean"] = clean_text


@app.after_request
def no_cache(resp):
    resp.headers["Cache-Control"] = "no-store"
    return resp

FULL_COUNTS = {"TWK": 30, "TIU": 35, "TKP": 45}
PASSING = {"TWK": 65, "TIU": 80, "TKP": 166}


def tkp_score_map(correct_answer, options):
    """Peta skor TKP {kunci: skor}. Utama: JSON di kolom correct_answer
    (mis. {"A":5,"B":3,...}); cadangan: field 'score' di tiap opsi."""
    try:
        data = json.loads(correct_answer)
        if isinstance(data, dict):
            return {str(k): int(v) for k, v in data.items()}
    except (TypeError, ValueError):
        pass
    return {o["key"]: int(o.get("score", 0)) for o in options}

def get_available():
    conn = get_db()
    result = {}
    for cat in ["TWK", "TIU", "TKP"]:
        result[cat] = conn.execute(
            "SELECT COUNT(*) FROM questions WHERE category=?",
            (cat,)
        ).fetchone()[0]
    conn.close()
    return result

@app.route("/")
def index():
    available = get_available()
    conn = get_db()
    total = conn.execute(
        "SELECT COUNT(*) FROM questions"
    ).fetchone()[0]
    history_count = conn.execute(
        "SELECT COUNT(*) FROM sessions WHERE status='finished'"
    ).fetchone()[0]
    conn.close()

    return render_template(
        "index.html",
        available=available,
        total=total,
        history_count=history_count,
        full_ready=all(
            available[c] >= FULL_COUNTS[c] for c in FULL_COUNTS
        )
    )



def load_learning_modules():
    """Bangun modul dari topik dan pembahasan bank soal yang sudah tersedia."""
    source = app.root_path + "/bank_soal/master_soal.json"
    try:
        with open(source, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, json.JSONDecodeError):
        raw = []

    grouped = {}
    descriptions = {
        "TWK": "Wawasan kebangsaan, Pancasila, konstitusi, dan persatuan Indonesia.",
        "TIU": "Kemampuan verbal, numerik, logika, analitis, dan figural.",
        "TKP": "Sikap kerja, pelayanan, integritas, dan karakteristik pribadi."
    }
    for item in raw:
        category = (item.get("kategori") or "").upper()
        topic = (item.get("subkategori") or "Materi umum").strip()
        if category not in ("TWK", "TIU", "TKP"):
            continue
        key = (category, topic)
        grouped.setdefault(key, []).append({
            "question": item.get("pertanyaan", ""),
            "explanation": item.get("pembahasan", ""),
            "options": item.get("opsi") or {},
            "answer": item.get("kunci", ""),
            "difficulty": item.get("kesulitan", "")
        })

    modules = []
    for (category, topic), lessons in grouped.items():
        modules.append({
            "category": category,
            "topic": topic,
            "slug": re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-"),
            "description": descriptions.get(category, ""),
            "count": len(lessons),
            "lessons": lessons[:12]
        })
    order = {"TWK": 0, "TIU": 1, "TKP": 2}
    modules.sort(key=lambda m: (order.get(m["category"], 9), m["topic"]))
    return modules

@app.route("/modul")
def learning_modules():
    modules = load_learning_modules()
    return render_template("modules.html", modules=modules)

@app.route("/modul/<category>/<slug>")
def learning_detail(category, slug):
    modules = load_learning_modules()
    module = next((m for m in modules
                   if m["category"] == category.upper() and m["slug"] == slug), None)
    if not module:
        return "Modul belajar tidak ditemukan.", 404
    return render_template("lesson.html", module=module)

@app.route("/start", methods=["POST"])
def start():
    mode = request.form.get("mode", "campuran")
    conn = get_db()

    available = get_available()
    total_available = sum(available.values())

    if mode == "full":
        selected = []

        for cat, amount in FULL_COUNTS.items():
            rows = conn.execute(
                "SELECT id FROM questions WHERE category=?",
                (cat,)
            ).fetchall()

            if len(rows) < amount:
                conn.close()
                return (
                    f"Bank soal {cat} belum cukup. "
                    f"Butuh {amount}, tersedia {len(rows)}."
                ), 400

            selected.extend(random.sample(rows, amount))

        duration = 6000
        mode_name = "SKD Penuh"

    elif mode == "custom":
        try:
            amount = int(request.form.get("question_count", "10"))
        except (TypeError, ValueError):
            conn.close()
            return "Jumlah soal harus berupa angka.", 400

        if amount < 1 or amount > 500:
            conn.close()
            return "Jumlah soal harus antara 1 sampai 500.", 400

        if amount > total_available:
            conn.close()
            return (
                f"Soal belum mencukupi. Kamu meminta {amount}, "
                f"sedangkan tersedia {total_available} soal."
            ), 400

        rows = conn.execute(
            "SELECT id FROM questions"
        ).fetchall()

        selected = random.sample(rows, amount)
        duration = max(300, amount * 60)
        mode_name = f"Mode Bebas - {amount} Soal"

    else:
        if mode in ["TWK", "TIU", "TKP"]:
            rows = conn.execute(
                "SELECT id FROM questions WHERE category=?",
                (mode,)
            ).fetchall()
            mode_name = "Latihan " + mode
        else:
            rows = conn.execute(
                "SELECT id FROM questions"
            ).fetchall()
            mode_name = "Latihan Campuran"

        if not rows:
            conn.close()
            return "Belum ada soal dalam bank soal.", 400

        selected = list(rows)
        random.shuffle(selected)
        selected = selected[:110]
        duration = 1800

    random.shuffle(selected)

    cursor = conn.execute(
        "INSERT INTO sessions (mode, status) VALUES (?, 'ongoing')",
        (mode_name,)
    )
    session_id = cursor.lastrowid

    for order, row in enumerate(selected, start=1):
        conn.execute("""
            INSERT INTO session_questions
            (session_id, question_id, question_order)
            VALUES (?, ?, ?)
        """, (session_id, row["id"], order))

    conn.commit()
    conn.close()

    return redirect(url_for("exam", session_id=session_id))


@app.route("/exam/<int:session_id>")
def exam(session_id):
    conn = get_db()

    session = conn.execute(
        "SELECT * FROM sessions WHERE id=? AND status='ongoing'",
        (session_id,)
    ).fetchone()

    if not session:
        conn.close()
        return "Sesi ujian tidak ditemukan atau sudah selesai.", 404

    rows = conn.execute("""
        SELECT sq.id AS answer_id, sq.selected_answer,
               sq.is_doubtful, sq.question_order, q.*
        FROM session_questions sq
        JOIN questions q ON q.id=sq.question_id
        WHERE sq.session_id=?
        ORDER BY sq.question_order
    """, (session_id,)).fetchall()

    conn.close()

    questions = []
    for row in rows:
        item = dict(row)
        item["options"] = json.loads(item["options"])
        questions.append(item)

    if session["mode"] == "SKD Penuh":
        duration = 6000
    elif session["mode"].startswith("Mode Bebas - "):
        amount = int(session["mode"].split("-")[-1].strip().split()[0])
        duration = max(300, amount * 60)
    else:
        duration = 1800
    started = datetime.strptime(
        session["started_at"], "%Y-%m-%d %H:%M:%S"
    )
    elapsed = max(0, int((datetime.utcnow() - started).total_seconds()))
    remaining = max(0, duration - elapsed)

    return render_template(
        "exam.html",
        session=session,
        questions=questions,
        duration=remaining
    )

@app.route("/answer/<int:session_id>", methods=["POST"])
def save_answer(session_id):
    data = request.get_json(silent=True) or {}
    answer_id = data.get("answer_id")
    selected = data.get("selected")

    if not answer_id:
        return jsonify({"ok": False}), 400

    conn = get_db()

    result = conn.execute("""
        UPDATE session_questions
        SET selected_answer=?
        WHERE id=? AND session_id=?
    """, (selected, answer_id, session_id))

    conn.commit()
    conn.close()

    return jsonify({"ok": result.rowcount == 1})


@app.route("/doubt/<int:session_id>", methods=["POST"])
def toggle_doubt(session_id):
    data = request.get_json(silent=True) or {}
    answer_id = data.get("answer_id")
    doubtful = 1 if data.get("doubtful") else 0

    if not answer_id:
        return jsonify({"ok": False}), 400

    conn = get_db()
    result = conn.execute("""
        UPDATE session_questions
        SET is_doubtful=?
        WHERE id=? AND session_id=?
    """, (doubtful, answer_id, session_id))

    conn.commit()
    conn.close()

    return jsonify({"ok": result.rowcount == 1})

@app.route("/finish/<int:session_id>", methods=["POST"])
def finish(session_id):
    conn = get_db()

    session = conn.execute(
        "SELECT * FROM sessions WHERE id=? AND status='ongoing'",
        (session_id,)
    ).fetchone()

    if not session:
        conn.close()
        return redirect(url_for("index"))

    rows = conn.execute("""
        SELECT sq.id, sq.selected_answer,
               q.category, q.correct_answer, q.options
        FROM session_questions sq
        JOIN questions q ON q.id=sq.question_id
        WHERE sq.session_id=?
    """, (session_id,)).fetchall()

    scores = {"TWK": 0, "TIU": 0, "TKP": 0}

    for row in rows:
        score = 0
        selected = row["selected_answer"]

        if selected:
            if row["category"] in ["TWK", "TIU"]:
                if selected == row["correct_answer"]:
                    score = 5
            elif row["category"] == "TKP":
                options = json.loads(row["options"])
                score = tkp_score_map(
                    row["correct_answer"], options
                ).get(selected, 0)

        scores[row["category"]] += score

        conn.execute(
            "UPDATE session_questions SET score=? WHERE id=?",
            (score, row["id"])
        )

    started = datetime.strptime(
        session["started_at"], "%Y-%m-%d %H:%M:%S"
    )
    elapsed = max(0, int((datetime.utcnow() - started).total_seconds()))

    total = sum(scores.values())

    conn.execute("""
        UPDATE sessions
        SET finished_at=CURRENT_TIMESTAMP,
            duration_seconds=?,
            twk_score=?,
            tiu_score=?,
            tkp_score=?,
            total_score=?,
            status='finished'
        WHERE id=?
    """, (
        elapsed,
        scores["TWK"],
        scores["TIU"],
        scores["TKP"],
        total,
        session_id
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("result", session_id=session_id))

@app.route("/result/<int:session_id>")
def result(session_id):
    conn = get_db()

    session = conn.execute(
        "SELECT * FROM sessions WHERE id=? AND status='finished'",
        (session_id,)
    ).fetchone()

    if not session:
        conn.close()
        return "Hasil ujian belum tersedia.", 404

    rows = conn.execute("""
        SELECT q.*, sq.selected_answer, sq.score,
               sq.question_order
        FROM session_questions sq
        JOIN questions q ON q.id=sq.question_id
        WHERE sq.session_id=?
        ORDER BY sq.question_order
    """, (session_id,)).fetchall()

    conn.close()

    questions = []
    for row in rows:
        item = dict(row)
        item["options"] = json.loads(item["options"])
        if item["category"] == "TKP":
            smap = tkp_score_map(item["correct_answer"], item["options"])
            item["best_key"] = max(smap, key=smap.get) if smap else ""
            for option in item["options"]:
                option["score"] = smap.get(option["key"], 0)
        else:
            item["best_key"] = item["correct_answer"]
        questions.append(item)

    passed = (
        session["twk_score"] >= PASSING["TWK"]
        and session["tiu_score"] >= PASSING["TIU"]
        and session["tkp_score"] >= PASSING["TKP"]
    )

    is_full = session["mode"] == "SKD Penuh"

    return render_template(
        "result.html",
        session=session,
        questions=questions,
        passed=passed,
        is_full=is_full,
        passing=PASSING
    )

@app.route("/history")
def history():
    conn = get_db()
    sessions = conn.execute("""
        SELECT * FROM sessions
        WHERE status='finished'
        ORDER BY id DESC
    """).fetchall()
    conn.close()

    return render_template("history.html", sessions=sessions)

@app.route("/history/<int:session_id>")
def history_detail(session_id):
    return redirect(url_for("result", session_id=session_id))



from hapus import register
register(app)

if __name__ == "__main__":
    init_db()
    print("CAT CPNS SIMULATOR BERJALAN")
    print("Buka Chrome: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
