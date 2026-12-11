"""Isolate bounded document parsing from the HTTP process."""

import json
import sys

from backend.documents import LIMIT, extract

if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        memory_limit = 512 * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (memory_limit, memory_limit))
        resource.setrlimit(resource.RLIMIT_CPU, (20, 20))
    try:
        result = extract(
            "statement" + sys.argv[1], sys.stdin.buffer.read(LIMIT + 1), sys.argv[2] == "1"
        )
        sys.stdout.write(json.dumps(result, allow_nan=False))
    except Exception:
        sys.exit(1)
