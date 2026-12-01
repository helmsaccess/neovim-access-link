"""Stage and verify the two build assets in an unpublished GitHub release."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import buildVars
from tools import distribution_build, release_metadata


def _gh(*args: str) -> str:
    return subprocess.check_output(("gh", *args), encoding="utf-8").strip()


def _releases() -> list[list[dict]]:
    return json.loads(_gh("api", "--paginate", "--slurp", "repos/{owner}/{repo}/releases?per_page=100"))


def _upload_asset(release: dict, path: Path) -> None:
    endpoint = f"https://uploads.github.com/repos/{os.environ['GH_REPO']}/releases/{release['id']}/assets"
    if release["upload_url"] != endpoint + "{?name,label}":
        raise ValueError("GitHub returned an unexpected release asset upload URL")
    request = Request(
        f"{endpoint}?{urlencode({'name': path.name})}",
        data=path.read_bytes(),
        headers={"Accept": "application/vnd.github+json", "Content-Type": "application/zip"},
        method="POST",
    )
    request.add_unredirected_header("Authorization", f"Bearer {os.environ['GH_TOKEN']}")
    with urlopen(request, timeout=120) as response:
        if response.status != 201:
            raise ValueError(f"GitHub did not accept the draft asset: {path.name}")


def _verified_assets(release: dict, expected: dict[str, str]) -> set[str]:
    uploaded: set[str] = set()
    for asset in release["assets"]:
        name = asset["name"]
        if (
            name in uploaded
            or name not in expected
            or asset["digest"] != f"sha256:{expected[name]}"
            or asset["state"] != "uploaded"
        ):
            raise ValueError(f"Existing draft asset does not match the build: {name}")
        uploaded.add(name)
    return uploaded


def _check_draft(release: dict, *, tag: str, title: str, prerelease: bool, body: str) -> None:
    if (
        release["tag_name"] != tag
        or not release["draft"]
        or release["name"] != title
        or release["prerelease"] != prerelease
        or (release["body"] or "").replace("\r\n", "\n").strip() != body
    ):
        raise ValueError(f"The release draft for {tag} does not match the prepared title, channel or notes")


def stage_draft(directory: Path, *, tag: str, tag_object: str, previous_tag: str | None) -> str:
    version = buildVars.release_version()
    if buildVars.development_build is not None or tag != f"v{version}":
        raise ValueError("The tag does not match the release metadata")
    remote_tag = _gh("api", f"repos/{{owner}}/{{repo}}/git/ref/tags/{tag}", "--jq", ".object.sha")
    if not tag_object or remote_tag != tag_object:
        raise ValueError("The remote release tag differs from the tag used to build the packages")

    expected = {
        name: hashlib.sha256((directory / name).read_bytes()).hexdigest()
        for name in sorted(distribution_build.expected_artifact_names())
    }
    staged_checksums = (directory / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    if sorted(staged_checksums) != sorted(f"{digest}  {name}" for name, digest in expected.items()):
        raise ValueError("The candidate files do not match the recorded SHA-256 checksums")

    notes = directory / "notes.md"
    body = notes.read_text(encoding="utf-8").strip()
    if body != release_metadata.release_notes(version).read_text(encoding="utf-8").strip():
        raise ValueError("The staged release notes differ from the tagged source")
    title = f"{buildVars.addon_info['summary']} {version}"
    prerelease = buildVars.release_channel != "stable"

    pages = _releases()
    release_metadata.verify_previous_release(pages, tag, previous_tag)
    matches = [release for page in pages for release in page if release["tag_name"] == tag]
    release_path = "repos/{owner}/{repo}/releases"
    if len(matches) > 1:
        raise ValueError(f"Expected at most one GitHub draft for {tag}")
    if matches:
        release = json.loads(_gh("api", f"{release_path}/{matches[0]['id']}"))
    else:
        # A newly created draft may not appear in the repository release list yet.
        release = json.loads(_gh(
            "api", "--method", "POST", release_path, "-f", f"tag_name={tag}",
            "-F", "draft=true", "-F", f"prerelease={str(prerelease).lower()}",
            "-f", "make_latest=false", "-f", f"name={title}", "-f", f"body={body}",
        ))
    _check_draft(release, tag=tag, title=title, prerelease=prerelease, body=body)
    uploaded = _verified_assets(release, expected)
    for name in sorted(expected.keys() - uploaded):
        _upload_asset(release, directory / name)

    release = json.loads(_gh("api", f"{release_path}/{release['id']}"))
    _check_draft(release, tag=tag, title=title, prerelease=prerelease, body=body)
    if _verified_assets(release, expected) != expected.keys():
        raise ValueError("GitHub does not report both verified draft assets")
    return release["html_url"]


def main() -> int:
    try:
        url = stage_draft(
            Path("release-staging"),
            tag=os.environ["TAG"],
            tag_object=os.environ["TAG_OBJECT"],
            previous_tag=os.environ["PREVIOUS_TAG"] or None,
        )
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
            print(f"Verified unpublished release draft {url}", file=summary)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(f"Release draft verification failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
