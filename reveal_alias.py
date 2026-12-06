"""把報表中的 HMAC 短代號查回真實姓名（只能在持有密鑰與原始 JSON 的本機執行）。

HMAC 是單向函數，無法直接「解密」；做法是用同一把密鑰把原始 JSON 裡
每位球員重新算一次代號，再比對。

用法:
    python reveal_alias.py                    # 列出全部對照表（依同場次數排序）
    python reveal_alias.py P-3F9A1C P-0B12CD  # 只查指定代號
    python reveal_alias.py --csv alias_map.csv  # 匯出 CSV（已列入 .gitignore）

預設讀取 my_match_history/*.json；也可用 --src 指定其他 JSON 檔或資料夾。
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from generate_report import ROOT, alias_for, fix_text, load_key


def iter_players(paths):
    """逐一產出 (id, fullName, duprId)，每場每位球員一次。"""
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for m in data.get("hits", []):
            for t in m.get("teams", []):
                for slot in ("player1", "player2"):
                    p = t.get(slot)
                    if p and p.get("id") is not None:
                        yield p["id"], fix_text(p.get("fullName") or "?").strip(), p.get("duprId")


def collect(src):
    src = Path(src)
    paths = sorted(src.glob("*.json")) if src.is_dir() else [src]
    if not paths:
        sys.exit(f"找不到 JSON：{src}")
    info, count = {}, Counter()
    for pid, name, dupr in iter_players(paths):
        info[pid] = (name, dupr)
        count[pid] += 1
    return info, count


def main():
    ap = argparse.ArgumentParser(description="HMAC 代號 → 真實姓名")
    ap.add_argument("aliases", nargs="*", help="要查詢的代號，例如 P-3F9A1C（不分大小寫）")
    ap.add_argument("--src", default=ROOT / "my_match_history", help="原始 JSON 檔或資料夾")
    ap.add_argument("--csv", metavar="FILE", help="匯出完整對照表 CSV")
    args = ap.parse_args()

    key = load_key()
    info, count = collect(args.src)
    rows = sorted(
        ((alias_for(pid, key), name, dupr or "", pid, count[pid]) for pid, (name, dupr) in info.items()),
        key=lambda r: (-r[4], r[0]),
    )

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["alias", "fullName", "duprId", "playerId", "matches"])
            w.writerows(rows)
        print(f"已匯出 {args.csv}（{len(rows)} 人）")
        return

    if args.aliases:
        wanted = {a.strip().upper() for a in args.aliases}
        rows = [r for r in rows if r[0] in wanted]
        for miss in sorted(wanted - {r[0] for r in rows}):
            print(f"{miss}\t（查無此代號：密鑰不同或不在這批 JSON 中）")

    for alias, name, dupr, pid, n in rows:
        print(f"{alias}\t{name}\t{dupr}\t{n} 場")


if __name__ == "__main__":
    main()
