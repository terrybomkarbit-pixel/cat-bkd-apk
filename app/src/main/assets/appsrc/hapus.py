from flask import redirect, url_for
from database import get_db

def register(app):
    @app.route("/history/delete/<int:session_id>", methods=["POST"])
    def delete_history(session_id):
        conn = get_db()
        conn.execute("""
            DELETE FROM session_questions
            WHERE session_id=? AND session_id IN
            (SELECT id FROM sessions WHERE status='finished')
        """, (session_id,))
        conn.execute(
            "DELETE FROM sessions WHERE id=? AND status='finished'",
            (session_id,))
        conn.commit()
        conn.close()
        return redirect(url_for("history"))

    @app.route("/history/delete-all", methods=["POST"])
    def delete_all_history():
        conn = get_db()
        conn.execute("""
            DELETE FROM session_questions WHERE session_id IN
            (SELECT id FROM sessions WHERE status='finished')
        """)
        conn.execute("DELETE FROM sessions WHERE status='finished'")
        conn.commit()
        conn.close()
        return redirect(url_for("history"))
