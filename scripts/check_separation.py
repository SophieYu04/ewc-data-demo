#!/usr/bin/env python3
"""部署前檢查：確認 site/ 內沒有任何個人點數資料。失敗時回傳非 0，CI 會中止部署。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
PRIVATE = ROOT / "data" / "private" / "employees.json"
FORBIDDEN_FILES = ("employees", "point_lots", "transactions", "private")


def main():
    errors = []
    if not SITE.exists():
        sys.exit("site/ 不存在，請先執行 scripts/build_site.py")
    tokens = set()
    if PRIVATE.exists():
        for e in json.loads(PRIVATE.read_text("utf-8"))["employees"]:
            tokens.update([e["employee_id"], e["name"], e["email"]])
            tokens.update(l["lot_id"] for l in e["lots"])
            tokens.update(t["txn_id"] for t in e["transactions"])
    tokens.update(["points_balance", "balance_after", "lot_ids"])
    for f in SITE.rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(SITE).as_posix()
        if any(k in rel.lower() for k in FORBIDDEN_FILES):
            errors.append(f"禁止的檔案：{rel}")
            continue
        if f.suffix.lower() in {".html", ".json", ".csv", ".js", ".xml", ".txt", ".css"}:
            text = f.read_text("utf-8", errors="ignore")
            for tok in tokens:
                if tok in text:
                    errors.append(f"{rel} 含有個人資料字串：{tok}")
    if errors:
        print("❌ 資料分離檢查失敗：\n" + "\n".join(errors[:50]))
        sys.exit(1)
    print(f"✅ 資料分離檢查通過：site/ 共 {sum(1 for p in SITE.rglob('*') if p.is_file())} 個檔案，未含個人點數資料。")


if __name__ == "__main__":
    main()
