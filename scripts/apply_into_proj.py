#!/usr/bin/env python3
"""Apply live-with-agents resources into a project's local agent directory.

Runbook: docs/apply-into-proj.md. It is read directly from the repository and
is not itself an installable skill.

The source checkout is scanned; resource names are not hardcoded. Today the only
resource kind is Skills: every directory containing SKILL.md under skills/
(self-authored) or awesome-skills/*/skills/ (third-party collections).

Target: <project>/.agents/skills/<skill-name>/
Default profile: self-authored skills not marked manual-only
(disable-model-invocation: true). Third-party skills under awesome-skills/
are never installed by default: when they are discovered but not selected,
the installer prints a notice listing them and how to opt in. Install them
only when the user explicitly asks (--profile third-party or --skills).

`.lwa-version` inside the installed updating-lwa-resources skill directory is
the project marker. It is ignored when comparing skill content; after a clean
apply or update the installer writes the source checkout's root `.lwa-version`
into that marker so the skill can detect stale resources. `--link` mode does
not write the marker.

Profiles (discovered dynamically):
  recommended   self-authored skills that are not manual-only
  all           all self-authored skills
  third-party   skills under awesome-skills/*/skills/
  everything    all discovered skills

Examples:
  python scripts/apply_into_proj.py --project ../my-app --list
  python scripts/apply_into_proj.py --project ../my-app --dry-run
  python scripts/apply_into_proj.py --project ../my-app
  python scripts/apply_into_proj.py --project ../my-app --profile all
  python scripts/apply_into_proj.py --project ../my-app --profile third-party
  python scripts/apply_into_proj.py --project ../my-app --skills skill-a,skill-b

Dependencies: Python 3.8+, stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

REPO_URL = "https://github.com/mistgc/live-with-agents.git"
SCRIPT_ROOT = Path(__file__).resolve().parent.parent
TARGET_REL = Path(".agents") / "skills"
BACKUP_REL = TARGET_REL / ".apply-into-proj-backup"
MANIFEST_NAME = ".apply-into-proj.json"
SCHEMA = "apply-into-proj/v1"
PROFILE_NAMES = ("recommended", "all", "third-party", "everything")
IGNORE_DIRS = {"__pycache__", ".git"}
IGNORE_FILES = {".DS_Store", ".lwa-version"}
VERSION_FILE = ".lwa-version"
UPDATE_SKILL = "updating-lwa-resources"
VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
BUNDLED_PREFIXES = ("references/", "scripts/", "assets/")


@dataclass(frozen=True)
class Skill:
    name: str
    path: Path
    collection: str  # "self" or a third-party collection directory name
    manual: bool

    @property
    def label(self) -> str:
        return "%s/%s" % (self.collection, self.name)


def strip_scalar(value: str) -> str:
    """Strip whitespace and one layer of YAML quotes from a scalar value."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def read_frontmatter(skill_dir: Path) -> dict:
    """Read top-level scalar fields of SKILL.md frontmatter.

    A deliberately small YAML-subset reader: the repository's skills use
    one-line scalar values, so no external YAML dependency is needed.
    """
    skill_md = skill_dir / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md does not start with '---'")
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise ValueError("SKILL.md frontmatter has no closing '---'")
    fields = {}
    for line in lines[1:end]:
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            fields[match.group(1)] = strip_scalar(match.group(2))
    return fields


def is_true(value: str) -> bool:
    return str(value).strip().lower() in ("true", "yes", "1")


