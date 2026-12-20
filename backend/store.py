import json
import sqlite3
import time
import uuid
from contextlib import closing,contextmanager
from .settings import DATA

@contextmanager
def db():
    DATA.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DATA/"history.sqlite",timeout=10)) as con,con:
        con.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, kind TEXT, created REAL, body TEXT)")
        yield con

def save(kind,body):
    key=uuid.uuid4().hex
    with db() as con:
        con.execute("INSERT INTO records VALUES(?,?,?,?)",(key,kind,time.time(),json.dumps(body,allow_nan=False)))
    return key

def get(key):
    with db() as con: row=con.execute("SELECT kind,body FROM records WHERE id=?",(key,)).fetchone()
    if row is None: raise KeyError(key)
    return row[0],json.loads(row[1])

def history():
    with db() as con:
        rows=con.execute("SELECT id,kind,created,json_extract(body,'$.name'),json_extract(body,'$.mode'),json_extract(body,'$.score'),json_extract(body,'$.runtime') FROM records WHERE kind!='video' ORDER BY created DESC").fetchall()
    return [dict(zip(("id","kind","created","name","mode","score","runtime"),r)) for r in rows]
