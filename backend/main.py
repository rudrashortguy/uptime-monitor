import sqlite3, datetime, requests
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from apscheduler.schedulers.background import BackgroundScheduler

app = FastAPI()
DB = Path("uptime.db")
scheduler = BackgroundScheduler()

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("CREATE TABLE IF NOT EXISTS urls (id INTEGER PRIMARY KEY, name TEXT, url TEXT UNIQUE, interval INTEGER DEFAULT 300)")
    conn.execute("CREATE TABLE IF NOT EXISTS pings (id INTEGER PRIMARY KEY, url_id INTEGER, status INTEGER, latency REAL, checked_at TEXT)")
    conn.commit(); conn.close()

init_db()

class UrlCreate(BaseModel):
    name: str
    url: str
    interval: int = 300

def ping_url(url_id: int, url: str):
    try:
        start = datetime.datetime.now()
        r = requests.get(url, timeout=10)
        latency = (datetime.datetime.now() - start).total_seconds() * 1000
        status = r.status_code
    except Exception:
        status, latency = 0, 0
    conn = sqlite3.connect(DB)
    conn.execute("INSERT INTO pings (url_id, status, latency, checked_at) VALUES (?, ?, ?, ?)",
                 (url_id, status, latency, datetime.datetime.utcnow().isoformat()))
    conn.commit(); conn.close()

def check_all():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, url FROM urls").fetchall()
    conn.close()
    for url_id, url in rows:
        ping_url(url_id, url)

scheduler.add_job(check_all, "interval", minutes=5)
scheduler.start()

@app.post("/api/urls")
def create_url(body: UrlCreate):
    conn = sqlite3.connect(DB)
    try:
        cur = conn.execute("INSERT INTO urls (name, url, interval) VALUES (?, ?, ?)",
                           (body.name, body.url, body.interval))
        conn.commit(); uid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(400, "URL already exists")
    finally:
        conn.close()
    ping_url(uid, body.url)
    return {"id": uid, "name": body.name, "url": body.url}

@app.get("/api/urls")
def list_urls():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id, name, url, interval FROM urls").fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "url": r[2], "interval": r[3]} for r in rows]

@app.get("/api/status")
def get_status():
    conn = sqlite3.connect(DB)
    urls = conn.execute("SELECT id, name, url FROM urls").fetchall()
    result = []
    for uid, name, url in urls:
        row = conn.execute("SELECT status, latency, checked_at FROM pings WHERE url_id=? ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        total = conn.execute("SELECT COUNT(*), SUM(CASE WHEN status BETWEEN 200 AND 399 THEN 1 ELSE 0 END) FROM pings WHERE url_id=?", (uid,)).fetchone()
        uptime = round(total[1] / total[0] * 100, 1) if total[0] else 0
        result.append({
            "id": uid, "name": name, "url": url,
            "last_status": row[0] if row else None,
            "last_latency_ms": round(row[1], 1) if row else None,
            "last_checked": row[2] if row else None,
            "uptime_pct": uptime
        })
    conn.close()
    return result

@app.get("/api/history/{url_id}")
def get_history(url_id: int):
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT status, latency, checked_at FROM pings WHERE url_id=? ORDER BY id DESC LIMIT 100", (url_id,)).fetchall()
    conn.close()
    return [{"status": r[0], "latency_ms": round(r[1], 1), "checked_at": r[2]} for r in rows]

@app.delete("/api/urls/{url_id}")
def delete_url(url_id: int):
    conn = sqlite3.connect(DB)
    conn.execute("DELETE FROM pings WHERE url_id=?", (url_id,))
    conn.execute("DELETE FROM urls WHERE id=?", (url_id,))
    conn.commit(); conn.close()
    return {"ok": True}
