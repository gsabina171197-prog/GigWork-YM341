#!/usr/bin/env python3
"""GitHub görev takibini kurar: etiketler, kilometre taşları (fazlar) ve iş paketi issue'ları.

Kullanım (repo kökünde, `gh auth login` yapılmış olmalı):
    python scripts/github_setup.py --map OGR1=<github_kullanici_adiniz>
    python scripts/github_setup.py --dry-run      # sadece ne yapacağını yazdırır

Issue'lar size atanır; her PR açıklamasında "Closes #N" yazarak ilgili issue kapatılır.
"""
import argparse
import json
import subprocess
from pathlib import Path


def gh(*args, dry=False):
    print("gh", " ".join(args))
    if not dry:
        subprocess.run(["gh", *args], check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", nargs="*", default=[], help="OGR1=github_kullanici …")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    owners = dict(m.split("=", 1) for m in a.map)
    data = json.loads((Path(__file__).parent / "issues.json").read_text(encoding="utf-8"))

    for lb in data["labels"]:
        gh("label", "create", lb["name"], "--color", lb["color"], "--description", lb["description"], "--force", dry=a.dry_run)
    for ms in data["milestones"]:
        gh("api", "repos/{owner}/{repo}/milestones", "-f", f"title={ms['title']}", "-f", f"due_on={ms['due_on']}", dry=a.dry_run)
    for it in data["issues"]:
        args = ["issue", "create", "--title", it["title"], "--body", it["body"], "--milestone", it["milestone"]]
        for lb in it["labels"]:
            args += ["--label", lb]
        if it["owner"] in owners:
            args += ["--assignee", owners[it["owner"]]]
        gh(*args, dry=a.dry_run)
    print("\nSonraki adım: GitHub > Projects > New project (Board) oluşturup issue'ları ekleyin.")


if __name__ == "__main__":
    main()
