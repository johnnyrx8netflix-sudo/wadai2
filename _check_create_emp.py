from pathlib import Path

for p in list(Path("staff_hub").rglob("*.py")) + list(Path("staff_hub/templates").rglob("*.html")):
    txt = p.read_text(encoding="utf-8", errors="ignore")
    if "def employee_create" in txt or "新規入社" in txt:
        print("=== FILE:", p)
        lines = txt.splitlines()
        for i, l in enumerate(lines, 1):
            if any(k in l for k in ["def employee_create", "employee_create", "新規入社", "emp.", "emp "]):
                s = max(1, i - 3)
                e = min(len(lines), i + 8)
                print(f"-- line {i} --")
                for j in range(s, e + 1):
                    print(f"{j:4d}: {lines[j-1][:160]}")