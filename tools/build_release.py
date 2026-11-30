"""Build the two release assets from Linux, without publishing them."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
	sys.path.insert(0, str(ROOT))

from tools import distribution_build  # noqa: E402


def _find_bash() -> Path:
	bash = shutil.which("bash")
	if not bash:
		raise RuntimeError("bash is required for the Linux release build")
	return Path(bash)


def build(*, tag: str | None = None, check: bool = False) -> tuple[Path, ...]:
	if os.name != "posix":
		raise RuntimeError("release assets are built from the Linux release worktree")
	return distribution_build.build_distributions(
		ROOT,
		bash=_find_bash(),
		snapshot=lambda: distribution_build.release_source_snapshot(ROOT, tag=tag, check=check),
		prepare_pandoc=distribution_build.prepare_linux_pandoc,
		temporary_prefix="linux-release-",
	)


def main() -> int:
	parser = argparse.ArgumentParser(description=__doc__)
	mode = parser.add_mutually_exclusive_group()
	mode.add_argument("--tag", help="Validate and build the checked-out annotated tag on GitHub main.")
	mode.add_argument("--check", action="store_true", help="Rehearse release packaging on a clean PR checkout.")
	args = parser.parse_args()
	try:
		build(tag=args.tag, check=args.check)
	except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
		print(f"Release build failed: {error}", file=sys.stderr)
		return 1
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
