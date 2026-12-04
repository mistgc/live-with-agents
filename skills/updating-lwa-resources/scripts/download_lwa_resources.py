#!/usr/bin/env python3
"""Download a live-with-agents snapshot into an isolated temporary directory.

This script does exactly one job: produce a clean snapshot of the
live-with-agents repository for the AGENT to compare against a project. It does
not compare resources, decide what changed, apply updates, or clean anything
up. Resource comparison and update judgment belong to the agent, because local
customizations, renames, third-party collections, and partial installs do not
fit a fixed diff script.

The snapshot is a shallow git clone (with submodules, because third-party
skills live in submodules) at the requested version. After recording the source
commit and submodule SHAs, the clone's `.git` metadata and the source repo's
own `.agents/` development wiring are removed, so the agent sees plain resource
files. A `.lwa-download.json` marker records provenance; the companion
cleanup_lwa_download.py requires that marker before deleting anything.

Safety boundaries:
  * the destination must be new, and must live under either the system temp
    directory or <project>/.agents/local/tmp/;
  * the expected version is verified against the snapshot's `.lwa-version`, so a
    moving branch cannot be mistaken for the requested release;
  * the script never writes outside the destination;
  * the script never deletes a pre-existing directory.

Usage:
  python download_lwa_resources.py --version 0.2.0
  python download_lwa_resources.py --version 0.2.0 --dest .agents/local/tmp/lwa-0.2.0
  python download_lwa_resources.py --version 0.2.0 --project /path/to/project --json

Dependencies: Python 3.8+, git, stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO_URL = "https://github.com/mistgc/live-with-agents.git"
VERSION_FILE = ".lwa-version"
MARKER_NAME = ".lwa-download.json"
MARKER_SCHEMA = "lwa-download/v1"
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?$")
IGNORE_DIRS = {".git", "__pycache__"}
IGNORE_FILES = {".DS_Store"}


def eprint(*args) -> None:
    print(*args, file=sys.stderr)


def norm(value: Path) -> str:
    return os.path.normcase(os.path.abspath(str(value)))


def is_under(path: Path, parent: Path) -> bool:
    """True when path is the same as, or below, parent."""
    try:
        return os.path.commonpath([norm(path), norm(parent)]) == norm(parent)
    except ValueError:
        # Different drives on Windows.
        return False


def is_link_like(path: Path) -> bool:
    """True for symlinks and Windows junctions/reparse points."""
    try:
        info = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(info.st_mode):
        return True
    if os.name == "nt":
        attrs = getattr(info, "st_file_attributes", 0)
        flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        return bool(attrs & flag)
    return False


def remove_link(path: Path) -> None:
    """Remove a symlink or junction without touching its target."""
    try:
        os.unlink(path)
    except (OSError, IsADirectoryError):
        # Windows directory symlinks and junctions are removed with rmdir.
        os.rmdir(path)


def force_unlink(path: Path) -> None:
    try:
        path.unlink()
    except PermissionError:
        # Git pack files are read-only on Windows.
        os.chmod(path, stat.S_IWRITE)
        path.unlink()


def remove_path(path: Path) -> None:
    """Remove a path without following symlinks, tolerating read-only files."""
    if is_link_like(path):
        remove_link(path)
        return
    if path.is_dir():
        with os.scandir(path) as entries:
            children = [Path(entry.path) for entry in entries]
        for child in children:
            remove_path(child)
        try:
            path.rmdir()
        except PermissionError:
            os.chmod(path, stat.S_IWRITE)
            path.rmdir()
        return
    if path.exists():
        force_unlink(path)


def cleanup_partial(path: Path) -> None:
    """Best-effort removal of a snapshot this run created."""
    try:
        remove_path(path)
    except OSError as exc:
        eprint("WARNING: could not remove partial snapshot %s: %s" % (path, exc))


def allowed_roots(project: Path) -> list:
    roots = [Path(tempfile.gettempdir()).resolve()]
    # /tmp is the conventional temp dir on POSIX; on macOS it resolves under
    # /private, outside tempfile.gettempdir(). On Windows, a leading / maps to
    # the current drive, so do not add it there.
    if os.name != "nt":
        tmp = Path("/tmp")
        if tmp.is_dir():
            roots.append(tmp.resolve())
    roots.append((project / ".agents" / "local" / "tmp").resolve())
    # Drop duplicates while preserving order.
    seen = set()
    unique = []
    for root in roots:
        key = norm(root)
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


def git_ignored(project: Path, path: Path):
    """Return True/False when git can decide, None when git is unavailable."""
    try:
        result = subprocess.run(
            ["git", "-C", str(project), "check-ignore", "-q", str(path)],
            check=False,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.returncode == 0


def run_git(args: list, timeout: int) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def git_error(result: subprocess.CompletedProcess) -> str:
    detail = (result.stderr or result.stdout or "").strip()
    return detail or ("git exited with code %d" % result.returncode)


def tag_exists(repo_url: str, tag: str, timeout: int) -> bool:
    try:
        result = run_git(
            ["ls-remote", "--exit-code", "--tags", repo_url, "refs/tags/%s" % tag],
            timeout,
        )
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0


def resolve_ref(repo_url: str, version: str, explicit_ref: str, timeout: int):
    """Return (ref, how). ref=None means the remote default branch."""
    if explicit_ref:
        return explicit_ref, "explicit --ref"
    for tag in ("v%s" % version, version):
        if tag_exists(repo_url, tag, timeout):
            return tag, "release tag"
    return None, "default branch (no v%s tag found)" % version


def read_version(snapshot: Path) -> str:
    path = snapshot / VERSION_FILE
    if not path.is_file():
        raise ValueError("snapshot has no %s file" % VERSION_FILE)
    value = path.read_text(encoding="utf-8", errors="replace").strip()
    if not value:
        raise ValueError("%s is empty" % VERSION_FILE)
    if not VERSION_RE.match(value):
        raise ValueError(
            "%s is not a plain semantic version: %r" % (VERSION_FILE, value)
        )
    return value


def submodule_status(snapshot: Path, timeout: int) -> list:
    try:
        result = run_git(
            ["-C", str(snapshot), "submodule", "status", "--recursive"], timeout
        )
    except subprocess.TimeoutExpired:
        return []
    if result.returncode != 0:
        return []
    items = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        status = line[0]
        parts = line[1:].strip().split(maxsplit=2)
        if len(parts) >= 2:
            items.append(
                {
                    "status": status,
                    "commit": parts[0],
                    "path": parts[1],
                }
            )
    return items


def strip_metadata(snapshot: Path) -> None:
    """Remove .git metadata and the source repo's own .agents/ dev wiring."""
    for dirpath, dirnames, filenames in os.walk(snapshot, topdown=True, followlinks=False):
        for name in list(dirnames):
            if name in IGNORE_DIRS:
                remove_path(Path(dirpath) / name)
                dirnames.remove(name)
        for name in list(filenames):
            if name in IGNORE_FILES:
                try:
                    (Path(dirpath) / name).unlink()
                except OSError:
                    pass
            elif name == ".git":
                try:
                    (Path(dirpath) / name).unlink()
                except OSError:
                    pass
    # `.agents/` in the source repository is development wiring (relative
    # symlinks/shims into skills/), not an installable resource.
    agents = snapshot / ".agents"
    if agents.exists() or is_link_like(agents):
        remove_path(agents)


