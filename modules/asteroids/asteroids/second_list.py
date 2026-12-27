"""Every asteroid NASA/JPL puts in the patch in the middle of the night, to compare with SkyBoT.

    uv run python -m asteroids.second_list

It can take a few minutes: JPL works out each path again.
"""

import json
import urllib.parse
import urllib.request

ASK = {
    "sb-kind": "a", "mpc-code": "I41", "obs-time": "2458862.791921", "mag-required": "false",
    "fov-ra-center": "06-20-31.20", "fov-dec-center": "22-17-24.0", "fov-ra-hwidth": "0.15", "fov-dec-hwidth": "0.15",
    "two-pass": "true", "suppress-first-pass": "true",
}


def main() -> None:
    url = "https://ssd-api.jpl.nasa.gov/sb_ident.api?" + urllib.parse.urlencode(ASK)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python"}), timeout=500) as answer:
        found = json.load(answer)
    for row in [found["fields_second"], *found["data_second_pass"]]:
        print(" | ".join(row))


if __name__ == "__main__":
    main()
