"""Local append-only debate log. Only an explicit download produces JSONL."""
import json
import os
import sqlite3
from contextlib import contextmanager

from debate import MAX_ROUNDS, WR


@contextmanager
def database(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder/'history.sqlite'
    os.close(os.open(path, os.O_CREAT | os.O_APPEND | os.O_WRONLY, 0o600))
    db = sqlite3.connect(path)
    try:
        with db:
            db.execute('''CREATE TABLE IF NOT EXISTS events (
                seq INTEGER PRIMARY KEY, run TEXT NOT NULL, body TEXT NOT NULL
            )''')
            db.execute('CREATE INDEX IF NOT EXISTS by_run ON events(run, seq)')
            yield db
    finally:
        db.close()


def append(folder, run, event):
    with database(folder) as db:
        db.execute('INSERT INTO events(run,body) VALUES (?,?)',
                   (run, json.dumps(event, ensure_ascii=False)))


def history(folder, run):
    with database(folder) as db:
        return [json.loads(row[0]) for row in db.execute(
            'SELECT body FROM events WHERE run=? ORDER BY seq', (run,))]


def export(folder, run):
    with database(folder) as db:
        return ''.join(row[0]+'\n' for row in db.execute(
            'SELECT body FROM events WHERE run=? ORDER BY seq', (run,))).encode()


def finished(folder):
    if not (folder/'history.sqlite').is_file():
        return []
    with database(folder) as db:
        rows = db.execute("""
            WITH bounds AS (
                SELECT run, min(seq) AS first, max(seq) AS last FROM events GROUP BY run
            )
            SELECT b.run, json_extract(first.body, '$.text'),
              (SELECT json_extract(body, '$.round') FROM events
               WHERE run=b.run AND json_extract(body, '$.kind')='turn'
                 AND json_extract(body, '$.speaker')=?
               ORDER BY seq DESC LIMIT 1) AS completed
            FROM bounds b
            JOIN events first ON first.seq=b.first
            JOIN events last ON last.seq=b.last
            WHERE json_extract(last.body, '$.kind')='status'
              AND json_extract(last.body, '$.status')='Finished'
            ORDER BY b.last DESC
        """, (WR,))
        return [dict(id=run, completed=n, title=brief.splitlines()[0][:72])
                for run, brief, n in rows if n and n < MAX_ROUNDS]


def fork(folder, parent, child, completed, total):
    with database(folder) as db:
        db.execute('''INSERT INTO events(run,body)
                      SELECT ?,body FROM events WHERE run=? ORDER BY seq''', (child, parent))
        for event in (dict(kind='extended', parent=parent, completed=completed, total=total),
                      dict(kind='status', status='Paused')):
            db.execute('INSERT INTO events(run,body) VALUES (?,?)', (child, json.dumps(event)))
