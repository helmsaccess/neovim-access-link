from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

import buildVars
from tools import distribution_build, release_draft, release_metadata


class DraftReleaseTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = pathlib.Path(tmp.name)
        metadata = (
            mock.patch.object(buildVars, "development_build", None),
            mock.patch.object(buildVars, "product_version", "5.4.0"),
            mock.patch.object(buildVars, "release_prerelease", "beta.1"),
            mock.patch.object(buildVars, "release_channel", "beta"),
        )
        for patch in metadata:
            patch.start()
            self.addCleanup(patch.stop)
        self.tag = f"v{buildVars.release_version()}"
        self.previous_tag = "v5.3.0"
        self.tag_object = "a" * 40
        self.remote_tag = self.tag_object
        self.names = sorted(distribution_build.expected_artifact_names())
        checksums = []
        for name in self.names:
            (self.directory / name).write_bytes(name.encode())
            checksums.append(f"{hashlib.sha256(name.encode()).hexdigest()}  {name}")
        (self.directory / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="utf-8")
        notes = self.directory / "notes.md"
        self.body = "Beta release notes"
        notes.write_text(self.body + "\n", encoding="utf-8")
        patch = mock.patch.object(release_metadata, "release_notes", return_value=notes)
        patch.start()
        self.addCleanup(patch.stop)

        self.previous = {
            "id": 10, "tag_name": self.previous_tag, "draft": False, "published_at": "2026-03-04T10:00:00Z",
        }
        self.draft = None
        self.uploaded = []
        self.created = 0
        self.fail_upload = None
        patch = mock.patch.object(release_draft, "_gh", side_effect=self.fake_gh)
        patch.start()
        self.addCleanup(patch.stop)

    def fake_gh(self, *args: str) -> str:
        if args[0] == "api":
            if "/git/ref/tags/" in args[1]:
                return self.remote_tag
            if args[1] == "--paginate":
                return json.dumps([[self.previous] + ([self.draft] if self.draft else [])])
            if args[1].endswith("/11"):
                return json.dumps(self.draft)
        if args[:2] == ("release", "create"):
            self.assertEqual(self.tag, args[2])
            self.assertIn("--draft", args)
            self.assertIn("--verify-tag", args)
            self.assertIn("--prerelease=true", args)
            self.assertIn("--latest=false", args)
            self.created += 1
            self.draft = {
                "id": 11,
                "tag_name": self.tag,
                "draft": True,
                "prerelease": True,
                "published_at": None,
                "name": args[args.index("--title") + 1],
                "body": pathlib.Path(args[args.index("--notes-file") + 1]).read_text(encoding="utf-8"),
                "assets": [],
                "html_url": "https://example.invalid/release",
            }
            return ""
        if args[:2] == ("release", "upload"):
            self.assertEqual(self.tag, args[2])
            path = pathlib.Path(args[3])
            if path.name == self.fail_upload:
                raise subprocess.CalledProcessError(1, args)
            self.assertNotIn("--clobber", args)
            self.uploaded.append(path.name)
            self.draft["assets"].append({
                "name": path.name, "digest": f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}",
                "state": "uploaded",
            })
            return ""
        self.fail(f"Unexpected GitHub command: {args}")

    def stage(self) -> str:
        return release_draft.stage_draft(
            self.directory, tag=self.tag, tag_object=self.tag_object, previous_tag=self.previous_tag,
        )

    def test_creates_beta_draft_with_exact_assets_and_reuses_it(self) -> None:
        self.assertEqual("https://example.invalid/release", self.stage())
        self.assertEqual("https://example.invalid/release", self.stage())
        self.assertEqual(1, self.created)
        self.assertEqual(self.names, self.uploaded)

    def test_retries_only_the_missing_asset_after_a_failed_upload(self) -> None:
        self.fail_upload = self.names[-1]
        with self.assertRaises(subprocess.CalledProcessError):
            self.stage()
        self.assertEqual(self.names[:1], self.uploaded)
        self.fail_upload = None
        self.assertEqual("https://example.invalid/release", self.stage())
        self.assertEqual(self.names, self.uploaded)
        self.assertEqual(1, self.created)

    def test_refuses_to_replace_a_mismatched_asset_or_touch_a_published_release(self) -> None:
        self.stage()
        self.draft["assets"][0]["digest"] = "sha256:incorrect"
        with self.assertRaisesRegex(ValueError, "asset does not match"):
            self.stage()
        self.draft["draft"] = False
        self.draft["published_at"] = "2026-03-05T10:00:00Z"
        with self.assertRaisesRegex(ValueError, "already been published"):
            self.stage()
        self.assertEqual(self.names, self.uploaded)

    def test_stops_before_writes_when_the_tag_baseline_or_local_digest_changes(self) -> None:
        self.remote_tag = "b" * 40
        with self.assertRaisesRegex(ValueError, "remote release tag differs"):
            self.stage()
        self.remote_tag = self.tag_object
        self.previous["tag_name"] = "v5.3.1"
        with self.assertRaisesRegex(ValueError, "previous GitHub release"):
            self.stage()
        self.previous["tag_name"] = self.previous_tag
        (self.directory / self.names[0]).write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "do not match the recorded SHA-256"):
            self.stage()
        self.assertEqual(0, self.created)
        self.assertFalse(self.uploaded)
