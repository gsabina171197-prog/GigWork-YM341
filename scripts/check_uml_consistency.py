"""UML diyagramları ile kaynak kodun tutarlılığını denetler (CI'da çalışır).

Kontroller:
  * Sınıf diyagramları  : her sınıf adı kodda `class <Ad>` olarak, her metot `def <ad>` olarak bulunmalı.
  * Durum diyagramları  : her durum adı kodda (enum değeri olarak) geçmeli.
  * Sıra diyagramları   : mesajlardaki metot çağrıları kodda `def <ad>` olarak bulunmalı.
  * ER diyagramları     : her varlık db/schema.sql içinde `CREATE TABLE` olarak tanımlı olmalı.

Kullanım:  python scripts/check_uml_consistency.py      (kök dizinden)
Çıkış kodu 0 = tutarlı, 1 = uyumsuzluk var.
"""
from __future__ import annotations

import glob
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIAGRAMS = os.path.join(ROOT, "docs", "diagrams")


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def load_code() -> str:
    files = glob.glob(os.path.join(ROOT, "backend", "app", "**", "*.py"), recursive=True)
    return "\n".join(read(f) for f in files)


def decode(text: str) -> str:
    # Mermaid karakter kodları (#95; → _) ve not metinlerini kaldır
    text = re.sub(r"#(\d+);", lambda m: chr(int(m.group(1))), text)
    text = re.sub(r'note for .*', "", text)
    return html.unescape(text)


def check_class(text: str, code: str) -> list[str]:
    problems = []
    for name in set(re.findall(r"class\s+(\w+)", text)) | set(re.findall(r"(\w+)\s*<\|--", text)) | set(re.findall(r"<\|--\s*(\w+)", text)):
        if not re.search(rf"^class\s+{name}\b", code, re.M):
            problems.append(f"sınıf bulunamadı: {name}")
    for meth in set(re.findall(r"[+\-#]\s*(\w+)\s*\(", text)):
        if not re.search(rf"def\s+{meth}\b", code):
            problems.append(f"metot bulunamadı: {meth}()")
    return problems


def check_state(text: str, code: str) -> list[str]:
    states = set(re.findall(r"^\s*(\w+)\s*-->", text, re.M)) | set(re.findall(r"-->\s*(\w+)", text))
    return [f"durum bulunamadı: {s}" for s in sorted(states) if not re.search(rf"\b{s}\b", code)]


def check_sequence(text: str, code: str) -> list[str]:
    calls = set(re.findall(r"-[->]+[+-]?\s*\w+\s*:\s*(\w+)\(", text))
    return [f"çağrı bulunamadı: {m}()" for m in sorted(calls) if not re.search(rf"def\s+{m}\b", code)]


def check_er(text: str, schema: str) -> list[str]:
    entities = set(re.findall(r"^\s*(\w+)\s*\{", text, re.M))
    return [f"tablo bulunamadı: {e}" for e in sorted(entities)
            if not re.search(rf"create\s+table\s+(if\s+not\s+exists\s+)?{e.lower()}\b", schema)]


def main() -> int:
    code = load_code()
    schema = read(os.path.join(ROOT, "db", "schema.sql")).lower()
    failed = False
    for path in sorted(glob.glob(os.path.join(DIAGRAMS, "*.mmd"))):
        text = decode(read(path))
        kind = text.strip().split()[0] if text.strip() else ""
        checker = {"classDiagram": check_class, "stateDiagram-v2": check_state, "stateDiagram": check_state,
                   "sequenceDiagram": check_sequence, "erDiagram": check_er}.get(kind)
        if checker is None:
            continue
        problems = checker(text, schema if kind == "erDiagram" else code)
        status = "OK " if not problems else "HATA"
        print(f"[{status}] {os.path.basename(path)}")
        for p in problems:
            print(f"        - {p}")
        failed |= bool(problems)
    print("Sonuç:", "diyagramlar kodla tutarlı" if not failed else "uyumsuzluk bulundu")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
