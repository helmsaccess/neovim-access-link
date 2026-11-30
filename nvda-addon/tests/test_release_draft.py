from __future__ import annotations

import hashlib
import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import buildVars
from tools import distribution_build, release_draft, release_metadata


class DraftReleaseTests(unittest.TestCase):
    upload_endpoint = "https://uploads.github.com/repos/example/nal/releases/11/assets"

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
        self.draft_visible_in_list = True
        patches = (
            mock.patch.object(release_draft, "_gh", side_effect=self.fake_gh),
            mock.patch.object(release_draft, "urlopen", side_effect=self.fake_urlopen),
            mock.patch.dict(os.environ, {"GH_REPO": "example/nal", "GH_TOKEN": "test-token"}),
        )
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def fake_gh(self, *args: str) -> str:
        if args[0] == "api":
            if "/git/ref/tags/" in args[1]:
                return self.remote_tag
            if args[1] == "--paginate":
                matches = [self.draft] if self.draft and self.draft_visible_in_list else []
                return json.dumps([[self.previous, *matches]])
            if args[1] == "repos/{owner}/{repo}/releases/11":
                return json.dumps(self.draft)
            if args[1:4] == ("--method", "POST", "repos/{owner}/{repo}/releases"):
                self.assertIsNone(self.draft, "The existing release must be reused")
                fields = dict(arg.split("=", 1) for arg in args[5::2])
                self.assertEqual(self.tag, fields["tag_name"])
                self.assertEqual("true", fields["draft"])
                self.assertEqual("true", fields["prerelease"])
                self.assertEqual("false", fields["make_latest"])
                self.created += 1
                self.draft = {
                    "id": 11,
                    "tag_name": fields["tag_name"],
                    "draft": True,
                    "prerelease": True,
                    "published_at": None,
                    "name": fields["name"],
                    "body": fields["body"],
                    "assets": [],
                    "html_url": "https://example.invalid/release",
                    "upload_url": self.upload_endpoint + "{?name,label}",
                }
                return json.dumps(self.draft)
        self.fail(f"Unexpected GitHub command: {args}")

    def fake_urlopen(self, request, *, timeout):
        upload_url = urlsplit(request.full_url)
        self.assertEqual(self.upload_endpoint, upload_url._replace(query="").geturl())
        self.assertEqual("POST", request.get_method())
        self.assertEqual("application/zip", request.get_header("Content-type"))
        self.assertEqual("Bearer test-token", request.get_header("Authorization"))
        self.assertGreater(timeout, 0)
        name, = parse_qs(upload_url.query)["name"]
        if name == self.fail_upload:
            raise HTTPError(request.full_url, 503, "Upload temporarily unavailable", {}, None)
        self.assertEqual((self.directory / name).read_bytes(), request.data)
        self.uploaded.append(name)
        self.draft["assets"].append({
            "name": name, "digest": f"sha256:{hashlib.sha256(request.data).hexdigest()}",
            "state": "uploaded",
        })
        result = mock.MagicMock()
        result.__enter__.return_value.status = 201
        return result

    def stage(self) -> str:
        return release_draft.stage_draft(
            self.directory, tag=self.tag, tag_object=self.tag_object, previous_tag=self.previous_tag,
        )

    def test_creates_beta_draft_with_exact_assets_and_reuses_it(self) -> None:
        self.assertEqual("https://example.invalid/release", self.stage())
        self.assertEqual("https://example.invalid/release", self.stage())
        self.assertEqual(1, self.created)
        self.assertEqual(self.names, self.uploaded)

    def test_stages_a_new_draft_before_it_appears_in_the_release_list(self) -> None:
        self.draft_visible_in_list = False
        self.assertEqual("https://example.invalid/release", self.stage())
        self.assertEqual(1, self.created)
        self.assertEqual(self.names, self.uploaded)

    def test_refuses_an_unexpected_upload_url_before_sending_an_asset(self) -> None:
        self.fail_upload = self.names[0]
        with self.assertRaises(HTTPError):
            self.stage()
        self.draft["upload_url"] = "https://example.invalid/assets{?name,label}"
        self.fail_upload = None
        with self.assertRaisesRegex(ValueError, "unexpected release asset upload URL"):
            self.stage()
        self.assertEqual(1, release_draft.urlopen.call_count)
        self.assertFalse(self.uploaded)

    def test_retries_only_the_missing_asset_after_a_failed_upload(self) -> None:
        self.fail_upload = self.names[-1]
        with self.assertRaises(HTTPError):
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
