#!/usr/bin/env python3
"""Build the relocatable, rootless server-component package."""

from __future__ import annotations

import argparse
import gzip
import importlib.metadata
import json
import pathlib
import re
import shutil
import sys
import tarfile
import tempfile
import zipfile


ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import buildVars  # noqa: E402

COMPONENT_CONFIG = ROOT / "neovim-plugin" / "config" / "linux-components.json"


def normalized_archive_info(member: tarfile.TarInfo) -> tarfile.TarInfo:
    """Return portable, reproducible metadata for the Linux component archive."""
    member.uid = 0
    member.gid = 0
    member.uname = ""
    member.gname = ""
    member.mtime = 0
    member.pax_headers = {}
    if member.isdir() or member.issym():
        member.mode = 0o755
    elif member.isfile():
        executable = member.name.endswith(("/bin/nvim-nvda-bridge", "/install.py"))
        member.mode = 0o755 if executable else 0o644
    return member


def linux_component_config() -> dict:
    value = json.loads(COMPONENT_CONFIG.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError("Linux component configuration must be an object")
    claim = value.get("sessionClaim", {})
    if not isinstance(claim, dict):
        raise RuntimeError("session claim configuration must be an object")
    neovim_key = claim.get("neovimKey", "")
    gesture = claim.get("nvdaGesture", "")
    match = re.fullmatch(r"<F([1-9]|1\d|2[0-4])>", neovim_key)
    if value.get("format") != 1 or match is None or gesture != f"kb:f{match.group(1)}":
        raise RuntimeError("invalid or inconsistent Linux component configuration")
    return value

def copy_python_package(source: pathlib.Path, destination: pathlib.Path) -> None:
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))


def find_msgpack_license(distribution: importlib.metadata.Distribution) -> pathlib.Path:
    directory = pathlib.Path(f"msgpack-{distribution.version}.dist-info")
    candidates = (
        pathlib.Path(distribution.locate_file(directory / "COPYING")),
        pathlib.Path(distribution.locate_file(directory / "licenses" / "COPYING")),
    )
    existing = tuple(path for path in candidates if path.is_file())
    if len(existing) != 1:
        raise RuntimeError(
            "expected exactly one msgpack COPYING file in a supported distribution layout, "
            f"found {existing!r}"
        )
    return existing[0]


def bundle_msgpack(destination: pathlib.Path) -> None:
    distribution = importlib.metadata.distribution("msgpack")
    if distribution.version != "1.1.2":
        raise RuntimeError(f"msgpack 1.1.2 required, found {distribution.version}")
    source = pathlib.Path(distribution.locate_file("msgpack"))
    modules = destination / "msgpack"
    modules.mkdir(parents=True)
    for module in sorted(source.glob("*.py")):
        (modules / module.name).write_bytes(module.read_bytes().replace(b"\r\n", b"\n"))
    license_text = find_msgpack_license(distribution).read_bytes()
    (destination / "MSGPACK-LICENSE.txt").write_bytes(license_text.replace(b"\r\n", b"\n"))
    (destination / "THIRD_PARTY_NOTICES.txt").write_text(
        "msgpack-python 1.1.2, Apache License 2.0, https://msgpack.org/\n",
        encoding="utf-8",
        newline="\n",
    )


def copy_neovim_components(plugin: pathlib.Path, config: pathlib.Path) -> None:
    """Stage the same Neovim plugin and configuration for either package."""
    shutil.copytree(
        ROOT / "neovim-plugin",
        plugin,
        ignore=shutil.ignore_patterns("tests", "__pycache__", "*.pyc"),
    )
    config.mkdir(parents=True, exist_ok=True)
    shutil.copy2(COMPONENT_CONFIG, config / COMPONENT_CONFIG.name)
    shutil.copy2(ROOT / "examples" / "neovim-starter" / "init.lua", config / "starter-init.lua")


def write_portable_zip(
    source: pathlib.Path,
    destination: pathlib.Path,
    *,
    executable: bool = False,
) -> None:
    """Write a reproducible ZIP, optionally prefixed for execution as a Python zipapp."""
    mode = "w"
    if executable:
        destination.write_bytes(b"#!/usr/bin/env python3\n")
        mode = "a"
    with zipfile.ZipFile(destination, mode, compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(path for path in source.rglob("*") if path.is_file()):
            name = path.relative_to(source).as_posix()
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes(), compresslevel=9)


def build(output_directory: pathlib.Path, *, artifact_version: str | None = None) -> pathlib.Path:
    version = artifact_version if artifact_version is not None else buildVars.artifact_version()
    linux_component_config()
    output_root = pathlib.Path(output_directory)
    output = output_root / f"{buildVars.product_slug()}-{version}-user.tar.gz"
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        dir=output.parent,
        prefix=f".{output.name}.",
    ) as temporary_name:
        temporary = pathlib.Path(temporary_name)
        package = temporary / f"server-components-{version}"
        application = temporary / "zipapp"
        application.mkdir()
        copy_python_package(
            ROOT / "bridge" / "python" / "nvim_nvda_bridge",
            application / "nvim_nvda_bridge",
        )
        copy_python_package(
            ROOT / "protocol" / "python" / "nvim_nvda_protocol",
            application / "nvim_nvda_protocol",
        )
        bundle_msgpack(application)
        (application / "__main__.py").write_text(
            "from nvim_nvda_bridge.__main__ import main\nraise SystemExit(main())\n",
            encoding="utf-8",
            newline="\n",
        )
        bridge = package / "bin" / "nvim-nvda-bridge"
        bridge.parent.mkdir(parents=True)
        write_portable_zip(application, bridge, executable=True)
        bridge.chmod(0o755)
        plugin = package / "share" / "nvim" / "site" / "pack" / "nvim-nvda" / "start" / "nvim-nvda"
        copy_neovim_components(plugin, package / "config")
        shutil.copy2(ROOT / "packaging" / "install_user.py", package / "install.py")
        shutil.copy2(
            ROOT / "nvda-addon" / "core" / "nvim_nvda_core" / "starter_config.py",
            package / "starter_config.py",
        )
        shutil.copy2(
            ROOT / "nvda-addon" / "core" / "nvim_nvda_core" / "config_transfer.py",
            package / "config_transfer.py",
        )
        shutil.copy2(ROOT / "LICENSE", package / "LICENSE")
        (package / "install.py").chmod(0o755)
        staged_output = temporary / output.name
        with staged_output.open("wb") as raw_archive:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw_archive, mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                    archive.add(package, arcname=package.name, filter=normalized_archive_info)
        staged_output.replace(output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", type=pathlib.Path, required=True)
    arguments = parser.parse_args()
    result = build(arguments.output_directory)
    print(f"built {result} ({result.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
