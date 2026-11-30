# Release, version, and build process

## Central metadata

`buildVars.py` is the single maintained source for product identity and
version data. It contains:

- internal add-on identifier and visible product name;
- author, numeric manifest version, optional pre-release identifier, and update channel;
- branch-local development build number;
- minimum and last-tested NVDA versions;
- project URL, default help file, and English manifest changelog.
- source URL, license identifier, and license URL for the NVDA Add-on Store.

`store_version()` returns only `MAJOR.MINOR.PATCH` for the manifest and NVDA
Add-on Store. `release_version()` adds an optional identifier such as
`-beta.1` for the tag, release title, and release filenames. For development states,
`artifact_version()` adds `-dev.N` and,
when available, branch and commit metadata for filenames, diagnostic reports,
and bundled components. The installed manifest is generated from these values
and the matching changelog sections during the build and is not maintained
separately. The German localization manifest receives the same sections from
the German changelog. For releases, the two manifests use only
the new changelog entry. GitHub Actions compares its predecessor in both
changelogs with the latest published GitHub release. The comparison uses the
publication time, includes pre-releases, and excludes drafts.

The Store does not accept a pre-release suffix as its version. If a beta uses
numeric version `1.0.0` in the Store, later Store builds need a new numeric
version even if their GitHub tags and channels differ.

## Version and changelog policy

