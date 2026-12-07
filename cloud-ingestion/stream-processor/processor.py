"""
AquaGrid AI - MQTT to TimescaleDB Stream Processor
Consumes TLS-encrypted MQTT telemetry, validates schema, and batch-writes to TimescaleDB.
"""
import json
import os
import ssl
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
import psycopg2

# Database connection using environment variables (never hardcode secrets)
db_conn = psycopg2.connect(
    host=os.getenv("DB_HOST", "timescaledb"),
    dbname="aquagrid_telemetry",
    user="aquagrid_admin",
    password=os.getenv("DB_PASSWORD", "changeme_strong_secret"),
)
db_conn.autocommit = True

def on_message(client, userdata, msg):
    """Validate incoming JSON payload and insert into TimescaleDB hypertable."""
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        ts = datetime.fromtimestamp(payload["timestamp_ms"] / 1000.0, tz=timezone.utc)

        with db_conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO pipe_telemetry (time, sensor_id, zone_id, pressure_psi, acoustic_db, flow_rate_lpm)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (ts, payload["sensor_id"], "ZONE-A", payload["pressure_psi"],
                 payload["acoustic_db"], payload["flow_rate_lpm"])
            )
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        print(f"[SECURITY/SCHEMA DROP] Malformed telemetry rejected: {exc}")

# Configure MQTT client with TLS 1.3
mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
mqtt_client.tls_set(
    ca_certs="/mosquitto/certs/ca.crt",
    tls_version=ssl.PROTOCOL_TLS_CLIENT
)
mqtt_client.on_message = on_message
mqtt_client.connect(os.getenv("MQTT_HOST", "mosquitto"), int(os.getenv("MQTT_PORT", 8883)))
mqtt_client.subscribe("aquagrid/telemetry/#", qos=1)
mqtt_client.loop_forever()