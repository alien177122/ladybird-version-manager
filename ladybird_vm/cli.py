"""CLI for ladybird-version-manager."""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import urllib.request

ROOT = os.path.expanduser("~/.ladybird")
VERSIONS = os.path.join(ROOT, "versions")
CURRENT = os.path.join(ROOT, "current")

RELEASES_URL = "https://download.ladybird.org/releases.json"


def _fetch_releases():
    with urllib.request.urlopen(RELEASES_URL) as r:
        return json.load(r)["releases"]


def _installed():
    if not os.path.isdir(VERSIONS):
        return []
    return sorted(os.listdir(VERSIONS))


def cmd_list_remote(args):
    for rel in _fetch_releases()[:args.limit]:
        print(rel["version"], rel["published"])


def cmd_list(args):
    cur = _current_version()
    for v in _installed():
        mark = " (current)" if v == cur else ""
        print(f"{v}{mark}")


def _current_version():
    if os.path.islink(CURRENT):
        return os.path.basename(os.path.realpath(CURRENT))
    return None


def cmd_current(args):
    v = _current_version()
    print(v if v else "none")


def cmd_install(args):
    version = args.version
    os.makedirs(VERSIONS, exist_ok=True)
    dest = os.path.join(VERSIONS, version)
    if os.path.exists(dest):
        print(f"Already installed: {version}")
        return
    rels = _fetch_releases()
    rel = next((r for r in rels if r["version"] == version), None)
    if not rel:
        print(f"Version not found: {version}", file=sys.stderr)
        sys.exit(1)
    system = platform.system()
    if system == "Darwin":
        dl = next((d for d in rel["downloads"] if d["platform"] == "macOS" and d["architecture"] == "arm64"), None)
        if not dl:
            print("No macOS build", file=sys.stderr); sys.exit(1)
        dmg = os.path.join(ROOT, dl["name"])
        print(f"Downloading {dl['url']}")
        urllib.request.urlretrieve(dl["url"], dmg)
        mount = os.path.join(ROOT, "mnt")
        os.makedirs(mount, exist_ok=True)
        subprocess.run(["hdiutil", "attach", dmg, "-mountpoint", mount, "-nobrowse", "-quiet"], check=True)
        try:
            app_src = os.path.join(mount, "Ladybird.app")
            os.makedirs(dest, exist_ok=True)
            shutil.copytree(app_src, os.path.join(dest, "Ladybird.app"))
        finally:
            subprocess.run(["hdiutil", "detach", mount, "-quiet"], check=False)
        os.remove(dmg)
    elif system == "Linux":
        dl = next((d for d in rel["downloads"] if d["platform"] == "Linux" and d["architecture"] == "x86_64" and d["name"].endswith(".AppImage")), None)
        if not dl:
            print("No Linux AppImage", file=sys.stderr); sys.exit(1)
        os.makedirs(dest, exist_ok=True)
        appimage = os.path.join(dest, dl["name"])
        print(f"Downloading {dl['url']}")
        urllib.request.urlretrieve(dl["url"], appimage)
        os.chmod(appimage, 0o755)
    else:
        print(f"Unsupported OS: {system}", file=sys.stderr); sys.exit(1)
    print(f"Installed {version}")


def cmd_use(args):
    version = args.version
    dest = os.path.join(VERSIONS, version)
    if not os.path.exists(dest):
        print(f"Not installed: {version}", file=sys.stderr); sys.exit(1)
    if os.path.islink(CURRENT) or os.path.exists(CURRENT):
        if os.path.islink(CURRENT):
            os.remove(CURRENT)
        else:
            shutil.rmtree(CURRENT)
    os.symlink(dest, CURRENT)
    print(f"Now using {version}")
    print(f"Run: {os.path.join(CURRENT, 'Ladybird.app', 'Contents', 'MacOS', 'ladybird') if platform.system()=='Darwin' else os.path.join(CURRENT, '*.AppImage')}")


def cmd_uninstall(args):
    version = args.version
    dest = os.path.join(VERSIONS, version)
    if not os.path.exists(dest):
        print(f"Not installed: {version}", file=sys.stderr); sys.exit(1)
    if _current_version() == version:
        if os.path.islink(CURRENT):
            os.remove(CURRENT)
    shutil.rmtree(dest)
    print(f"Uninstalled {version}")


def main():
    p = argparse.ArgumentParser(prog="ladybird-vm", description="Ladybird version manager")
    sub = p.add_subparsers(dest="cmd", required=True)

    pl = sub.add_parser("list-remote", help="List available remote versions")
    pl.add_argument("--limit", type=int, default=10)
    pl.set_defaults(func=cmd_list_remote)

    sub.add_parser("list", help="List installed versions").set_defaults(func=cmd_list)
    sub.add_parser("current", help="Show current version").set_defaults(func=cmd_current)

    pi = sub.add_parser("install", help="Install a version")
    pi.add_argument("version")
    pi.set_defaults(func=cmd_install)

    pu = sub.add_parser("use", help="Switch to a version")
    pu.add_argument("version")
    pu.set_defaults(func=cmd_use)

    prm = sub.add_parser("uninstall", help="Uninstall a version")
    prm.add_argument("version")
    prm.set_defaults(func=cmd_uninstall)

    args = p.parse_args()
    os.makedirs(ROOT, exist_ok=True)
    try:
        args.func(args)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(1)


if __name__ == "__main__":
    main()
