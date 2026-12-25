"""Gunicorn settings for the Vedic Astro API behind Nginx.

Loaded by deploy/systemd/vedicastro.service with ``-c``. Every request is a
short, CPU-bound calculation (under 10 ms, under 200 KB of JSON), so a few
synchronous workers are enough; Nginx buffers slow clients in front of them.

Request bodies contain birth details, so Gunicorn's access log stays off:
Nginx keeps the only access log, in a privacy-reduced format.
"""

import os

bind = f"127.0.0.1:{os.environ.get('BACKEND_PORT', '5051')}"
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
worker_class = "sync"
threads = 1

timeout = 30
graceful_timeout = 30
keepalive = 2
max_requests = 1000
max_requests_jitter = 100

limit_request_line = 4094
limit_request_fields = 50
limit_request_field_size = 8190

# Only the local Nginx may supply X-Forwarded-* headers.
forwarded_allow_ips = "127.0.0.1"

accesslog = None
errorlog = "-"
loglevel = "info"
capture_output = False

# Gunicorn 25+ opens a control socket under $HOME by default; the service
# user has no writable home, and nothing needs runtime control.
control_socket_disable = True

# Heartbeat files go to the unit's private /tmp.
worker_tmp_dir = "/tmp"
proc_name = "vedicastro-api"
