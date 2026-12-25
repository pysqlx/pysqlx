"""Download the pinned files which the scripts of this directory install."""

import hashlib
import subprocess
from pathlib import Path


def download(url: str, sha256: str, path: Path) -> None:
    """Download a file, and stop unless it is the expected one.

    :param url: the address of the file
    :param sha256: the SHA-256 hash which the file must have
    :param path: where to write the file
    """
    print(f"+ download {url}", flush=True)
    subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", str(path), url], check=True)

    digest = hashlib.sha256(path.read_bytes()).hexdigest()

    if digest != sha256:
        path.unlink()
        raise SystemExit(f"{url} has the hash {digest}, not {sha256}")