def is_under(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def discover_skill_dirs(root: Path) -> list:
    """Find top-level skill directories under root by scanning for SKILL.md.

    A nested SKILL.md is treated as a bundled resource of the outer skill, not
    as another installable skill.
    """
    if not root.is_dir():
        return []
    found = []
    for skill_md in root.rglob("SKILL.md"):
        rel_parts = skill_md.relative_to(root).parts
        if any(part in IGNORE_DIRS or part.startswith(".") for part in rel_parts[:-1]):
            continue
        found.append(skill_md)
    found.sort(key=lambda path: (len(path.parts), str(path)))
    accepted = []
    for skill_md in found:
        if any(is_under(skill_md, outer.parent) for outer in accepted):
            continue
        accepted.append(skill_md)
    return [skill_md.parent for skill_md in accepted]


def load_skills(source_root: Path):
    """Scan the source checkout for skills. No names are hardcoded."""
    roots = []
    self_root = source_root / "skills"
    if self_root.is_dir():
        roots.append((self_root, "self"))
    third_party_root = source_root / "awesome-skills"
    if third_party_root.is_dir():
        for collection_dir in sorted(third_party_root.iterdir()):
            skills_dir = collection_dir / "skills"
            if skills_dir.is_dir():
                roots.append((skills_dir, collection_dir.name))

    skills = {}
    errors = []
    for root, collection in roots:
        for skill_dir in discover_skill_dirs(root):
            fields = {}
            try:
                fields = read_frontmatter(skill_dir)
            except (OSError, ValueError):
                # Validation reports the malformed frontmatter if selected.
                pass
            name = fields.get("name") or skill_dir.name
            manual = is_true(fields.get("disable-model-invocation", ""))
            skill = Skill(name=name, path=skill_dir, collection=collection, manual=manual)
            if name in skills:
                errors.append(
                    "duplicate skill name %r: %s and %s"
                    % (name, skills[name].path, skill.path)
                )
                continue
            skills[name] = skill
    return skills, errors


def select_profile(skills: dict, profile: str):
    values = list(skills.values())
    if profile == "recommended":
        return sorted(
            (skill for skill in values if skill.collection == "self" and not skill.manual),
            key=lambda skill: skill.name,
        )
    if profile == "all":
        return sorted(
            (skill for skill in values if skill.collection == "self"),
            key=lambda skill: skill.name,
        )
    if profile == "third-party":
        return sorted(
            (skill for skill in values if skill.collection != "self"),
            key=lambda skill: skill.name,
        )
    if profile == "everything":
        return sorted(values, key=lambda skill: skill.name)
    raise ValueError("unknown profile %r" % profile)


def validate_bundled_links(skill_dir: Path) -> list:
    """Check markdown links to references/, scripts/, assets/ inside a skill."""
    errors = []
    skill_md = skill_dir / "SKILL.md"
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return ["cannot read SKILL.md: %s" % exc]

    for raw_target in re.findall(r"\]\(([^)]+)\)", text):
        target = raw_target.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1].strip()
        if not target or target.startswith(("#", "/", "http://", "https://", "mailto:")):
            continue
        target = target.split()[0].split("#", 1)[0].split("?", 1)[0]
        if target.startswith("./"):
            target = target[2:]
        if not target.startswith(BUNDLED_PREFIXES):
            continue
        candidate = (skill_dir / target).resolve()
        if not is_under(candidate, skill_dir.resolve()):
            errors.append("bundled link escapes skill directory: %s" % target)
        elif not candidate.exists():
            errors.append("broken bundled link: %s" % target)
    return errors


def validate_skill(skill_dir: Path, expected_name: str) -> list:
    """Return a list of validation errors (empty means valid)."""
    errors = []
    if not skill_dir.is_dir():
        return ["not a directory: %s" % skill_dir]
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return ["missing SKILL.md"]
    try:
        fields = read_frontmatter(skill_dir)
    except (OSError, ValueError) as exc:
        return ["cannot read frontmatter: %s" % exc]

    name = fields.get("name", "")
    description = fields.get("description", "")
    if not name:
        errors.append("missing 'name'")
    elif len(name) > 64:
        errors.append("name is %d chars (max 64)" % len(name))
    elif not NAME_RE.match(name):
        errors.append("invalid name %r (lowercase letters, digits, hyphens only)" % name)
    elif name != expected_name:
        errors.append("name %r does not match directory %r" % (name, expected_name))
    if not description:
        errors.append("missing 'description'")
    elif len(description) > 1024:
        errors.append("description is %d chars (max 1024)" % len(description))

    errors.extend(validate_bundled_links(skill_dir))
    return errors


