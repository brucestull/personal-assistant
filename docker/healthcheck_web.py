"""Healthy when /health-check/ answers "ok". The image has no curl."""

import sys
import urllib.request

with urllib.request.urlopen("http://localhost:8000/health-check/", timeout=4) as reply:
    sys.exit(0 if reply.read() == b"ok" else 1)
