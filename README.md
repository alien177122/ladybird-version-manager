# ladybird-version-manager

Install and switch between [Ladybird](https://ladybird.org) versions, like `nvm` for Node.

## Install

```bash
pip install ladybird-version-manager
```

## Commands

```bash
ladybird-vm list-remote --limit 5   # available versions
ladybird-vm install 2026.49.1       # download + install
ladybird-vm list                   # installed
ladybird-vm use 2026.49.1          # switch
ladybird-vm current                # show active
ladybird-vm uninstall 2026.48.0
```

Versions are stored in `~/.ladybird/versions/`. On macOS downloads the dmg and copies `Ladybird.app`; on Linux downloads the AppImage.

## License

BSD-2-Clause.
EOF