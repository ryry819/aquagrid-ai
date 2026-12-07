-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Core high-frequency sensor telemetry table
CREATE TABLE pipe_telemetry (
    time          TIMESTAMPTZ      NOT NULL,
    sensor_id     TEXT             NOT NULL,
    zone_id       TEXT             NOT NULL,
    pressure_psi  DOUBLE PRECISION NOT NULL,
    acoustic_db   DOUBLE PRECISION NOT NULL,
    flow_rate_lpm DOUBLE PRECISION NOT NULL
);

-- Convert standard table into a time-partitioned TimescaleDB Hypertable
SELECT create_hypertable('pipe_telemetry', 'time');

-- Index for rapid per-sensor anomaly window queries
CREATE INDEX idx_sensor_time ON pipe_telemetry (sensor_id, time DESC);

-- Automated maintenance tickets table linked to ML predictions
CREATE TABLE maintenance_tickets (
    ticket_id     SERIAL PRIMARY KEY,
    sensor_id     TEXT NOT NULL,
    severity      TEXT CHECK (severity IN ('LOW', 'MEDIUM', 'CRITICAL')),
    anomaly_score DOUBLE PRECISION NOT NULL,
    status        TEXT DEFAULT 'OPEN',
    created_at    TIMESTAMPTZ DEFAULT NOW()
);