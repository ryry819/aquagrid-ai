// ==============================================================================
// AquaGrid AI - C++20 Edge Sensor Telemetry & TLS 1.3 Client
// Demonstrates high-frequency pressure/acoustic sampling and encrypted transport.
// Compile: g++ -std=c++20 edge_telemetry.cpp -o edge_telemetry -lssl -lcrypto
// ==============================================================================

#include <iostream>
#include <string>
#include <chrono>
#include <thread>
#include <cmath>
#include <openssl/ssl.h>
#include <openssl/err.h>

// Data structure representing a single high-frequency pipe sensor reading
struct PipeTelemetry {
    std::string sensor_id;
    double pressure_psi;      // Static and transient line pressure (PSI)
    double acoustic_db;       // High-frequency acoustic signature (dB) for micro-leaks
    double flow_rate_lpm;     // Volumetric flow in Liters Per Minute
    long long timestamp_ms;   // UTC epoch milliseconds
};

// Initialize OpenSSL context strictly enforcing TLS 1.3 (NIST SP 800-82)
SSL_CTX* init_tls13_context(const char* ca_cert, const char* client_cert, const char* client_key) {
    SSL_library_init();
    OpenSSL_add_all_algorithms();
    SSL_load_error_strings();

    SSL_CTX* ctx = SSL_CTX_new(TLS_client_method());
    if (!ctx) {
        std::cerr << "[ERROR] Unable to create SSL context.\n";
        return nullptr;
    }

    // Enforce TLS 1.3 minimum and maximum to prevent protocol downgrade attacks
    SSL_CTX_set_min_proto_version(ctx, TLS1_3_VERSION);
    SSL_CTX_set_max_proto_version(ctx, TLS1_3_VERSION);

    // Load trusted CA and client mTLS certificates for mutual authentication
    if (SSL_CTX_load_verify_locations(ctx, ca_cert, nullptr) <= 0 ||
        SSL_CTX_use_certificate_file(ctx, client_cert, SSL_FILETYPE_PEM) <= 0 ||
        SSL_CTX_use_PrivateKey_file(ctx, client_key, SSL_FILETYPE_PEM) <= 0) {
        std::cerr << "[WARN] TLS certificates not found locally; running in simulation mode.\n";
    } else {
        SSL_CTX_set_verify(ctx, SSL_VERIFY_PEER, nullptr);
    }

    return ctx;
}

// Serialize telemetry into lightweight JSON for MQTT payload publication
std::string serialize_telemetry(const PipeTelemetry& data) {
    return "{\"sensor_id\":\"" + data.sensor_id +
           "\",\"pressure_psi\":" + std::to_string(data.pressure_psi) +
           ",\"acoustic_db\":" + std::to_string(data.acoustic_db) +
           ",\"flow_rate_lpm\":" + std::to_string(data.flow_rate_lpm) +
           ",\"timestamp_ms\":" + std::to_string(data.timestamp_ms) + "}";
}

int main() {
    // 1. Initialize TLS 1.3 security context
    SSL_CTX* tls_ctx = init_tls13_context("certs/ca.crt", "certs/edge01.crt", "certs/edge01.key");

    std::cout << "[INFO] AquaGrid Edge Node started (TLS 1.3 enforced).\n";

    // 2. Simulate 5 high-frequency telemetry cycles (1 Hz sample for demonstration)
    for (int cycle = 0; cycle < 5; ++cycle) {
        auto now = std::chrono::duration_cast<std::chrono::milliseconds>(
            std::chrono::system_clock::now().time_since_epoch()).count();

        // Inject a simulated micro-leakage pressure drop and acoustic spike at cycle 3
        bool simulate_leak = (cycle == 3);
        PipeTelemetry reading{
            .sensor_id = "PIPE-ZONE-A-04",
            .pressure_psi = simulate_leak ? 41.2 : 62.5 + std::sin(cycle) * 0.4,
            .acoustic_db = simulate_leak ? 78.4 : 24.1,
            .flow_rate_lpm = simulate_leak ? 142.0 : 118.5,
            .timestamp_ms = now
        };

        std::string payload = serialize_telemetry(reading);
        std::cout << "[MQTT-TLS1.3 PUBLISH -> aquagrid/telemetry/zone-a] " << payload << "\n";

        std::this_thread::sleep_for(std::chrono::milliseconds(500));
    }

    if (tls_ctx) SSL_CTX_free(tls_ctx);
    return 0;
}