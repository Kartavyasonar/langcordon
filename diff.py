import json
import sys
from pathlib import Path
from typing import Any


def compare(old: int, new: int) -> dict[str, Any]:
    if any(type(x) is not int or not 0 <= x <= 10000 for x in (old, new)):
        return {"result": "unknown"}
    if new == old:
        return {"result": "equivalent"}
    return {
        "result": "expansion" if new > old else "restriction",
        "witness_cents": min(old, new) + 1,
        "paused": "invalidate on revision",
    }


if __name__ == "__main__":
    try:
        result = compare(*(json.loads(Path(p).read_text()) for p in sys.argv[1:]))
    except (ValueError, OSError, TypeError):
        result = {"result": "unknown"}
    print(json.dumps(result))
    sys.exit(
        {"equivalent": 0, "restriction": 0, "expansion": 1}.get(result["result"], 2)
    )
