"""Build the local image; derive its tag from the authoritative dependency pins."""

import hashlib
from pathlib import Path
import re
import subprocess
import sys


def tag():
    version = re.search(
        r"^FROM traefik:v([\d.]+)", Path("Dockerfile").read_text(), re.M
    )[1]
    dependencies = Path("go.mod").read_bytes() + Path("go.sum").read_bytes()
    digest = hashlib.sha256(dependencies).hexdigest()[:12]
    return f"{version}-plugins-{digest}"


if __name__ == "__main__":
    if sys.argv[1:] == ["tag"]:
        print(tag())
    else:
        subprocess.run(
            ["docker", "build", "--tag", f"flais-traefik:{tag()}", "."], check=True
        )
