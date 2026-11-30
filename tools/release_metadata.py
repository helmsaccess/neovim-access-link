"""Validate release notes and changelog scope against published GitHub releases."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import buildVars
from tools import distribution_build

ROOT = Path(__file__).resolve().parents[1]


def release_notes(version: str) -> Path:
    return ROOT / ".github" / "release-notes" / f"{version}.md"


def verify_previous_release(pages: list[list[dict]], candidate: str, expected: str | None) -> None:
    """Count published prereleases and compare GitHub publication dates."""
    published = [
        release for page in pages for release in page
        if not release["draft"] and release["published_at"]
    ]
    if any(release["tag_name"] == candidate for release in published):
        raise ValueError(f"{candidate} has already been published on GitHub")
    newest = max(published, key=lambda release: (release["published_at"], release["id"]), default=None)
    actual = newest["tag_name"] if newest else None
    if actual != expected:
        raise ValueError(f"Changelogs expect previous GitHub release {expected}, but found {actual}")


def main() -> int:
    try:
        if buildVars.development_build is not None:
            raise ValueError("GitHub release metadata requires development_build = None")
        version = buildVars.release_version()
        channel = buildVars.release_channel
        if channel not in {"stable", "beta", "dev"}:
            raise ValueError(f"Unsupported release channel: {channel}")

        previous_en = buildVars.previous_changelog_version("en")
        previous_de = buildVars.previous_changelog_version("de")
        if previous_en != previous_de:
            raise ValueError("The English and German changelogs disagree on the previous release")
        for language in ("en", "de"):
            buildVars.manifest_changelog(language)
        verify_previous_release(json.load(sys.stdin), f"v{version}", f"v{previous_en}" if previous_en else None)

        body = release_notes(version).read_text(encoding="utf-8").strip()
        title = buildVars.addon_info["summary"]
        if not body.startswith(f"# {title} {version}\n"):
            raise ValueError(f"Release notes heading does not match {version}")
        if previous_en and f"[Changes since {previous_en}]" not in body:
            raise ValueError(f"Release notes must link to the changes since {previous_en}")

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        download = f"{buildVars.addon_info['url']}/releases/download/v{version}"
        for asset in sorted(distribution_build.expected_artifact_names()):
            if f"]({download}/{asset})" not in readme:
                raise ValueError(f"README is missing the direct download for {asset}")

        print(f"version={version}")
        previous_tag = f"v{previous_en}" if previous_en else ""
        print(f"previous_tag={previous_tag}")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Release metadata validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
