"""Install or update the local Skill Discovery rules. No remote operations."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re

if __package__:
    from .preview import compare, render
    from .skill_pool import CLIENTS, STATE, catalog, codex_skills, installed_clients, inventory, match_catalog, publish
else:
    from preview import compare, render
    from skill_pool import CLIENTS, STATE, catalog, codex_skills, installed_clients, inventory, match_catalog, publish

START = "<!-- skill-advisor:start -->"
END = "<!-- skill-advisor:end -->"
GEMINI_HEADER = "---\ntrigger: always_on\ndescription: 主动推荐适合当前任务的技能，等用户选择后使用。\n---\n"


def locations(cli):
    cfg, _, _ = render(cli)
    top = Path(cfg["folder"]).expanduser()
    return Path(cfg["gate_file"]).expanduser(), top / "SKILL.md", top / "references/catalog.md"


def managed_files(cli):
    entry, advisor, view = locations(cli)
    return entry, advisor, view, view.with_name("match.md")


def targets(home, client, rules_only):
    if (home / STATE / "clients.json").exists():
        active = installed_clients(home)
    else:
        active = tuple(cli for cli in CLIENTS if locations(cli)[1].is_file())
    if client == "both" or (client is None and "antigravity" in active):
        return tuple(CLIENTS)
    if not rules_only and "antigravity" in active and client == "codex":
        raise ValueError("Gemini already has an advisor. Use --client both to preserve both clients.")
    return ("codex",)


def gate_bytes(old, gate, cli, *, existing, required):
    raw = old or b""
    text = raw.decode("utf-8")
    newline = "\r\n" if b"\r\n" in raw else "\n"
    if START not in text and END not in text:
        if required or existing:
            raise ValueError(f"{cli}: missing managed block or existing unowned skill-advisor files")
        if cli == "antigravity":
            if text.strip():
                raise ValueError("Unmanaged Gemini rule already exists; refusing to overwrite it")
            text = GEMINI_HEADER
        prefix = text + (newline if text and not text.endswith("\n") else "")
        suffix = newline
    else:
        if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
            raise ValueError(f"{cli}: invalid or duplicate managed block")
        prefix, suffix = text.partition(START)[0], text.partition(END)[2]
    return (prefix + START + newline + gate.replace("\n", newline) + newline + END + suffix).encode()


def allowed(home):
    state = home / STATE
    paths = {state / name for name in ("clients.json", "pool.json", "skill_pool.py")}
    for cli in CLIENTS:
        paths.update(managed_files(cli))
    return {p.relative_to(home).as_posix(): p for p in paths}


def current(path):
    return path.read_bytes() if path.exists() else None


def digest(data):
    return sha256(data).hexdigest() if data is not None else None


def snapshot(home, paths):
    original = {}
    for path in paths:
        if path.is_symlink() or not path.resolve().is_relative_to(home.resolve()):
            raise ValueError(f"Unsupported redirected target: {path.name}")
        original[path] = current(path)
    return original


def apply_files(home, previous, desired, validate):
    changed = [p for p, data in desired.items() if data != previous[p]]
    if not changed:
        validate()
        print("Already up to date.")
        return
    backup = home / STATE / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup.mkdir(parents=True, exist_ok=False)
    manifest = {}
    for path in changed:
        rel = path.relative_to(home).as_posix()
        old = previous[path]
        if old is not None:
            dest = backup / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(old)
        manifest[rel] = {"before": digest(old), "after": digest(desired[path])}
    (backup / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("Backup:", backup)
    written = []
    try:
        for path in changed:
            if current(path) != previous[path]:
                raise RuntimeError(f"Changed during update: {path.name}")
            if desired[path] is None:
                path.unlink()
            else:
                publish(path, desired[path])
            written.append(path)
        validate()
    except BaseException:
        for path in reversed(written):
            if current(path) != desired[path]:
                continue
            if previous[path] is None:
                path.unlink(missing_ok=True)
            else:
                publish(path, previous[path])
        raise
    return backup


def restore(name):
    """Restore only the fixed set of managed files, never overwrite later edits."""
    if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9]{6}", name):
        raise ValueError("Use the timestamp folder name, not a path")
    home = Path.home()
    backup = home / STATE / "backups" / name
    if not backup.resolve().is_relative_to(home.resolve()):
        raise ValueError("Unsupported redirected backup")
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    files = allowed(home)
    if not manifest or set(manifest) - files.keys():
        raise ValueError("Unexpected files in backup")
    previous = snapshot(home, [files[k] for k in manifest])
    desired = {}
    for rel, hashes in manifest.items():
        path = files[rel]
        if digest(previous[path]) != hashes["after"]:
            raise ValueError(f"Later change detected: {rel}. No files restored.")
        desired[path] = None if hashes["before"] is None else (backup / rel).read_bytes()
        if digest(desired[path]) != hashes["before"]:
            raise ValueError(f"Backup checksum mismatch: {rel}")
    return apply_files(home, previous, desired, lambda: None)


def install(*, rules_only=False, client=None):
    home = Path.home()
    state = home / STATE
    if os.environ.get("CODEX_HOME") and Path(os.environ["CODEX_HOME"]).resolve() != (home / ".codex").resolve():
        raise ValueError("This preview only manages the default ~/.codex location")
    selected = targets(home, client, rules_only)
    paths = [path for cli in selected for path in managed_files(cli)[:2 if rules_only else None]]
    if not rules_only:
        paths += [state / n for n in ("clients.json", "pool.json", "skill_pool.py")]
    previous = snapshot(home, paths)
    files = {}
    for cli in selected:
        entry, advisor, view, match = managed_files(cli)
        _, gate, flow = render(cli)
        if rules_only and previous[advisor] is None:
            raise ValueError(f"{cli}: --rules-only requires an installed advisor")
        files[entry] = gate_bytes(previous[entry], gate, cli,
                                  existing=advisor.exists() or view.exists() or match.exists(), required=rules_only)
        files[advisor] = (flow + "\n").encode()

    if rules_only:
        skills = json.loads((state / "pool.json").read_text(encoding="utf-8"))["skills"]
    else:
        rows = codex_skills(home)
        advisors = [s for s in rows if s["name"] == "skill-advisor"]
        if advisors and not any(s["enabled"] for s in advisors):
            raise ValueError("Skill Advisor is explicitly disabled in Codex")
        skills = inventory(home, rows)
        files[state / "clients.json"] = json.dumps({"clients": selected}).encode()
        files[state / "skill_pool.py"] = Path(__file__).with_name("skill_pool.py").read_bytes()
        files[state / "pool.json"] = json.dumps({"skills": skills}, ensure_ascii=False, indent=2).encode()
        for cli in selected:
            _, _, view, match = managed_files(cli)
            files[view] = catalog(skills, CLIENTS[cli][0]).encode()
            files[match] = match_catalog(skills, CLIENTS[cli][0]).encode()

    def verify():
        for cli in selected:
            compare(cli, skills, allow_legacy=rules_only)

    return apply_files(home, previous, files, verify)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write changes after backup")
    parser.add_argument("--client", choices=("codex", "both"), help="Fresh install defaults to Codex")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--rules-only", action="store_true", help="Keep the installed pool and watcher")
    group.add_argument("--restore", metavar="BACKUP", help="Restore a backup using the timestamp printed at install")
    args = parser.parse_args()
    if args.restore and args.client:
        parser.error("Restore follows the backup manifest; omit --client")
    try:
        if not args.apply:
            if args.restore:
                parser.error("Add --apply to restore")
            for cli in targets(Path.home(), args.client, args.rules_only):
                print(cli, *managed_files(cli)[:2 if args.rules_only else None], sep="\n  ")
            if not args.rules_only:
                print(Path.home() / STATE)
            print("Preview only. To install, add --apply.")
        elif args.restore:
            restore(args.restore)
        else:
            install(rules_only=args.rules_only, client=args.client)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"Skill Discovery: {exc}\n")


if __name__ == "__main__":
    main()
