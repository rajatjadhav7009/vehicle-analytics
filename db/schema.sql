-- One row = one vehicle crossing the line.
CREATE TABLE IF NOT EXISTS vehicle_events (
    id           BIGSERIAL PRIMARY KEY,
    run_id       UUID        NOT NULL,          -- tracker IDs restart at each launch
    vehicle_id   BIGINT      NOT NULL,          -- ID given by the tracker
    vehicle_type TEXT        NOT NULL,
    color        TEXT        NOT NULL,
    direction    TEXT        NOT NULL CHECK (direction IN ('up', 'down')),
    crossed_at   TIMESTAMPTZ NOT NULL,
    UNIQUE (run_id, vehicle_id)                 -- never count a vehicle twice
);
CREATE INDEX IF NOT EXISTS idx_events_time ON vehicle_events (crossed_at DESC);
