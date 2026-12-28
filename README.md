# Grok Bot Linux Repack

Unofficial distro packaging for [Grok Bot](https://cursor.com/grok) on Linux. This repo repackages the xAI's .debs for Arch and Fedora. The payload is repacked **verbatim** from the official `.deb`.

Found a bug? Please open an issue. I'd really appreciate it!

## Install

**Arch (AUR):**

```bash
yay -S grokbot-linux-port-bin
```

**Fedora (COPR):**

```bash
sudo dnf copr enable nichokas/grokbot-linux-port
sudo dnf install grokbot-linux-port
```

**Ubuntu / Debian:** use the upstream `.deb` — xAI registers its own apt repository when you install it (`downloads.cursor.com/aptrepo`).

**Tarball (any distro):** download `Grok_Bot_<ver>_linux_x64.tar.gz` from [Releases](https://github.com/Nichokas/grokbot-linux-port/releases) and:

```bash
tar -xzf Grok_Bot_*_linux_x64.tar.gz && cd Grok_Bot_*_linux_x64
# chrome-sandbox requires setuid when not using --no-sandbox
sudo chown root:root payload/chrome-sandbox && sudo chmod 4755 payload/chrome-sandbox
./payload/grok-bot
```

## How it works
Manual repack of the current version:
```bash
gh workflow run auto-update.yml -f version=0.30.0   # on GitHub
scripts/repack-deb.sh                                # locally (requires curl, binutils/ar, tar, xz)
```

## Troubleshooting

- `chrome-sandbox` permission denied: run the `chown`/`chmod` above, or launch with `--no-sandbox`.
- On kernels that restrict unprivileged user namespaces without AppArmor (Ubuntu 24.04+), the app needs its AppArmor profile; the `.deb` ships one under `resources/apparmor-profile`. Fedora/Arch kernels don't restrict userns by default, which is why the repack doesn't install it.

## License

This repo does not contain Grok Bot binaries; artifacts are derived at build time from xAI's official Linux distribution. Grok Bot and Electron belong to their respective owners.
