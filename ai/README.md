# AI tools

## ZyntaxAI

The [ZyntaxAI settings](zyntaxai/settings.json) include two custom personas. **English prompt proofreading** keeps the writer's point of view. **Codex Prompt** organizes larger tasks into headings, steps, reporting requirements and scope limits. It keeps short requests in plain text.

The selected provider is Gemini 3.5 Flash-Lite. Add the API key inside ZyntaxAI's provider settings. The local Ollama option uses [Gemma 3 1B](ollama-models.txt). Select text and press Ctrl + Shift + Space to review the rewrite. Compare commands, paths and restrictions before applying.

The optional [Linux helpers](zyntaxai/x11/) contain the local preview sizing and screen-edge fixes for ZyntaxAI 1.0.2 with GTK 3 on Ubuntu X11. The bounds helper uses X11 and XRandR. The launcher expects the original executable and the compiled scale library under `~/.local/libexec/zyntaxai/`. The installer leaves these version-specific helpers for manual review.

## Ollama

The [model list](ollama-models.txt) records the local model used for proofreading. The `ollama` module copies the [user service](../systemd/ollama.service). Interactive setup installs a missing Ollama runtime. Download the model separately. See [service setup](../systemd/README.md) for activation.

## RTK

[RTK notes](RTK.md) cover the command-line tool and its usage reports. Configure hooks through the installed RTK version and review their permissions on the target machine.
