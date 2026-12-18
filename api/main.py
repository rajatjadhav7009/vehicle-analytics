"""Small read-only API: a browser cannot talk to PostgreSQL directly."""
import os
from contextlib import contextmanager

import psycopg2
from psycopg2.extras import RealDictCursor
from fastapi import FastAPI, Query

app = FastAPI()


@contextmanager
def cursor():
    conn = psycopg2.connect(os.environ["DB_DSN"], cursor_factory=RealDictCursor)
    try:
        with conn.cursor() as cur:
            yield cur
    finally:
        conn.close()


@app.get("/api/summary")
def summary():
    with cursor() as cur:
        cur.execute("SELECT color, COUNT(*) AS count FROM vehicle_events "
                    "GROUP BY color ORDER BY count DESC")
        colors = cur.fetchall()
        cur.execute("SELECT date_trunc('minute', crossed_at) AS minute, COUNT(*) AS count "
                    "FROM vehicle_events WHERE crossed_at > now() - interval '30 minutes' "
                    "GROUP BY minute ORDER BY minute")
        history = cur.fetchall()
    return {"total": sum(c["count"] for c in colors), "colors": colors, "history": history}


@app.get("/api/events")
def events(limit: int = Query(20, ge=1, le=200)):
    with cursor() as cur:
        cur.execute("SELECT id, vehicle_id, vehicle_type, color, direction, crossed_at "
                    "FROM vehicle_events ORDER BY crossed_at DESC, id DESC LIMIT %s", (limit,))
        return cur.fetchall()
