# Software inventory

These lists describe one Ubuntu 24.04 workstation. They are reference lists for selective installation. Some Debian packages came from third-party repositories or standalone installers.

| List | Coverage |
| --- | --- |
| [Debian packages](apt.txt) | A curated set of installed command-line tools, desktop utilities and development dependencies |
| [Flatpak](flatpak.txt) | Installed application IDs |
| [Snap](snap.txt) | Apps with Snap desktop launchers |
| [Node versions](node-versions.txt) | Runtimes found under NVM |
| [Global npm packages](npm-global.txt) | Versioned tools from the Node 22.13.1 environment |
| [Zsh plugins](../shell/oh-my-zsh-plugins.txt) | Oh My Zsh plugins in the shell configuration |
| [Vicinae extensions](../desktop/vicinae/extensions.txt) | Fuzzy Files, IT Tools and Process Manager |

## How setup gets software

The interactive menu resolves only the dependencies of selected modules. The inventory files above are for reference. APT uses the configured Ubuntu repositories. Direct downloads are checked against SHA-256 digests in [downloads.json](downloads.json) before extraction or installation.

| Source | Packages |
| --- | --- |
| Ubuntu APT | Shell and system utilities, Touchégg, XBindKeys, Bluetooth support, Fontconfig, selected system fonts and required libraries |
| Debian packages installed through APT | VS Code, Cursor, LocalSend, SourceGit, Macro Deck and the Debian package inside ZyntaxAI's Linux archive |
| [Ghostty community package](https://ghostty.org/docs/install/binary) | A pinned amd64 build for Ubuntu 24.04 |
| User-level archives | Starship, uv and uvx, eza, fzf, Superlogical Rex, Ollama and selected fonts |
| Publisher install scripts | Vicinae and QuickBuds use verified, versioned scripts and AppImages under your user account |
| Git | Oh My Zsh, zsh-autosuggestions and zsh-syntax-highlighting |
| npm | `lunel-cli@0.1.122` in `~/.local`. Lunel requires Node.js 18 or newer |
| GNOME Extensions | Four pinned bundles verified for GNOME Shell 46 |

Run setup from an ordinary user account. APT package installation uses sudo. The local Ollama runtime is a large download of about 1.7 GB. The optional Rex server, Lunel pairing and Ollama models are configured separately.

## Additional software

The setup also uses Ghostty, Starship, Vicinae, VS Code, Cursor, Tabby, LocalSend, ZyntaxAI, StreamSink, Ollama, Macro Deck, Claude Code, Codex, RTK, Rustup, Go, Bun, uv, Poetry, Docker and Android SDK tools. Use the inventory for extras outside the interactive menu, including language SDKs and editor extensions. The configuration assumes `~/.local/bin` is on the command search path.

Zsh uses `fzf --zsh` when the installed fzf version provides that integration. The shell reads `~/.nvm/nvm.sh`, `~/.cargo/env` and `~/.bun/_bun` when present.

The Git configuration uses Meld for merges and Araxis for external diffs. Select a local diff tool if needed. When using Git LFS, install it before adding the [optional filter settings](../git/lfs.example.gitconfig).
