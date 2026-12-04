#!/usr/bin/env python3
"""Clean up a live-with-agents download snapshot - dry-run by default.

This is the ONLY destructive script in the updating-lwa-resources skill, and it
is deliberately narrow. It deletes one download snapshot created by
download_lwa_resources.py; it never deletes project resources, backups, version
markers, or arbitrary directories.

Refusals (exit 2):
  * the path is not a directory, is a symlink/junction, or is a protected path
    (filesystem root, home, project root, .agents, .agents/skills, .agents/local,
    .agents/local/tmp, the current directory, or an ancestor of any of these);
  * the path is not strictly under the system temp dir or
    <project>/.agents/local/tmp/;
  * the path has no valid .lwa-download.json marker, or the marker's
    `destination` does not match the path (moved/forged snapshot);
  * the path contains the project or the current directory.

Without --yes, the script prints the full scope and deletes NOTHING. With
--yes, it prints the same scope and then removes only that directory, without
following symlinks.

Usage:
  python cleanup_lwa_download.py --path /tmp/lwa-0.2.0-20261204T120000Z
  python cleanup_lwa_download.py --path /tmp/lwa-0.2.0-20261204T120000Z --yes
  python cleanup_lwa_download.py --path .agents/local/tmp/lwa-0.2.0-... \
      --project /path/to/project

Dependencies: Python 3.8+, stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
import tempfile
from pathlib import Path

MARKER_NAME = ".lwa-download.json"
MARKER_SCHEMA = "lwa-download/v1"


def norm(value: Path) -> str:
    return os.path.normcase(os.path.abspath(str(value)))


def is_under(path: Path, parent: Path) -> bool:
    try:
        return os.path.commonpath([norm(path), norm(parent)]) == norm(parent)
    except ValueError:
        return False


def is_link_like(path: Path) -> bool:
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
    except FileNotFoundError:
        pass
    except PermissionError:
        # Git pack files are read-only on Windows.
        os.chmod(path, stat.S_IWRITE)
        path.unlink()


def safe_remove(path: Path) -> None:
    """Remove a tree without following symlinks or junctions."""
    if is_link_like(path):
        remove_link(path)
        return
    if path.is_dir():
        with os.scandir(path) as entries:
            children = [Path(entry.path) for entry in entries]
        for child in children:
            safe_remove(child)
        try:
            path.rmdir()
        except PermissionError:
            os.chmod(path, stat.S_IWRITE)
            path.rmdir()
        return
    force_unlink(path)


def human_size(value: int) -> str:
    units = ("B", "KiB", "MiB", "GiB")
    amount = float(value)
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            return "%.1f %s" % (amount, unit) if unit != "B" else "%d B" % value
        amount /= 1024.0
    return "%d B" % value


def allowed_roots(project: Path) -> list:
    roots = [Path(tempfile.gettempdir()).resolve()]
    if os.name != "nt":
        tmp = Path("/tmp")
        if tmp.is_dir():
            roots.append(tmp.resolve())
    roots.append((project / ".agents" / "local" / "tmp").resolve())
    seen = set()
    unique = []
    for root in roots:
        key = norm(root)
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


def protected_reason(path: Path, project: Path):
    """Return a reason string when path must never be deleted."""
    resolved = path.resolve()
    cwd = Path.cwd().resolve()
    home = Path.home().resolve()
    project = project.resolve()

    protected = {
        Path(resolved.anchor).resolve(),
        home,
        project,
        (project / ".agents").resolve(),
        (project / ".agents" / "skills").resolve(),
        (project / ".agents" / "local").resolve(),
        (project / ".agents" / "local" / "tmp").resolve(),
        Path(tempfile.gettempdir()).resolve(),
    }
    if os.name != "nt":
        protected.add(Path("/tmp").resolve())
    for item in protected:
        if norm(resolved) == norm(item):
            return "protected path: %s" % item

    if is_under(cwd, resolved):
        return "path contains the current directory: %s" % cwd
    if is_under(project, resolved):
        return "path contains the project: %s" % project
    return None


def load_marker(path: Path) -> dict:
    marker_path = path / MARKER_NAME
    if is_link_like(marker_path):
        raise ValueError("marker is a symlink/junction, refusing: %s" % marker_path)
    if not marker_path.is_file():
        raise ValueError(
            "missing %s; this is not a verified LWA download snapshot" % MARKER_NAME
        )
    try:
        data = json.loads(marker_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError) as exc:
        raise ValueError("cannot read marker %s: %s" % (marker_path, exc))
    if not isinstance(data, dict):
        raise ValueError("marker is not a JSON object: %s" % marker_path)
    if data.get("schema") != MARKER_SCHEMA:
        raise ValueError(
            "marker schema is %r, expected %r" % (data.get("schema"), MARKER_SCHEMA)
        )
    destination = data.get("destination")
    if not isinstance(destination, str) or not os.path.isabs(destination):
        raise ValueError("marker has no absolute destination: %s" % marker_path)
    if norm(Path(destination)) != norm(path):
        raise ValueError(
            "marker destination does not match this path:\n"
            "  marker: %s\n  path  : %s\n"
            "The snapshot may have been moved. Refusing to delete it; remove it\n"
            "manually only after inspecting it." % (destination, path)
        )
    return data


def scan_tree(root: Path) -> dict:
    """Count entries below root without following symlinks."""
    stats = {"files": 0, "dirs": 0, "links": 0, "bytes": 0}
    with os.scandir(root) as entries:
        for entry in entries:
            path = Path(entry.path)
            if is_link_like(path):
                stats["links"] += 1
            elif entry.is_dir(follow_symlinks=False):
                stats["dirs"] += 1
                child = scan_tree(path)
                for key in stats:
                    stats[key] += child[key]
            else:
                stats["files"] += 1
                try:
                    stats["bytes"] += entry.stat(follow_symlinks=False).st_size
                except OSError:
                    pass
    return stats


def top_level(path: Path) -> list:
    items = []
    with os.scandir(path) as entries:
        for entry in entries:
            entry_path = Path(entry.path)
            if is_link_like(entry_path):
                items.append(
                    {"name": entry.name, "kind": "link", "files": 0, "dirs": 0, "bytes": 0}
                )
            elif entry.is_dir(follow_symlinks=False):
                stats = scan_tree(entry_path)
                items.append({"name": entry.name, "kind": "dir", **stats})
            else:
                try:
                    size = entry.stat(follow_symlinks=False).st_size
                except OSError:
                    size = 0
                items.append(
                    {
                        "name": entry.name,
                        "kind": "file",
                        "files": 1,
                        "dirs": 0,
                        "bytes": size,
                    }
                )
    items.sort(key=lambda item: item["name"].lower())
    return items


def plural(count: int, word: str) -> str:
    return "%d %s%s" % (count, word, "" if count == 1 else "s")


def format_item(item: dict) -> str:
    if item["kind"] == "link":
        return "%s (link)" % item["name"]
    if item["kind"] == "file":
        return "%s (%s)" % (item["name"], human_size(item["bytes"]))
    return "%s/ (%s, %s, %s)" % (
        item["name"],
        plural(item["files"], "file"),
        plural(item["dirs"], "dir"),
        human_size(item["bytes"]),
    )


def build_scope(path: Path, project: Path, marker: dict, deleted: bool) -> dict:
    stats = scan_tree(path)
    items = top_level(path)
    projects = [project]
    marker_project = marker.get("project")
    if isinstance(marker_project, str) and os.path.isabs(marker_project):
        recorded = Path(marker_project)
        if norm(recorded) != norm(project):
            projects.append(recorded)
    will_not_touch = []
    for item in projects:
        will_not_touch.extend(
            [
                str((item / ".agents" / "skills").resolve()),
                str(
                    (
                        item
                        / ".agents"
                        / "skills"
                        / "updating-lwa-resources"
                        / ".lwa-version"
                    ).resolve()
                ),
                str(
                    (
                        item
                        / "skills"
                        / "updating-lwa-resources"
                        / ".lwa-version"
                    ).resolve()
                ),
                str((item / ".agents" / "skills" / ".lwa-update-backup").resolve()),
            ]
        )
    return {
        "dry_run": not deleted,
        "deleted": deleted,
        "path": str(path),
        "marker": marker,
        "contents": stats,
        "top_level": items,
        "will_delete": str(path),
        "will_not_touch": will_not_touch,
    }


def print_scope(scope: dict, deleting: bool = False) -> None:
    marker = scope["marker"]
    stats = scope["contents"]
    if deleting:
        title = "CONFIRMED - deleting"
    elif scope["deleted"]:
        title = "DELETED"
    else:
        title = "DRY RUN - nothing deleted"
    print("Cleanup scope (%s)" % title)
    print("  Path        : %s" % scope["path"])
    print("  Marker      : %s" % marker.get("schema", "?"))
    print(
        "  Version     : %s (requested %s)"
        % (marker.get("resolved_version", "?"), marker.get("requested_version", "?"))
    )
    print("  Commit      : %s" % marker.get("commit", "?"))
    print("  Downloaded  : %s" % marker.get("downloaded_at", "?"))
    print(
        "  Contents    : %s, %s, %s, %s"
        % (
            plural(stats["files"], "file"),
            plural(stats["dirs"], "dir"),
            plural(stats["links"], "link"),
            human_size(stats["bytes"]),
        )
    )
    print("  Top-level   :")
    if not scope["top_level"]:
        print("    (empty)")
    for item in scope["top_level"]:
        print("    - %s" % format_item(item))
    print()
    print("  Will delete ONLY: %s" % scope["will_delete"])
    print("  Will NOT touch:")
    for item in scope["will_not_touch"]:
        print("    - %s" % item)
    print()
    if deleting:
        print("  This exact directory will now be deleted.")
    elif scope["deleted"]:
        print("  Deleted the snapshot above. Project resources and backups are untouched.")
    else:
        print("  Nothing was deleted.")
        print(
            "  To delete, re-run with --yes ONLY after the user explicitly confirms\n"
            "  this exact path and the scope above."
        )


def parse_args(argv: list):
    parser = argparse.ArgumentParser(
        description=(
            "Clean up one live-with-agents download snapshot. Dry-run by default; "
            "--yes is required to delete."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--path",
        required=True,
        help="download snapshot directory created by download_lwa_resources.py",
    )
    parser.add_argument(
        "--project",
        type=Path,
        default=Path.cwd(),
        help="project root, used for allowed/protected path checks (default: current directory)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="actually delete; without this flag the script only prints the scope",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print a machine-readable scope instead of the human output",
    )
    return parser.parse_args(argv)


def main(argv: list) -> int:
    args = parse_args(argv)
    project = args.project.expanduser().resolve()
    if not project.is_dir():
        print("ERROR: project directory does not exist: %s" % project)
        return 2

    raw_path = Path(args.path).expanduser()
    if not raw_path.is_absolute():
        raw_path = Path.cwd() / raw_path
    # Check the path the user named before resolving it: deleting the target of
    # a symlink the user pointed at is not what "delete this path" means.
    if is_link_like(raw_path):
        print(
            "ERROR: refusing to delete a symlink/junction: %s\n"
            "       Inspect it and remove only the link manually if that is what\n"
            "       you intended." % raw_path
        )
        return 2
    path = raw_path.resolve()

    if not path.exists():
        print("ERROR: path does not exist: %s" % path)
        return 2
    if not path.is_dir():
        print("ERROR: not a directory: %s" % path)
        return 2

    roots = allowed_roots(project)
    if not any(is_under(path, root) and norm(path) != norm(root) for root in roots):
        print(
            "ERROR: refusing to delete a directory outside the allowed temp roots.\n"
            "       Allowed roots:\n%s\n"
            "       Path: %s"
            % ("\n".join("         - %s" % root for root in roots), path)
        )
        return 2

    reason = protected_reason(path, project)
    if reason:
        print("ERROR: refusing to delete %s\n       %s" % (path, reason))
        return 2

    try:
        marker = load_marker(path)
    except ValueError as exc:
        print("ERROR: %s" % exc)
        return 2

    # Build the scope before deleting. It is the same scope printed in dry-run,
    # so a confirmed dry-run and the --yes run refer to the same tree.
    scope = build_scope(path, project, marker, deleted=False)
    if not args.yes:
        if args.json:
            print(json.dumps(scope, indent=2))
        else:
            print_scope(scope)
        return 0

    scope["dry_run"] = False
    if not args.json:
        print_scope(scope, deleting=True)
        print()
        print("Deleting the snapshot above...")

    try:
        safe_remove(path)
    except OSError as exc:
        print("ERROR: cleanup failed: %s" % exc)
        print("       Remaining path: %s" % path)
        print("       Inspect it and remove it manually if appropriate.")
        return 1

    if path.exists() or is_link_like(path):
        print("ERROR: path still exists after cleanup: %s" % path)
        return 1

    scope["deleted"] = True
    if args.json:
        print(json.dumps(scope, indent=2))
    else:
        print("Cleanup complete: %s" % path)
        print("Project resources and backups were not touched.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
