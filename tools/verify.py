"""Check the distributed templates and links offline, without inspecting any user home."""
import json
from pathlib import Path
import re
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]


def verify(root):
    for path in ("VERSION", "README.md", "install.ps1", "tools/skill_pool.py", "tools/demo.py",
                 "tools/preview.py", "tools/install_pool.py", "tools/watch_pool.ps1",
                 "LICENSE", "LICENSES/Skill-Advisor-MIT.txt", "requirements.txt"):
        if not (root / path).is_file():
            raise ValueError(f"Missing {path}")
    rules = root / "rules"
    if {p.name for p in rules.iterdir()} != {"clients.json", "gate.md", "advisor.md.in"}:
        raise ValueError("Only the client map and templates belong in rules/")
    clients = json.loads((rules / "clients.json").read_text(encoding="utf-8"))
    if set(clients) != {"codex", "antigravity"}:
        raise ValueError("Invalid client map")
    for cli, config in clients.items():
        folder = config["folder"]
        if any(not path.startswith("~/") or ".." in path.split("/")
               for path in (folder, config["gate_file"])):
            raise ValueError("Client paths must use the current user's home")
        catalog = f"{folder}/references/match.md"
        gate = (rules / "gate.md").read_text(encoding="utf-8").format(
            advisor=f"{folder}/SKILL.md", catalog=catalog, ask=config["ask"])
        flow = (rules / "advisor.md.in").read_text(encoding="utf-8").format(cli=cli, **config)
        if catalog not in gate or config["client"] not in flow:
            raise ValueError(f"Invalid recommendation template for {cli}")
    docs = [*root.glob("*.md"), *(root / "docs").rglob("*.md")]
    count = 0
    for doc in docs:
        for url in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
            if url.startswith(("https://", "http://", "#")):
                continue
            path = (doc.parent / unquote(url.split("#")[0])).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"Invalid link in {doc.name}: {url}")
            count += 1
    print(f"Source and {len(clients)} client templates verified. {count} local links checked.")


if __name__ == "__main__":
    verify(ROOT)