Use [SemVer](https://semver.org/spec/v2.0.0.html) for product versions. PATCH
covers compatible fixes and MINOR covers compatible features and
deprecations. From 1.0.0, MAJOR covers breaks in promised compatibility,
including supported platforms, durable settings and the protocol between
separately upgradable components. Before 1.0.0, use MINOR for deliberate
compatibility breaks and explain them in the release notes. Define the
supported versions and upgrade behavior before approving 1.0.0.

The user approves the product version and channel. Reserve a unique numeric
version across channels and check Git tags, GitHub releases and NVDA Store
entries before release. [NVDA Store version and channel rules](https://github.com/nvaccess/addon-datastore/blob/master/docs/design/jsonMetadata.md)

Record notable changes in both changelogs under `Unveröffentlicht` and
`Unreleased` in the same change. Explain their effects and group entries
where useful under Added, Changed, Deprecated, Removed, Fixed and Security.
For a release, curate the changes since the last published GitHub release under `## [<release_version>] - YYYY-MM-DD`, link the version to its tag and reset
both unreleased sections. An empty unreleased section produces a localized
placeholder in development manifests. [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)

## Development states

`development_build` is a positive integer on feature branches. The first
changed installable state on a new branch uses `1`; later installable changes
increase it within that branch. An unchanged reproducible build may reuse the
same value.

`development_build = None` identifies only an explicitly approved release
state. Product version, channel, tag, and pre-release status are not inferred
from branch name or prior history.

## Validation and build

Development uses the local Windows checkout. Linux also covers Unix sockets,
PTYs, and SSH targets. Tests and documentation validation use disposable output:

```bash
python3 tools/run_tests.py all
bash tools/build_documentation.sh --test-only
```

`all` runs safe, SSH, and socket phases sequentially; the environment must
permit listeners and disposable Neovim processes. In restricted environments,
run `all-safe`, `ssh`, and `socket` separately as described by the [test
strategy](testing.md).

The build follows the official NVDA AddonTemplate with `sconstruct`, separate
templates for the base and translated manifests, the `pot` target, and gettext
catalogs under `nvda-addon/addon/locale/`. Running `python -m SCons` directly
creates a test archive under `build/scons/` with the HTML files in the checkout.
`build.cmd` and the Linux release builder give SCons freshly rendered
documentation and keep their intermediate files isolated.
[NVDA AddonTemplate](https://github.com/nvdaaddons/AddonTemplate/tree/30318eae085fa81fe3a39045956c7a0516a0f981)

Package tests build the add-on in their temporary test directory and validate
the manifest, eight installed localized HTML
documents, bundled components, dependencies, and archive contents. The
manifest contract follows the official NVDA AddonTemplate field set: every
applicable field must be a trimmed scalar; unknown, empty, or malformed
metadata, missing default English help, and incomplete localization manifests
stop the build. A field may be omitted only when it is genuinely inapplicable
to the project. The temporary documentation check synchronizes executable examples,
checks Markdown and HTML links, German/English structure, and each output's
language, title, and description, and creates eight HTML documents.
Those files are deleted afterwards; CI does not publish or refresh end-user
artifacts.

Build development artifacts with parameterless `build.cmd` from a clean
local Windows branch with a development build number. The build uses Python 3,
Git Bash, and an Internet connection for the pinned Python dependencies.
Provide Git Bash via `PATH`, the default Git for Windows installation, or
`NAL_GIT_BASH`. The build uses an installed Pandoc 3.1.11.1 or
downloads the official Windows 3.1.11.1 binary temporarily and verifies its
SHA-256.

The Windows development build and Linux release build render all eight HTML
documents and package them through the same isolated core. They verify the
branch, commit, and cleanliness of tracked files before and after the build.
The add-on and documentation ZIP reach `dist` after these checks pass and
their names match. Use `git fetch origin` to compare with an existing repository.

## Linux release build and GitHub workflow

The release workflow rehearses the Linux build on pull requests preparing
new release metadata and notes. The PR job has read-only repository access. It renders all
eight HTML files and packages both assets with the same checksum-verified
Pandoc and pinned Python dependencies as the normal release build. The run
retains a candidate artifact for review. A clean Linux checkout can rehearse
the same build with `python3 tools/build_release.py --check`.

1. Set the approved version, pre-release identifier, channel, and `development_build = None` in `buildVars.py`. Use the supported
   minimum NVDA API and the last API actually verified. Update both direct README download links
   to the versioned assets. Prepare both changelogs and `.github/release-notes/<version>.md` in the same PR.
2. Review the build, both manifests, documentation and evidence for the
   applicable install and upgrade paths. Merge after approval and passing
   checks. Confirm the resulting GitHub `main` commit.
3. After separate approval, create and push an annotated `v<version>` tag on
   that commit. For this beta the tag is `v1.0.0-beta.1`. A new tag starts
   the workflow. It requires the exact source version and clean tagged
   checkout, and verifies that the commit is reachable from GitHub `main`.
4. The workflow builds the two release assets from that commit. A separate
   write-enabled job stages them in a draft for the existing tag and checks
   their names and SHA-256 against GitHub's uploaded asset digests. A beta or
   dev draft is marked as a pre-release and stays out of Latest. A retry can
   reuse a matching draft and upload missing files. An existing public
   release, mismatched notes or asset, or unexpected file stops the job.
5. Review the draft, its notes, compatibility and verification limits, and
   the run's checksums. Publish the draft only after separate authorization.
   After publication, verify the release and the direct README download links.

A local, parameterless `python3 tools/build_release.py` remains available on
clean Linux `main` for approved release metadata. It builds files in `dist`.
Both build modes verify the checkout before and after packaging.

## GitHub and Add-on Store

Use the previous release's English format with Highlights, Compatibility
and verification, Documentation, and Assets. Link documentation at the
release tag. Publish package corrections under a new version.
[GitHub release drafts and immutability](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

GitHub release immutability applies to future publications. A complete
release can still be deleted. Its tag name stays reserved afterward.

The maintainer submits to the Store manually using the verified published
add-on's direct HTTPS URL and SHA-256. GitHub release notes and manifest
changelogs always cover the previous GitHub release, even if the Store skipped
versions. Experimental NVDA API versions require the beta or dev channel.
[NVDA Store submission guide](https://github.com/nvaccess/addon-datastore/blob/master/docs/submitters/submissionGuide.md)

## Publication artifacts

A GitHub publication contains exactly two downloadable files:

- `NeovimAccessLink-<version>.nvda-addon`;
- `neovim-access-link-<version>-documentation.zip` containing the Quick Guide,
  user manual, developer documentation, and guided practical tests in German
  and English.

Release notes summarize changes since the previous product version, state
important limits, and link a durable technical analysis when useful. Release
and collaboration text is English.

The unmodified GPL v2 license is included in the add-on and user component
package. See [licensing and contributions](licensing-and-contributions.md) and
[dependencies](dependencies.md) for more information.
