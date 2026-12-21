"""Preview the shared templates or compare them with a local installation. No writes."""
import argparse
import json
import re
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "rules"


def read(name):
    return (RULES / name).read_text(encoding="utf-8").strip()


def render(cli):
    client = json.loads(read("clients.json"))[cli]
    folder = client["folder"]
    gate = read("gate.md").format(
        advisor=f"`{folder}/SKILL.md`",
        catalog=f"`{folder}/references/catalog.md`",
    )
    body = read("advisor.md.in").format(cli=cli, **client)
    return client, gate, body


def compare(cli, skills=None):
    """Check deployed prompts and the catalog against this user's actual skills."""
    if __package__:
        from .skill_pool import STATE, catalog
    else:
        from skill_pool import STATE, catalog
    if skills is None:
        skills = json.loads((Path.home() / STATE / "pool.json").read_text(encoding="utf-8"))["skills"]
    client, expected, advisor = render(cli)
    top = Path(client["folder"]).expanduser()
    gate = Path(client["gate_file"]).expanduser().read_text(encoding="utf-8-sig")
    start, end = "<!-- skill-advisor:start -->", "<!-- skill-advisor:end -->"
    if gate.count(start) != 1 or gate.count(end) != 1:
        raise ValueError(f"{cli} 入口标记缺失或重复")
    failures = []
    if gate.partition(start)[2].partition(end)[0].strip() != expected:
        failures.append("入口规则")
    if (top / "SKILL.md").read_text(encoding="utf-8-sig").strip() != advisor:
        failures.append("推荐流程")
    content = (top / "references/catalog.md").read_text(encoding="utf-8-sig")
    source = "codex" if cli == "codex" else "gemini"
    if content != catalog(skills, source):
        failures.append("目录与共享池不一致")
    lines = content.splitlines()
    names = re.findall(r"^- \*\*([^*]+)\*\*:", "\n".join(lines), re.M)
    manual = {name for name, skill in skills.items() if skill["manual"]}
    if len(names) != len(set(names)):
        failures.append("目录重名")
    missing = manual - set(names)
    if missing:
        failures.append(f"缺少手动项 {sorted(missing)}")
    if "skill-advisor" in names:
        failures.append("目录包含推荐器本身")
    if failures:
        raise ValueError(f"{cli} 与仓库不同：{'、'.join(failures)}")
    print(f"{cli} 入口、流程、目录一致，共 {len(names)} 项，其中手动 {len(manual)} 项")
    return set(names)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=("codex", "antigravity", "both", "installed"))
    parser.add_argument("--compare", action="store_true", help="Read local files for comparison only")
    args = parser.parse_args()
    catalogs = {}
    if args.compare:
        from skill_pool import STATE, codex_skills, inventory
        home = Path.home()
        skills = inventory(home, codex_skills(home))
        if json.loads((home / STATE / "pool.json").read_text(encoding="utf-8"))["skills"] != skills:
            raise ValueError("技能池与当前安装或启用状态不一致")
    selected = ["codex", "antigravity"] if args.client == "both" else [args.client]
    if args.client == "installed":
        from skill_pool import installed_clients
        selected = installed_clients(Path.home())
    for which in selected:
        if args.compare:
            catalogs[which] = compare(which, skills)
        else:
            config, gate_text, skill_text = render(which)
            print(config["gate_file"], gate_text, config["folder"] + "/SKILL.md", skill_text, sep="\n\n")
    if len(catalogs) == 2 and catalogs["codex"] != catalogs["antigravity"]:
        raise ValueError("两端技能名单不同，请核对同步范围")
