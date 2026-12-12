"""Verify a fresh checkout of the current commit with Windows CRLF conversion on."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    repo = Path(__file__).resolve().parents[2]
    with TemporaryDirectory(prefix="emberwall-checkout-") as temp:
        site = Path(temp) / "site"
        # Set the clone's own config before Git writes the first working tree.
        subprocess.run(
            ["git", "clone", "--no-hardlinks", "--config", "core.autocrlf=true",
             str(repo), str(site)],
            check=True,
        )
        # The verifier excludes the manifest itself from its inventory.
        manifest = subprocess.check_output(["git", "show", "HEAD:_site-manifest.json"], cwd=site)
        if (site / "_site-manifest.json").read_bytes() != manifest:
            raise SystemExit("Checkout changed the committed manifest bytes")
        subprocess.run(
            [sys.executable, ".github/scripts/verify-committed-site.py", "."],
            cwd=site,
            check=True,
        )


if __name__ == "__main__":
    main()
