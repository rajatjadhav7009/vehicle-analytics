"""Background database writer, so the video never waits for the database."""
import queue
import threading
import time

import psycopg2

SQL = """INSERT INTO vehicle_events
         (run_id, vehicle_id, vehicle_type, color, direction, crossed_at)
         VALUES (%s, %s, %s, %s, %s, %s)
         ON CONFLICT (run_id, vehicle_id) DO NOTHING"""


class DbWriter(threading.Thread):
    def __init__(self, dsn):
        super().__init__(daemon=True)
        self.dsn = dsn
        self.q = queue.Queue(maxsize=10000)
        self.conn = None

    def put(self, row):
        try:
            self.q.put_nowait(row)
        except queue.Full:
            print("DB queue full, event dropped")

    def run(self):
        while True:
            row = self.q.get()
            while True:  # retry until saved
                try:
                    if self.conn is None or self.conn.closed:
                        self.conn = psycopg2.connect(self.dsn)
                        self.conn.autocommit = True
                    with self.conn.cursor() as cur:
                        cur.execute(SQL, row)
                    break
                except (psycopg2.OperationalError, psycopg2.InterfaceError) as e:
                    print("DB unavailable, retrying:", e)
                    self.conn = None
                    time.sleep(2)
                except psycopg2.Error as e:
                    print("Bad row skipped:", e)
                    break
            self.q.task_done()
