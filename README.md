# dupr-analysis
dupr-analysis

## 去識別化（搭檔／對手代號）

`generate_report.py` 會把搭檔與對手的姓名換成 HMAC 短代號（例如 `P-6C6986`），HTML 裡不會出現真名、duprId 或 DUPR 內部 id。

- 密鑰：環境變數 `DUPR_ALIAS_KEY`，沒有的話讀 `.alias_key`；兩者都沒有時會自動產生 `.alias_key`（已加入 `.gitignore`，請自行備份）。
- 查回真名：`python reveal_alias.py`（全部列出）、`python reveal_alias.py P-6C6986`（查指定代號）、`python reveal_alias.py --csv alias_map.csv`（匯出 CSV）。