def tree_stats(root: Path) -> tuple:
    files = 0
    dirs = 0
    links = 0
    total = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in list(dirnames):
            path = Path(dirpath) / name
            if is_link_like(path):
                links += 1
                dirnames.remove(name)
            else:
                dirs += 1
        for name in filenames:
            path = Path(dirpath) / name
            if is_link_like(path):
                links += 1
                continue
            files += 1
            try:
                total += path.stat().st_size
            except OSError:
                pass
    return files, dirs, links, total


def human_size(value: int) -> str:
    units = ("B", "KiB", "MiB", "GiB")
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return "%.1f %s" % (amount, unit) if unit != "B" else "%d B" % value
        amount /= 1024.0
    return "%d B" % value


def choose_destination(args, project: Path, version: str) -> Path:
    if args.dest:
        raw = Path(args.dest).expanduser()
        if not raw.is_absolute():
            raw = Path.cwd() / raw
        if is_link_like(raw):
            raise SystemExit(
                "ERROR: destination is a symlink/junction; refusing to write\n"
                "       through it: %s" % raw
            )
        dest = raw.resolve()
    else:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        dest = Path(tempfile.gettempdir()) / ("lwa-%s-%s" % (version, stamp))
    dest = dest.resolve()

    roots = allowed_roots(project)
    if not any(is_under(dest, root) and norm(dest) != norm(root) for root in roots):
        raise SystemExit(
            "ERROR: destination must be strictly under the system temp dir or\n"
            "       <project>/.agents/local/tmp/. Allowed roots:\n%s\n"
            "       Refusing to write to: %s"
            % ("\n".join("         - %s" % root for root in roots), dest)
        )

    if dest.exists() or is_link_like(dest):
        raise SystemExit(
            "ERROR: destination already exists: %s\n"
            "       This script never reuses or overwrites a directory. Choose a\n"
            "       new timestamped path, or remove the old snapshot with\n"
            "       cleanup_lwa_download.py first." % dest
        )

    local_tmp = (project / ".agents" / "local" / "tmp").resolve()
    if is_under(dest, local_tmp):
        ignored = git_ignored(project, dest)
        if ignored is False:
            eprint(
                "WARNING: %s is not git-ignored. The snapshot could pollute the\n"
                "         project's git status. Prefer the system temp dir, or\n"
                "         fix .gitignore before using a project-local temp path."
                % dest
            )
        elif ignored is None:
            eprint(
                "WARNING: could not verify that %s is git-ignored (git is\n"
                "         unavailable). Prefer the system temp dir." % dest
            )
    return dest


