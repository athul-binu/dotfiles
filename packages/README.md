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

## Upstream projects

Git repository links point to the upstream projects. For software distributed
through a vendor download or package archive, the link points to the official
distribution page. [Download pins](downloads.json) record the exact files used
by the installer.

| Installer choice | Upstream sources |
| --- | --- |
| Ghostty | [Ghostty](https://github.com/ghostty-org/ghostty), [Ubuntu package](https://github.com/mkasberg/ghostty-ubuntu) |
| Starship | [Starship](https://github.com/starship/starship) |
| Zsh & Bash | [Zsh](https://www.zsh.org/), [GNU Bash](https://www.gnu.org/software/bash/), [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh), [Autosuggestions](https://github.com/zsh-users/zsh-autosuggestions), [Syntax Highlighting](https://github.com/zsh-users/zsh-syntax-highlighting), [eza](https://github.com/eza-community/eza), [fzf](https://github.com/junegunn/fzf), [zoxide](https://github.com/ajeetdsouza/zoxide) |
| Terminal tools | [htop](https://github.com/htop-dev/htop), [Neofetch (archived)](https://github.com/dylanaraps/neofetch), [Micro](https://github.com/micro-editor/micro) |
| CLI Essentials | [bat](https://github.com/sharkdp/bat), [fd](https://github.com/sharkdp/fd), [ripgrep](https://github.com/BurntSushi/ripgrep), [eza](https://github.com/eza-community/eza), [fzf](https://github.com/junegunn/fzf), [zoxide](https://github.com/ajeetdsouza/zoxide) |
| uv | [uv and uvx](https://github.com/astral-sh/uv) |
| Vicinae | [Vicinae](https://github.com/vicinaehq/vicinae) |
| QuickBuds | [QuickBuds](https://github.com/spizganed/QuickBuds), [BlueZ](https://github.com/bluez/bluez) |
| GTK appearance | [GTK](https://gitlab.gnome.org/GNOME/gtk), [KDE Breeze](https://github.com/KDE/breeze) |
| Gestures & keys | [Touchégg](https://github.com/JoseExposito/touchegg), [XBindKeys](https://sources.debian.org/src/xbindkeys/), [xdotool](https://github.com/jordansissel/xdotool), [Diodon](https://github.com/diodon-dev/diodon) |
| Bluetooth audio | [WirePlumber](https://gitlab.freedesktop.org/pipewire/wireplumber) |
| SourceGit | [SourceGit](https://github.com/sourcegit-org/sourcegit) |
| Cursor | [Official Cursor downloads](https://cursor.com/download) |
| VS Code | [Source repository](https://github.com/microsoft/vscode), [Microsoft’s Linux packages](https://code.visualstudio.com/docs/setup/linux) |
| Git & GitHub CLI | [Git](https://github.com/git/git), [GitHub CLI](https://github.com/cli/cli), [Meld](https://gitlab.gnome.org/GNOME/meld) |
| ZyntaxAI | [ZyntaxAI](https://github.com/TheHolyOneZ/ZyntaxAI) |
| Rex | [Superlogical Rex for Linux](https://www.superlogical.com/rex/docs/linux/installation) |
| Lunel CLI | [Lunel](https://github.com/lunel-dev/lunel), [lunel-cli on npm](https://www.npmjs.com/package/lunel-cli) |
| ASUS notifier | [Local notifier script](../scripts/asus-profile-notifier.sh), [libnotify](https://gitlab.gnome.org/GNOME/libnotify) |
| LocalSend | [LocalSend](https://github.com/localsend/localsend), [Pillow](https://github.com/python-pillow/Pillow), [inotify-tools](https://github.com/inotify-tools/inotify-tools), [xclip](https://github.com/astrand/xclip) |
| Macro Deck | [Macro Deck](https://github.com/Macro-Deck-App/Macro-Deck), [local project runner](../scripts/macro-deck-run-project) |
| Ollama | [Ollama](https://github.com/ollama/ollama) |
| GNOME extensions | [Blur My Shell](https://github.com/aunetx/blur-my-shell), [Open Bar](https://github.com/neuromorph/openbar), [Hide Top Bar](https://gitlab.gnome.org/tuxor1337/hidetopbar), [Clipboard Indicator](https://github.com/Tudmotu/gnome-shell-extension-clipboard-indicator) |
| Fonts | [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts), [Geist](https://github.com/vercel/geist-font), [Maple Mono](https://github.com/subframe7536/maple-font), [IBM Plex](https://github.com/IBM/plex), [Ubuntu Font](https://design.ubuntu.com/font), [Noto Brahmi](https://github.com/notofonts/brahmi), [Hack](https://github.com/source-foundry/Hack) |

## Terminal choices and optional tools

Choose **Terminal → CLI Essentials** to install bat, fd, ripgrep, eza, fzf and
zoxide with your current shell. On Ubuntu, the first three commands are
`batcat`, `fdfind` and `rg`. Setup installs eza and fzf in `~/.local/bin`
and uses APT for the other four tools.

**Zsh & Bash** also includes eza, fzf and zoxide. Setup skips installed tools
and installs shared tools once when you select both groups. Choose the shell
group for the bundled Zsh aliases and fzf and zoxide integrations.

**Terminal tools** installs htop, Neofetch and Micro. **uv** is a separate
choice and includes uvx.

The inventory also lists [bottom](https://github.com/ClementTsang/bottom) and
[tmux](https://github.com/tmux/tmux) for manual installation.

## Additional software

The setup also uses Ghostty, Starship, Vicinae, VS Code, Cursor, Tabby, LocalSend, ZyntaxAI, StreamSink, Ollama, Macro Deck, Claude Code, Codex, RTK, Rustup, Go, Bun, uv, Poetry, Docker and Android SDK tools. Use the inventory for extras outside the interactive menu, including language SDKs and editor extensions. The configuration assumes `~/.local/bin` is on the command search path.

Zsh uses `fzf --zsh` when the installed fzf version provides that integration. The shell reads `~/.nvm/nvm.sh`, `~/.cargo/env` and `~/.bun/_bun` when present.

The Git configuration uses Meld for merges and Araxis for external diffs. Select a local diff tool if needed. When using Git LFS, install it before adding the [optional filter settings](../git/lfs.example.gitconfig).
