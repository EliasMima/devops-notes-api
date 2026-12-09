import os
import time

from flask import Flask, jsonify, render_template, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

try:
    import psycopg
    from psycopg.rows import dict_row
except ModuleNotFoundError:
    class _PsycopgFallbackError(Exception):
        pass

    class _PsycopgFallbackOperationalError(_PsycopgFallbackError):
        pass

    class _PsycopgFallback:
        Error = _PsycopgFallbackError
        OperationalError = _PsycopgFallbackOperationalError

        @staticmethod
        def connect(*_args, **_kwargs):
            raise RuntimeError("psycopg is not installed")

    psycopg = _PsycopgFallback()
    dict_row = None

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "route", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "route", "status"],
)
ERROR_COUNT = Counter(
    "http_errors_total",
    "Total HTTP 4xx and 5xx responses",
    ["method", "route", "status"],
)


def get_connection(database_url):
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
        request.started_at = time.perf_counter()

    @app.after_request
    def record_request_metrics(response):
        route = request.url_rule.rule if request.url_rule else "unknown"
        status = str(response.status_code)
        REQUEST_COUNT.labels(request.method, route, status).inc()
        REQUEST_LATENCY.labels(request.method, route, status).observe(
            time.perf_counter() - request.started_at
        )
        if response.status_code >= 400:
            ERROR_COUNT.labels(request.method, route, status).inc()
        return response

    @app.errorhandler(psycopg.Error)
    def handle_database_error(_error):
        # Hiding driver details prevents credentials or host data reaching clients.
        return jsonify(error="database unavailable"), 503

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        try:
            with get_connection(app.config["DATABASE_URL"]) as connection:
                connection.execute("SELECT 1")
        except (psycopg.Error, RuntimeError):
            return jsonify(status="unhealthy", database="unavailable"), 503
        return jsonify(status="healthy", database="connected"), 200

    @app.get("/notes")
    def list_notes():
        with get_connection(app.config["DATABASE_URL"]) as connection:
            notes = connection.execute(
                "SELECT id, content, created_at FROM notes "
                "ORDER BY created_at DESC, id DESC"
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

        with get_connection(app.config["DATABASE_URL"]) as connection:
            note = connection.execute(
                "INSERT INTO notes (content) VALUES (%s) "
                "RETURNING id, content, created_at",
                (content.strip(),),
            ).fetchone()
        return jsonify(note=note), 201

    @app.get("/metrics")
    def metrics():
        return app.response_class(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

    return app


app = create_app()