def print_summary(summary: dict) -> None:
    print("Downloaded live-with-agents %s" % summary["resolved_version"])
    print("Destination: %s" % summary["destination"])
    print("Ref        : %s (%s)" % (summary["ref"], summary["ref_kind"]))
    print("Commit     : %s" % summary["commit"])
    print(
        "Contents   : %d files, %d dirs, %d links, %s"
        % (
            summary["files"],
            summary["dirs"],
            summary["links"],
            human_size(summary["bytes"]),
        )
    )
    if summary["submodules_skipped"]:
        print("Submodules : SKIPPED (third-party skills are NOT in this snapshot)")
    else:
        print("Submodules : %d recorded" % len(summary["submodules"]))
    print("Marker     : %s" % (Path(summary["destination"]) / MARKER_NAME))
    print()
    print("Next: have the agent compare the project against this snapshot.")
    print("      Cleanup is separate and destructive:")
    print(
        "      python cleanup_lwa_download.py --path %s --project %s"
        % (summary["destination"], summary["project"])
    )


def parse_args(argv: list):
    parser = argparse.ArgumentParser(
        description=(
            "Download a live-with-agents snapshot into an isolated temp directory. "
            "This script does not compare or apply resources."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--version",
        required=True,
        help="expected live-with-agents version (for example 0.2.0)",
    )
    parser.add_argument(
        "--dest",
        help=(
            "new destination directory; default: a timestamped directory under "
            "the system temp dir"
        ),
    )
    parser.add_argument(
        "--project",
        type=Path,
        default=Path.cwd(),
        help=(
            "project root, used to allow <project>/.agents/local/tmp/ and to "
            "verify it is git-ignored (default: current directory)"
        ),
    )
    parser.add_argument(
        "--ref",
        help=(
            "explicit branch or tag to clone (default: v<version> tag if it "
            "exists, otherwise the remote default branch)"
        ),
    )
    parser.add_argument(
        "--repo-url",
        default=REPO_URL,
        help="repository URL (default: the official live-with-agents repo)",
    )
    parser.add_argument(
        "--skip-submodules",
        action="store_true",
        help=(
            "do not fetch third-party submodules; use only when the project has "
            "no third-party skills"
        ),
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=900,
        help="git network timeout in seconds (default: 900)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print a machine-readable summary instead of the human summary",
    )
    return parser.parse_args(argv)


def main(argv: list) -> int:
    args = parse_args(argv)
    version = args.version.strip()
    if not VERSION_RE.match(version):
        print("ERROR: --version is not a plain semantic version: %r" % version)
        return 2
    if args.timeout < 1:
        print("ERROR: --timeout must be positive")
        return 2

    project = args.project.expanduser().resolve()
    if not project.is_dir():
        print("ERROR: project directory does not exist: %s" % project)
        return 2

    try:
        dest = choose_destination(args, project, version)
    except SystemExit as exc:
        print(exc)
        return 2

    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print("ERROR: cannot create the destination parent: %s" % exc)
        return 2

    ref, ref_kind = resolve_ref(args.repo_url, version, args.ref, args.timeout)
    clone = ["clone", "--depth", "1", "--single-branch"]
    if ref:
        clone.extend(["--branch", ref])
    if not args.skip_submodules:
        clone.extend(["--recurse-submodules", "--shallow-submodules"])
    clone.extend([args.repo_url, str(dest)])

    if not args.json:
        print("Source : %s" % args.repo_url)
        print("Version: %s" % version)
        print("Ref    : %s (%s)" % (ref or "HEAD", ref_kind))
        print("Target : %s" % dest)
        print()
        print("Cloning...")

    try:
        result = run_git(clone, args.timeout)
    except subprocess.TimeoutExpired:
        cleanup_partial(dest)
        print("ERROR: git clone timed out after %d seconds" % args.timeout)
        return 1
    except OSError as exc:
        cleanup_partial(dest)
        print("ERROR: cannot run git: %s" % exc)
        return 1

    if result.returncode != 0:
        cleanup_partial(dest)
        detail = git_error(result)
        print("ERROR: git clone failed:")
        print(detail)
        if not args.skip_submodules and "submodule" in detail.lower():
            print()
            print(
                "If the failure is in a third-party submodule and this project has\n"
                "no third-party skills, retry with --skip-submodules."
            )
        return 1

    if not (dest / "skills").is_dir():
        cleanup_partial(dest)
        print("ERROR: snapshot has no skills/ directory; is this live-with-agents?")
        return 1

    try:
        actual_version = read_version(dest)
    except (OSError, ValueError) as exc:
        cleanup_partial(dest)
        print("ERROR: %s" % exc)
        return 1

    if actual_version != version:
        actual_ref = ref or "the default branch"
        cleanup_partial(dest)
        print(
            "ERROR: version mismatch: requested %s, but %s reports %s.\n"
            "       The remote may have moved, or the tag does not match\n"
            "       .lwa-version. Re-run the version check and try again."
            % (version, actual_ref, actual_version)
        )
        return 1

    commit = ""
    try:
        result = run_git(["-C", str(dest), "rev-parse", "HEAD"], args.timeout)
        if result.returncode == 0:
            commit = result.stdout.strip()
    except subprocess.TimeoutExpired:
        pass

    submodules = []
    if not args.skip_submodules:
        submodules = submodule_status(dest, args.timeout)
        missing = [item for item in submodules if item["status"] == "-"]
        if missing:
            cleanup_partial(dest)
            print("ERROR: these submodules were not initialized:")
            for item in missing:
                print("  - %s" % item["path"])
            print("       Third-party skills would be missing from the snapshot.")
            return 1

    strip_metadata(dest)

    files, dirs, links, total = tree_stats(dest)
    summary = {
        "schema": MARKER_SCHEMA,
        "source": args.repo_url,
        "destination": str(dest.resolve()),
        "project": str(project),
        "requested_version": version,
        "resolved_version": actual_version,
        "ref": ref or "HEAD",
        "ref_kind": ref_kind,
        "commit": commit,
        "downloaded_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "submodules": submodules,
        "submodules_skipped": bool(args.skip_submodules),
        "files": files,
        "dirs": dirs,
        "links": links,
        "bytes": total,
    }
    marker = dest / MARKER_NAME
    try:
        marker.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        cleanup_partial(dest)
        print("ERROR: cannot write %s: %s" % (marker, exc))
        return 1

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print()
        print_summary(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
