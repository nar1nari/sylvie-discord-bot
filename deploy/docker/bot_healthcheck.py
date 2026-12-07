from __future__ import annotations

import os
import urllib.request

token = os.getenv("INTERNAL_TOKEN", "")
request = urllib.request.Request(
    "http://127.0.0.1:8081/internal/health",
    headers={"X-Internal-Token": token},
)

with urllib.request.urlopen(request, timeout=3) as response:
    response.read()
