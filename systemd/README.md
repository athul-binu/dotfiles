# Optional user services

The installer copies the selected service files and helpers. After reviewing the unit and installing its dependencies, run `systemctl --user daemon-reload`. To try a service for the current session, use `systemctl --user start NAME.service`. To run it at login, use `systemctl --user enable --now NAME.service`.

| Module | Service | Requirements |
| --- | --- | --- |
| `asus` | `asus-profile-notifier.service` | ASUS platform profile at `/sys/firmware/acpi/platform_profile` and notify-send |
| `localsend` | `localsend-autocopy.service` | LocalSend, Python with Pillow, inotifywait, xclip and an X11 session. New received text and images replace the clipboard. |
| `ollama` | `ollama.service` | Ollama on the user service search path, including `~/.local/bin` and `/usr/local/bin`. The API listens on loopback port 11434. |

The Macro Deck runner uses the local Cursor extension listed in [local-extensions.txt](../editors/cursor/local-extensions.txt). Install that extension separately. Copy [projects.example.json](../scripts/projects.example.json) to `~/.config/macro-deck/projects.local.json` and set each workspace and task name. The helper expects a `cursor` launcher on the shell search path, Zsh and a workspace with `.vscode/tasks.json`.

The [StreamSink sample](../desktop/streamsink/config.example.toml) starts with streaming and clipboard sharing off. Approve devices on the target machine. The WirePlumber module contains the generic Bluetooth profile settings. The separate BlueFerry example has a placeholder for the paired device.

AirCast, Desk Monitor, Govee Home Trigger, BlueFerry, and project-specific server launchers depend on separately installed tools, device IDs or private paths. Recreate those integrations locally from their own projects.
