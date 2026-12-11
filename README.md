![A pixel ghost in headphones at a terminal displaying dotfiles](screenshots/banner.png)

# Ubuntu dotfiles

An interactive Python installer for Ubuntu apps, fonts, GNOME extensions and developer settings. My desktop pairs Ghostty's **Abyssal Trench** theme with the **Chroma Divider** Starship prompt and Vicinae's **Catppuccin Mocha** launcher.

## Quick start

Run [setup.py](setup.py) from this repository as your regular user. Software installation targets **Ubuntu 24.04 on x86-64**, with GNOME 46 for desktop extensions. The menu uses Python 3.10+ and the standard library.

```bash
python3 setup.py
```

Press **P** to pick a profile, or choose modules individually. Press **Enter** to review the plan and **Y** to apply it. You can start with a profile from the command line, for example `python3 setup.py --profile developer`.

## Desktop showcase

![Ubuntu desktop with the dotfiles installer in Ghostty, Vicinae window search, a Starship prompt and the right-side dock](screenshots/desktop.png)

Captured in a clean Ubuntu GNOME session with the repository settings and a sample project. The wallpaper is *Northan lights* by Hajime Mizuno from Ubuntu 24.04. The [desktop screenshot](screenshots/desktop.png) is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## Installation profiles

| Profile | Starting selection |
| --- | --- |
| Custom | An empty selection |
| Minimal | Ghostty, Starship, Zsh & Bash, CLI Essentials |
| Developer | Minimal plus Terminal tools, uv, Git & GitHub CLI, SourceGit, Cursor and VS Code |
| Desktop | QuickBuds, Vicinae, GTK appearance, gestures, Bluetooth audio and the four GNOME extensions |
| Full | All available choices, including fonts, optional helpers and services |

Picking a profile replaces the current selection. You can change any item before review. Configuration-only mode limits every profile to choices with files to restore.

![Developer profile with CLI Essentials selected, its upstream link and the estimated download size](screenshots/setup.png)