def tree_snapshot(root: Path) -> dict:
    """Map relative path -> bytes, skipping generated/cache files."""
    files = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [name for name in dirnames if name not in IGNORE_DIRS]
        for filename in filenames:
            if filename in IGNORE_FILES or filename.endswith(".pyc"):
                continue
            path = Path(dirpath) / filename
            rel = path.relative_to(root).as_posix()
            files[rel] = path.read_bytes()
    return files


def same_tree(left: Path, right: Path) -> bool:
    try:
        return tree_snapshot(left) == tree_snapshot(right)
    except OSError:
        return False


def same_link_target(link: Path, source: Path) -> bool:
    try:
        return Path(os.path.realpath(link)) == Path(os.path.realpath(source))
    except OSError:
        return False


def is_link_like(path: Path) -> bool:
    """True for symlinks and Windows junctions/reparse points."""
    if path.is_symlink():
        return True
    if os.name == "nt":
        try:
            attrs = os.lstat(path).st_file_attributes
        except (OSError, AttributeError):
            return False
        return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return False


def remove_path(path: Path) -> None:
    if is_link_like(path):
        # os.rmdir removes a Windows junction/directory symlink without
        # touching its target; unlink removes a file symlink (and works for
        # directory symlinks on POSIX).
        if path.is_dir():
            try:
                os.rmdir(path)
                return
            except OSError:
                pass
        path.unlink()
    elif path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def copy_skill(source: Path, target: Path) -> None:
    """Copy a skill directory atomically enough to avoid half-written applies."""
    staging = target.parent / ("." + target.name + ".apply-tmp")
    if staging.is_symlink() or staging.exists():
        remove_path(staging)
    shutil.copytree(
        source,
        staging,
        ignore=shutil.ignore_patterns(*sorted(IGNORE_DIRS), *sorted(IGNORE_FILES), "*.pyc"),
    )
    if target.is_symlink() or target.exists():
        remove_path(target)
    staging.replace(target)


def link_skill(source: Path, target: Path) -> None:
    try:
        relative = os.path.relpath(str(source), str(target.parent))
    except ValueError:
        # Windows cannot express a relative link across drives.
        relative = str(source)
    try:
        os.symlink(relative, str(target), target_is_directory=True)
        return
    except OSError as exc:
        if os.name != "nt":
            raise OSError(
                "cannot create symlink %s -> %s (%s); use copy mode instead"
                % (target, source, exc)
            )
    # Windows symlinks need Developer Mode/admin; a junction does not.
    result = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(target), str(source.resolve())],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "unknown error").strip()
        raise OSError(
            "cannot create link %s -> %s (%s); use copy mode instead"
            % (target, source, detail)
        )


def backup_skill(target: Path, backup_root: Path) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = backup_root / timestamp / target.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(target), str(destination))
    return destination


def read_source_version(source_root: Path):
    """Read the plain MAJOR.MINOR.PATCH version from the source checkout."""
    path = source_root / VERSION_FILE
    if not path.is_file():
        return None
    try:
        version = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not VERSION_RE.fullmatch(version):
        return None
    return version


def sync_lwa_marker(target_root: Path, version: str) -> str:
    """Write the project marker into the installed update skill.

    Returns one of: written, unchanged, missing, link, bad-marker.
    """
    skill_dir = target_root / UPDATE_SKILL
    if is_link_like(skill_dir):
        return "link"
    if not (skill_dir / "SKILL.md").is_file():
        return "missing"
    marker = skill_dir / VERSION_FILE
    if is_link_like(marker) or marker.is_dir():
        return "bad-marker"
    current = None
    if marker.is_file():
        try:
            current = marker.read_text(encoding="utf-8").strip()
        except OSError:
            current = None
    if current == version:
        return "unchanged"
    marker.write_text(version + "\n", encoding="utf-8")
    return "written"


