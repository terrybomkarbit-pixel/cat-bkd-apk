"""Menjalankan Flask CAT BKD di dalam aplikasi Android (dipanggil dari MainActivity)."""
import os
import sys
import threading

_started = False


def start(app_dir, db_path, port=5000):
    global _started
    if _started:
        return port
    os.environ["CAT_DB_PATH"] = db_path
    os.chdir(app_dir)
    if app_dir not in sys.path:
        sys.path.insert(0, app_dir)

    from werkzeug.serving import make_server
    import database
    import app as webapp

    database.init_db()
    server = make_server("127.0.0.1", port, webapp.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    _started = True
    return port