| Key | Action |
| --- | --- |
| **↑ / ↓** or **J / K** | Browse choices and see selection, installation and file status |
| **P** | Preview a profile, then press **Enter** to use it |
| **/** | Search names, IDs and descriptions. Press **Enter** to browse results or **Esc** to clear the filter |
| **Space** / **A** | Toggle one item / select or clear all visible matches. Hidden selections are kept |
| **R** | View the highlighted item's [project links](packages/README.md#upstream-projects). Choose a link and press **Enter** to open it in your browser |
| **Enter** | Review downloads, extension changes and file destinations. Use **Page Up / Page Down** to scroll |
| **Y** / **Esc** / **Q** | Apply the reviewed plan / go back / quit |

The download estimate uses pinned release sizes and the local APT cache. It counts shared downloads once and flags unknown sizes, including Git clones and npm installs. Extra dependencies resolved during installation can increase the total. During setup, the progress bar counts completed steps, including verification and file handling. APT may prompt for your sudo password.

Setup checks installed commands, Debian packages, AppImages in the usual user folders and exact font family names. After installation, it verifies the software, handles selected GNOME extensions and copies missing configuration files. Existing files and symlinks are kept. If a step fails, fix the reported problem and rerun the same selection. Setup detects completed installations on the next run.

| Command | Purpose |
| --- | --- |
| `python3 setup.py --list` | Read all 34 descriptions and project links |
| `python3 setup.py --plain` | Use the text menu. Enter a profile, search with `/text`, edit with `+name` or `-name`, then type `review` |
| `python3 setup.py --config-only` | Restore files without software installation or GNOME changes |
| `python3 setup.py --target "$(mktemp -d)"` | Try the file restore in a fresh temporary directory |

Each setup choice has its own pixel-art icon. See the [full icon gallery](screenshots/icons.png).

## Applications and settings

See the [software inventory](packages/README.md) for install methods and [upstream project links](packages/README.md#upstream-projects). The [font list](fonts/README.md) shows which families are included with each application. Some choices, such as uv, Rex and Lunel, install command-line tools without creating an account or copying session data.

| Choice | What it does | Setup details |
| --- | --- | --- |
| [ghostty](terminal/ghostty/) | Terminal emulator with split panes and a quick terminal | Abyssal Trench theme, custom CSS, keybindings and the `ghostty-cwd` launcher |
| [starship](terminal/starship.toml) | Displays the working directory, Git status and language versions in the shell prompt | Chroma Divider prompt and palette |
| [shell](shell/) | Sets up Zsh and Bash for development | Startup files, plugin selections, eza aliases and tool integrations |
| [vicinae](desktop/vicinae/) | Opens apps and runs commands from the keyboard | Installs Vicinae and Geist Mono if missing, then restores launcher settings and keeps existing files |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Manages Python projects and tools | Installs `uv` and `uvx` |
| [QuickBuds](https://github.com/spizganed/QuickBuds) | Controls compatible Bluetooth earbuds | AppImage, launcher, Material style and automatic palette |
| [SourceGit](https://github.com/sourcegit-org/sourcegit) | Graphical Git history and diff viewer | Git, the desktop app and display preferences |
| [Rex](https://www.superlogical.com/rex/docs/linux/installation) | Connects to persistent terminal sessions | Superlogical's user binary. Start and pair the server separately |
| [Lunel CLI](https://github.com/lunel-dev/lunel) | Connects a mobile development session to your PC | User-level `lunel-cli` with Node.js and npm as needed |
| [git](git/) | Manages version control and GitHub CLI preferences | Git configuration, global ignore rules, GitHub CLI preferences and `git weekreport` |
| [cursor](editors/cursor/) | Configures the Cursor code editor | Preferences, keybindings and external terminal integration |
| [vscode](editors/vscode/) | Configures Visual Studio Code | Preferences, UI styling, keybindings and external terminal integration |
| [zyntaxai](ai/README.md) | Rewrites selected text with a review step | Proofreading and Codex Prompt personas, provider choices and hotkey |
| [tools](terminal/) | Monitors processes, shows system information and edits text in the terminal | htop, Neofetch and Micro settings |
| [CLI Essentials](packages/README.md#terminal-choices-and-optional-tools) | Reads files, finds paths and searches text | Installs bat, fd, and ripgrep when missing |
| [gtk](desktop/gtk-3.0/) | Customizes desktop application colors | GTK 3 and GTK 4 stylesheets |
| [gestures](desktop/touchegg/) | Maps touchpad gestures and keyboard shortcuts | Touchégg and XBindKeys configuration |
| [audio](desktop/wireplumber/) | Controls Bluetooth audio profile switching | A WirePlumber configuration fragment |
| [asus](systemd/README.md) | Shows notifications when the laptop power profile changes | ASUS helper and user service |
| [localsend](systemd/README.md) | Copies received LocalSend text and images to the X11 clipboard | Python helper and user service |
| [ollama](systemd/ollama.service) | Runs a local model server | Linux runtime and user service. Model downloads are separate |
| [macro-deck](systemd/README.md) | Starts a configured Cursor workspace task from Macro Deck | Project runner script |

## GNOME and fonts

Choose any of **Blur My Shell**, **Open Bar**, **Hide Top Bar** and **Clipboard Indicator**. Setup installs missing bundles, enables your selections and merges just their missing preferences. If GNOME needs a fresh session to discover an extension, sign out and back in. The [full desktop snapshot](desktop/gnome/README.md) is available separately.

Eight font families can be selected individually. Ghostty and Starship share GeistMono Nerd Font. Vicinae uses Geist Mono, Cursor uses Maple Mono NF, and VS Code uses IBM Plex Mono and FiraCode Nerd Font Mono. Shared requirements are installed once.

## Scripted file restore

The [shell launcher](install.sh) and [file installer](scripts/install.py) support configuration-only restores. Preview the files first. Include `ghostty` when restoring an editor that uses the external terminal helper.

```bash
./install.sh shell ghostty starship vicinae
./install.sh --apply shell ghostty starship vicinae
```

To inspect every module in a temporary directory, run these commands from the repository.

```bash
trial="$(mktemp -d)"
./install.sh --apply --target "$trial" all
diff -u "$HOME/.zshrc" "$trial/.zshrc"
```

The [file map](install.tsv) lists the module, source file and home-relative destination. The installer expands `@@HOME@@` for the selected destination. It checks every source before processing your selection, so remove the matching row from the file map when deleting a configuration file.

## After setup

1. Install the [Vicinae extensions](desktop/vicinae/extensions.txt) and any extra [GNOME extensions](desktop/gnome/extensions.txt) you want.
2. Choose your editor extensions. The local Macro Deck extension needs its own build.
3. Set your Git identity in `~/.gitconfig.local` using [the example](git/gitconfig.local.example). Configure credential storage locally.
4. Review [ZyntaxAI, Ollama and RTK](ai/README.md), sign in to the tools you use and activate [optional services](systemd/README.md) individually.

## Terminal shortcuts

![Ghostty showing the theme, Starship prompt and a preview of the installer](screenshots/ghostty.png)

The screenshot uses a clean demo directory. The terminal is running the exported Ghostty configuration, GeistMono Nerd Font, and Starship prompt.

| Keys | Action |
| --- | --- |
| Ctrl + grave accent | Toggle the Ghostty quick terminal |
| Ctrl + Shift + D / S | Split right / down |
| Ctrl + H / J / K / L | Move between splits |
| Ctrl + Shift + E / F | Equalize splits / zoom the active split |
| Ctrl + Shift + Left / Right | Switch tabs |
| Shift + Enter | Insert a newline |
| Ctrl + Shift + Space | Review selected text in ZyntaxAI |

The [Zsh plugin list](shell/oh-my-zsh-plugins.txt) includes five built-ins and two custom plugins, `zsh-autosuggestions` and `zsh-syntax-highlighting`. The shell module installs missing custom plugins under `~/.oh-my-zsh/custom/plugins/`. Use `~/.zshrc.local` or `~/.bashrc.local` for personal overrides.

## Editor extensions

The [VS Code list](editors/vscode/extensions.txt) and [Cursor list](editors/cursor/extensions.txt) contain extension IDs. Inspect each list before installing. For example, this loop uses the VS Code CLI.

```bash
while IFS= read -r extension; do
    code --install-extension "$extension"
done < editors/vscode/extensions.txt
```

For Cursor, use `cursor --install-extension` with `editors/cursor/extensions.txt`. Both editors use the `ghostty-cwd` helper from the `ghostty` module for the external terminal. VS Code also uses the Custom UI Style extension. Tabby has a [theme and hotkey example](terminal/tabby/preferences.example.yaml) and a [plugin list](terminal/tabby/plugins.json). Merge those preferences into the existing Tabby configuration.

## Keeping the repository public

Each snapshot file is a copy. Update it deliberately when the live setup changes. Review the staged diff with `git diff --cached` and check new filenames with `git status --short` before publishing. Keep passwords, tokens, project paths, SSH profiles, browser data, device pairings and clipboard history on the machine. The [ignore rules](.gitignore) cover common private files. They cannot detect a key pasted inside an otherwise public setting.

## License

[MIT](LICENSE) covers the original installer, scripts, and configuration. See
[third-party notices](THIRD_PARTY_NOTICES.md) for material with upstream licenses.
