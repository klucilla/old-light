"""The only part of the week that talks to Claude, in batches, at half the price. It runs on GitHub, on main, in the environment ai-check. The rule is in docs/rhythm.md.

    python ask.py probe        asks for the list of batches, which costs nothing, to see that the entry works

It has no permission to write in the repository. What it was told goes to a file, and another step, which cannot talk to Claude, reads it.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "check"))
import check  # noqa: E402


def probe(client) -> str:
    seen = client.messages.batches.list(limit=1)
    return f"the entry works, and the account shows {'a batch' if seen.data else 'no batch yet'}"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("probe",))
    p.parse_args()
    try:
        print(probe(check.connect()))
    except Exception as e:  # noqa: BLE001 - only the kind of error goes to the log
        print(f"::error::{type(e).__name__} {getattr(e, 'status_code', '') or ''}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