def git_value(source: Path, *args: str):
    try:
        result = subprocess.run(
            ["git", "-C", str(source), *args],
            check=False,
            capture_output=True,
            text=True,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def parse_names(raw: str) -> list:
    names = []
    for part in raw.split(","):
        name = part.strip()
        if name and name not in names:
            names.append(name)
    return names


def write_manifest(target_root: Path, source_root: Path, current_names, profile: str) -> str:
    commit = git_value(source_root, "rev-parse", "HEAD")
    remote = git_value(source_root, "remote", "get-url", "origin") or REPO_URL
    manifest_path = target_root / MANIFEST_NAME

    old = None
    if manifest_path.is_file():
        try:
            old = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            old = None
    old_names = old.get("skills", []) if isinstance(old, dict) else []
    if not isinstance(old_names, list):
        old_names = []

    # Keep resources applied in an earlier pass (e.g. recommended then
    # third-party), but drop entries whose directories no longer exist.
    candidates = set(old_names) | set(current_names)
    present = sorted(
        name for name in candidates if (target_root / name / "SKILL.md").is_file()
    )

    if (
        old
        and old.get("source") == remote
        and old.get("commit") == commit
        and old.get("profile") == profile
        and sorted(old.get("skills", [])) == present
    ):
        return "unchanged"

    data = {
        "schema": SCHEMA,
        "source": remote,
        "commit": commit,
        "applied_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "profile": profile,
        "skills": present,
    }
    manifest_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return "written"


def print_catalog(skills: dict, source_root: Path) -> None:
    print("Source : %s" % source_root)
    if not skills:
        print("No skills discovered.")
        return
    collections = {}
    for skill in sorted(skills.values(), key=lambda item: item.name):
        collections.setdefault(skill.collection, []).append(skill)
    for collection, items in sorted(collections.items()):
        title = "Self-authored" if collection == "self" else collection
        print("\n%s (%d):" % (title, len(items)))
        for skill in items:
            marker = "manual-only" if skill.manual else "auto"
            print("  %-32s %s" % (skill.name, marker))
    print("\nProfiles:")
    for profile in PROFILE_NAMES:
        selected = select_profile(skills, profile)
        print(
            "  %-12s (%d): %s"
            % (profile, len(selected), ", ".join(skill.name for skill in selected))
        )
    if any(skill.collection != "self" for skill in skills.values()):
        print("\nNote: third-party skills under awesome-skills/ are NOT installed by default.")
        print("      Install them only when the user explicitly asks, with --profile third-party.")


def print_third_party_notice(skills: dict, selected) -> None:
    """Remind the user that third-party skills were skipped by default."""
    third_party = sorted(
        (skill for skill in skills.values() if skill.collection != "self"),
        key=lambda item: item.name,
    )
    if not third_party:
        return
    selected_names = {skill.name for skill in selected}
    if any(skill.name in selected_names for skill in third_party):
        return
    print("Note   : third-party skills under awesome-skills/ are NOT installed by default")
    print("         skipped: %s" % ", ".join(skill.name for skill in third_party))
    print(
        "         Install them with --profile third-party only when the user explicitly asks."
    )
    print()


def parse_args(argv: list):
    parser = argparse.ArgumentParser(
        description="Apply live-with-agents resources into <project>/.agents/skills/.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=SCRIPT_ROOT,
        help="live-with-agents checkout (default: this script's repo)",
    )
    parser.add_argument(
        "--project",
        type=Path,
        default=Path.cwd(),
        help="target project root (default: current directory)",
    )
    parser.add_argument(
        "--profile",
        choices=PROFILE_NAMES,
        default="recommended",
        help="dynamic skill set to apply (default: recommended)",
    )
    parser.add_argument(
        "--skills",
        help="comma-separated exact skill names from --list; overrides --profile",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list discovered skills and profiles, then exit",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="validate the selected skills already present in the project",
    )
    parser.add_argument(
        "--link",
        action="store_true",
        help="symlink each skill instead of copying it (development use)",
    )
    parser.add_argument(
        "--update",
        action="store_true",
        help="replace differing skills, after backing them up",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="report actions without writing anything",
    )
    parser.add_argument(
        "--no-manifest",
        action="store_true",
        help="do not write .agents/skills/.apply-into-proj.json",
    )
    return parser.parse_args(argv)


def main(argv: list) -> int:
    args = parse_args(argv)
    source_root = args.source.expanduser().resolve()
    project_root = args.project.expanduser().resolve()

    skills, discovery_errors = load_skills(source_root)
    if discovery_errors:
        print("ERROR: source skill discovery failed:")
        for error in discovery_errors:
            print("  - %s" % error)
        return 1
    if not skills:
        print("ERROR: no skills found under %s" % source_root)
        return 1

    if args.list:
        print_catalog(skills, source_root)
        return 0

    if not project_root.is_dir():
        print("ERROR: project directory does not exist: %s" % project_root)
        return 1
    if source_root == project_root and not args.check:
        print(
            "Nothing to do: this is the live-with-agents repo itself. Its\n"
            ".agents/skills/ entries already point at skills/.\n"
            "Run this tool against a consuming project instead."
        )
        return 0

    if args.skills:
        names = parse_names(args.skills)
        profile = "custom"
        if not names:
            print("ERROR: --skills was empty")
            return 1
        unknown = [name for name in names if name not in skills]
        if unknown:
            print("ERROR: unknown skill(s): %s" % ", ".join(unknown))
            print("Available skills: %s" % ", ".join(sorted(skills)))
            return 1
        selected = [skills[name] for name in names]
    else:
        profile = args.profile
        selected = select_profile(skills, profile)

    if not selected:
        print("ERROR: profile %r selected no skills" % profile)
        return 1

    if not args.check:
        source_errors = []
        for skill in selected:
            for error in validate_skill(skill.path, skill.name):
                source_errors.append("%s: %s" % (skill.label, error))
        if source_errors:
            print("ERROR: source skill(s) failed validation; nothing was applied:")
            for error in source_errors:
                print("  - %s" % error)
            return 1

    target_root = project_root / TARGET_REL
    selected_names = {skill.name for skill in selected}
    lwa_version = (
        read_source_version(source_root) if UPDATE_SKILL in selected_names else None
    )

    if args.check:
        print("Project: %s" % project_root)
        print("Target : %s" % target_root)
        print("Profile: %s" % profile)
        print()
        if not target_root.is_dir():
            print("ERROR: target skills directory does not exist: %s" % target_root)
            return 1
        invalid = 0
        for skill in selected:
            skill_dir = target_root / skill.name
            if not skill_dir.is_dir():
                print("MISSING  %s" % skill.name)
                invalid += 1
                continue
            errors = validate_skill(skill_dir, skill.name)
            if errors:
                invalid += 1
                print("INVALID  %s" % skill.name)
                for error in errors:
                    print("  - %s" % error)
            else:
                print("OK       %s" % skill.name)
        print()
        print("Summary: %d/%d skills valid" % (len(selected) - invalid, len(selected)))
        return 1 if invalid else 0

    commit = git_value(source_root, "rev-parse", "--short", "HEAD")
    print("Source : %s%s" % (source_root, " (%s)" % commit if commit else ""))
    print("Project: %s" % project_root)
    print("Target : %s" % target_root)
    print("Profile: %s (%d skills)" % (profile, len(selected)))
    if args.dry_run:
        print("Mode   : dry-run (no files will be written)")
    print()
    print_third_party_notice(skills, selected)

    if not args.dry_run:
        try:
            target_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            print("ERROR: cannot create %s: %s" % (target_root, exc))
            return 1

    actions = {"applied": [], "updated": [], "unchanged": [], "conflict": [], "error": []}

    for skill in selected:
        target = target_root / skill.name
        exists = target.is_symlink() or target.exists()
        try:
            if exists:
                if args.link:
                    identical = same_link_target(target, skill.path)
                else:
                    identical = target.is_dir() and same_tree(skill.path, target)

                if identical:
                    actions["unchanged"].append(skill.name)
                    print("unchanged  %s" % skill.name)
                    continue

                if not args.update:
                    actions["conflict"].append(skill.name)
                    print(
                        "CONFLICT   %s (exists and differs; use --update to replace)"
                        % skill.name
                    )
                    continue

                if args.dry_run:
                    actions["updated"].append(skill.name)
                    print("would update  %s (existing copy would be backed up)" % skill.name)
                    continue

                backup = backup_skill(target, project_root / BACKUP_REL)
                try:
                    if args.link:
                        link_skill(skill.path, target)
                    else:
                        copy_skill(skill.path, target)
                        # Preserve the existing project marker across the
                        # replacement as a fallback; a clean run rewrites it
                        # from the source .lwa-version below.
                        marker = backup / VERSION_FILE
                        if is_link_like(marker):
                            print(
                                "WARNING: %s marker is a symlink; not preserving it"
                                % skill.name
                            )
                        elif marker.is_file():
                            shutil.copy2(marker, target / VERSION_FILE)
                except (OSError, ValueError):
                    # Do not leave the project without the skill it had before.
                    try:
                        if target.is_symlink() or target.exists():
                            remove_path(target)
                        shutil.move(str(backup), str(target))
                    except OSError:
                        pass
                    raise
                actions["updated"].append(skill.name)
                print("updated    %s (old copy: %s)" % (skill.name, backup))
                continue

            if args.dry_run:
                actions["applied"].append(skill.name)
                print("would apply  %s" % skill.name)
                continue

            if args.link:
                link_skill(skill.path, target)
            else:
                copy_skill(skill.path, target)
            actions["applied"].append(skill.name)
            print("applied    %s" % skill.name)
        except (OSError, ValueError) as exc:
            actions["error"].append(skill.name)
            print("ERROR      %s: %s" % (skill.name, exc))

    print()
    validation_errors = []
    if not args.dry_run:
        for skill in selected:
            if skill.name in actions["conflict"] or skill.name in actions["error"]:
                continue
            for error in validate_skill(target_root / skill.name, skill.name):
                validation_errors.append("%s: %s" % (skill.name, error))

    if validation_errors:
        print("Validation failed:")
        for error in validation_errors:
            print("  - %s" % error)
    elif not args.dry_run:
        checked = len(selected) - len(actions["conflict"]) - len(actions["error"])
        print("Validation: %d/%d skills OK" % (checked, len(selected)))

    if (
        not args.dry_run
        and not args.no_manifest
        and not actions["conflict"]
        and not actions["error"]
        and not validation_errors
    ):
        try:
            manifest_state = write_manifest(
                target_root,
                source_root,
                [skill.name for skill in selected],
                profile,
            )
            print("Manifest: %s (%s)" % (target_root / MANIFEST_NAME, manifest_state))
        except OSError as exc:
            print("WARNING: could not write manifest: %s" % exc)

    if UPDATE_SKILL in selected_names:
        marker_path = target_root / UPDATE_SKILL / VERSION_FILE
        if lwa_version is None:
            print(
                "WARNING: source %s is missing or malformed; %s was not written"
                % (VERSION_FILE, marker_path)
            )
        elif actions["conflict"] or actions["error"] or validation_errors:
            print(
                "Marker: %s not updated (resolve conflicts/errors first)"
                % marker_path
            )
        elif args.dry_run:
            print("Marker: %s (would write %s)" % (marker_path, lwa_version))
        else:
            try:
                state = sync_lwa_marker(target_root, lwa_version)
            except OSError as exc:
                print("WARNING: could not write marker %s: %s" % (marker_path, exc))
            else:
                if state in ("written", "unchanged"):
                    print("Marker: %s (%s, %s)" % (marker_path, lwa_version, state))
                elif state == "link":
                    print(
                        "WARNING: %s is a link; not writing marker into a linked checkout"
                        % (target_root / UPDATE_SKILL)
                    )
                elif state == "bad-marker":
                    print(
                        "WARNING: %s is not a regular file; not overwriting marker"
                        % marker_path
                    )
                else:
                    print(
                        "WARNING: %s is missing; marker was not written"
                        % (target_root / UPDATE_SKILL)
                    )

    print()
    print(
        "Summary: %d applied, %d updated, %d unchanged, %d conflict, %d error"
        % (
            len(actions["applied"]),
            len(actions["updated"]),
            len(actions["unchanged"]),
            len(actions["conflict"]),
            len(actions["error"]),
        )
    )

    if actions["conflict"]:
        print(
            "Conflicts were left untouched. Re-run with --update to back up and\n"
            "replace them, or resolve the differences manually."
        )
    if actions["error"] or validation_errors:
        return 1
    if actions["conflict"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
