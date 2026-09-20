from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
files = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
ext = Counter(p.suffix.lower() or "<none>" for p in files)
large = [(p.relative_to(ROOT), p.stat().st_size) for p in files if p.stat().st_size > 1_000_000]
print("Repository health report")
print("Files:", len(files))
print("Extensions:", dict(ext))
print("Files >1MB:", len(large))
for p, n in large:
    print(f" - {p}: {n} bytes")
