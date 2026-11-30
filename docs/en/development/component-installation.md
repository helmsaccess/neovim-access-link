# Component installation and SSH stdio

## Runtime model

Users install the Linux components without root under `~/.local` and then
start normal Neovim. For remote activation, the add-on starts a noninteractive
SSH process itself:

```text
ssh.exe -T [fixed SSH options] <ssh-target> "$HOME/.local/bin/nvim-nvda-bridge --session <session-id>"
```

Port, identity-file, and password options are added from the validated
connection profile.

Framed MessagePack uses standard output and controls use standard input. The
SSH process ends on deactivation or NVDA shutdown. There is no port forward,
fixed port, or shared application token.

## Rootless user package

For a standalone check, run this from the repository root in an environment
with `msgpack==1.1.2` and point it at a disposable output directory:

```bash
python tools/build_user_package.py --output-directory build/user-package-check
```

The add-on build calls the same builder, with the add-on's artifact version.
The resulting `tar.gz` contains:

```text
bin/nvim-nvda-bridge
config/linux-components.json
config/starter-init.lua
share/nvim/site/pack/nvim-nvda/start/nvim-nvda/
install.py
starter_config.py
config_transfer.py
```

The bridge is a Python zipapp with the protocol codec and portable MessagePack.
The archive is stored in the add-on as
`globalPlugins/NeovimAccessLink/resources/server-user.tar.gz`. The menu
installer transfers those exact bytes through SSH stdin; the target needs
Python 3 but no repository access, external download, RPM, or `sudo`.

`linux-components.json` keeps Neovim's session marker and NVDA's observed F12
gesture consistent. Changes are made in source, after which the add-on and
target components are rebuilt or updated together. Editing one installed copy
in isolation is unsupported.

## Session registry

The plugin starts a private Unix RPC socket with `serverstart()` and writes one
short-lived JSON record per Neovim instance in the private user runtime
directory. It contains only the process, time, endpoint, and session data
needed for discovery and validation. These files are unrelated to the Windows
Registry.

Interactive Neovim and a later noninteractive SSH process can see different
`XDG_RUNTIME_DIR` values. The bridge therefore checks the configured runtime
directory, user-owned `/run/user/UID`, and the private `/tmp` fallback. It
reads only private directories owned by the current user, deduplicates
identical records, and validates process, nonce, endpoint, owner, and protocol
before use.

## SSH stream and security

The bridge sends a fixed ASCII marker before the binary protocol. The Windows
client discards shell startup output before that marker; after it, stdout is
reserved for the protocol and diagnostics go to stderr.

- SSH authenticates host and user. Keys, an agent, or saved OpenSSH
  configuration are the standard path.
- `BatchMode=yes` prevents invisible password prompts in the NVDA process.
  For explicitly configured password authentication, the add-on uses an
  accessible dialog and does not store the password.
- `ClearAllForwardings=yes` prevents configured port forwards from being
  inherited.
- Installation, connection, and removal run outside NVDA's main thread and
  have time bounds.

## Installation and update

Connections are managed under “NVDA menu → Preferences → Settings… → Neovim
Access Link → Connections.” “Add connection…” records name, host or OpenSSH
alias, Linux user, port, optional key file, and authentication method.

“NVDA menu → Neovim Access Link → Install or update components...” offers
“This computer” and every saved Linux connection as an initially clear
multi-selection. Selected targets run in the background; a results summary
reports every success and failure. Locally, the plugin is replaced atomically
under `%LOCALAPPDATA%\nvim-data\site\pack\nvim-nvda\start\nvim-nvda`. Neovim
must be restarted after installation or update.

The configuration choice leaves configuration unchanged by default, installs
a tested basic configuration on every selected target, or copies the complete
local Windows configuration only to selected Linux connections. The basic
configuration loads Access Link and Oil explicitly through Lazy, uses actual
tab characters on two-column tab stops even after filetype-specific Neovim
defaults, leaves line numbers disabled, and maps Oil to `Space`, then `o` and
Lazy to `Space`, then `l`. The shared
`StarterConfigInstaller` detects `init.lua` and `init.vim`, rejects symbolic
links and other unusual targets, and moves existing regular files to unique
backup paths before the atomic replacement. On failure it attempts to restore
the originals from the retained backups. Locally it uses
`%LOCALAPPDATA%\nvim`; the rootless Linux package uses
`$XDG_CONFIG_HOME/nvim` or `~/.config/nvim`. The results dialog names the
configuration and backup paths. Installation and backup run with the other
component work outside NVDA's main thread.

For copy mode, `LocalConfigArchiveBuilder` creates one bounded snapshot of
`%LOCALAPPDATA%\nvim` per operation. It contains regular files and directories,
including modular `lua`, `after`, or `ftplugin` trees and `lazy-lock.json`, but
does not follow links. It accepts at most 4096 files, 8192 entries, and 32 MiB
of uncompressed content. Windows execute permissions are not guessed; files
receive private data permissions on Linux.

The add-on transfers this snapshot separately from the immutable component
package over SSH stdin. `ImportedConfigInstaller` validates archive type,
paths, entries, and limits again, extracts into a private temporary directory,
and moves an existing complete Linux configuration to a unique backup path.
Only then does an atomic directory replacement install it under
`$XDG_CONFIG_HOME/nvim` or `~/.config/nvim`. A failed replacement moves the
retained original back. The add-on does not execute the transferred
configuration during installation and does not rewrite its Lua or Vimscript
content. Lazy configurations must themselves explicitly list the copy placed
by the component installer under
`stdpath("data")/site/pack/nvim-nvda/start/nvim-nvda` as a local plugin.

## Removal

“NVDA menu → Neovim Access Link → Remove components...” uses the same
multi-selection. Neovim must be closed on the selected targets; the add-on does
not stop a Neovim or tmux session.

After target selection, a warning that defaults to declining requires explicit
confirmation. It states the ownership boundary before any change: local
removal deletes the installed plugin, while Linux removal also deletes the
bridge; Neovim configuration and backups remain unchanged. An explicit Lazy
or other Access Link load entry is not rewritten and must be removed or
disabled manually when appropriate.

Local removal deletes only the installed plugin directory. Over SSH, one
time-bounded user command removes only:

```text
~/.local/bin/nvim-nvda-bridge
~/.local/share/nvim/site/pack/nvim-nvda
~/.local/share/nvim-nvda
~/.cache/nvim-nvda-install
```

Removal is idempotent. Saved connections, SSH and Neovim configuration,
including the optionally generated `init.lua`, imported configurations, and
their backups, unrelated plugins, and runtime session data remain intact.
The results dialog repeats the configuration boundary and the note about
explicit plugin load entries.

## Owning code and tests

Package construction and installation live in `tools/build_user_package.py`,
`packaging/install_user.py`, and the add-on installation services. Bridge entry
points live under `bridge/`, and session registration lives in the Neovim
plugin. Package, SSH, and socket tests run separately; see the [test
strategy](testing.md) for commands.
