---
name: herdr-worker
description: Start a Claude or Codex worker in its own herdr tab, check on it, answer it or stop it, via the herdr-worker CLI. Use when the user says "spin up a worker for X", "start a tab for X", "hand this to a worker", "run these in parallel tabs", or asks what workers are running or what one said. Works from inside a worker too, so workers can start workers.
---

# herdr-worker

```bash
herdr-worker spawn [--space <Space>] [--name <name>] [--kind codex] [--cwd <dir>] <<'EOF2'
<full brief: what to do, which files to read, how to verify, what to report>
EOF2
```

- The worker knows nothing of this chat: brief it like a pickup prompt. Several workers on one repo: split the files.
- No `--space` = the caller's space (or "Workers"). The space is created if missing.
- A STATUS footer is appended for you. `STATUS: needs-you: …` shows as an orange "?" in the herdr sidebar.
- Check: `herdr-worker list`, `herdr-worker read <name> [--lines N]`.
- Answer or steer: `echo "<text>" | herdr-worker tell <name>`. Close: `herdr-worker stop <name>`.
- Never type `claude …` into a pane yourself; this is the route.
- If `CORRAL_SPAWN_VIA` is set, spawns go to that launcher instead (e.g. cloud workers); `--local` forces a tab here.
