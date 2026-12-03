import os

import psycopg
from flask import Flask, current_app, jsonify, render_template_string, request
from psycopg.rows import dict_row
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
)
ERROR_COUNT = Counter(
    "http_errors_total",
    "Total HTTP responses with 4xx or 5xx status codes",
    ["method", "endpoint", "status"],
)


def get_connection():
    """Open a PostgreSQL connection using the configured environment value."""
    database_url = current_app.config.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(database_url, row_factory=dict_row)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(DATABASE_URL=os.environ.get("DATABASE_URL"))
    if test_config:
        app.config.update(test_config)

    @app.before_request
    def start_request_timer():
        import time

        request.started_at = time.perf_counter()

    @app.after_request
    def record_request_metrics(response):
        import time

        endpoint = request.endpoint or "unknown"
        method = request.method
        status = str(response.status_code)
        REQUEST_COUNT.labels(method, endpoint, status).inc()
        REQUEST_LATENCY.labels(method, endpoint).observe(
            time.perf_counter() - request.started_at
        )
        if response.status_code >= 400:
            ERROR_COUNT.labels(method, endpoint, status).inc()
        return response

    @app.errorhandler(psycopg.Error)
    def handle_database_error(_error):
        # Return a generic response so driver details and connection data are not exposed.
        return jsonify(error="database unavailable"), 503

    @app.get("/")
    def index():
        return render_template_string(
            "<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<title>Notes API</title><body><h1>Notes API</h1>"
            "<p>Service is running.</p></body></html>"
        )

    @app.get("/health")
    def health():
        try:
            with get_connection() as connection:
                connection.execute("SELECT 1")
        except (psycopg.Error, RuntimeError):
            return jsonify(status="unhealthy", database="unavailable"), 503
        return jsonify(status="healthy", database="connected"), 200

    @app.get("/notes")
    def list_notes():
        with get_connection() as connection:
            notes = connection.execute(
                "SELECT id, content, created_at FROM notes ORDER BY created_at DESC, id DESC"
            ).fetchall()
        return jsonify(notes=notes), 200

    @app.post("/notes")
    def create_note():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(error="request body must be a JSON object"), 400

        content = payload.get("content")
        if not isinstance(content, str) or not content.strip():
            return jsonify(error="content must be a non-empty string"), 400

        with get_connection() as connection:
            note = connection.execute(
                "INSERT INTO notes (content) VALUES (%s) "
                "RETURNING id, content, created_at",
                (content.strip(),),
            ).fetchone()
        return jsonify(note=note), 201

    @app.get("/metrics")
    def metrics():
        return current_app.response_class(
            generate_latest(), mimetype=CONTENT_TYPE_LATEST
        )

    return app


app = create_app()
