# DUPR 對戰紀錄 原始 JSON 結構重點

```text
{
  playerId, type: "DOUBLES", total, count,
  hits: [                         # 每一筆 = 一場比賽（預設新到舊）
    {
      matchId, eventDate, created, eventName / league, clubName, venue, matchSource,
      noOfGames,
      teams: [                    # 兩隊，自己不一定在 teams[0]
        {
          player1 / player2: { id, fullName, duprId, postMatchRating: { singles, doubles } },
          game1..game5,           # 該隊各局得分，-1 表示沒有這局
          winner: true/false,
          preMatchRatingAndImpact: {
            preMatchDoubleRatingPlayer1 / 2,     # 賽前雙打評分
            matchDoubleRatingImpactPlayer1 / 2   # 本場評分變化
          }
        }, ...
      ]
    }
  ]
}
```

## 一、整理步驟（`generate_report.py`）

1. **讀檔**：使用 `encoding="utf-8-sig"`（PowerShell 匯出的檔案可能帶 BOM）。
2. **找出自己的隊伍**：用 `playerId` 比對兩隊的 `player1` / `player2` 的 `id`，決定 `mine`（我方）與 `opp`（對方），並找出自己是 player1 還是 player2，另一位就是搭檔。
   - ⚠️ 自己不一定在 `teams[0]`（本資料 51 場在隊 1、35 場在隊 2）。
3. **球員資訊**：每位球員取出
   - `pre`＝`preMatchDoubleRatingPlayerN`（賽前評分）
   - `impact`＝`matchDoubleRatingImpactPlayerN`（本場評分變化）
   - `post`＝`postMatchRating.doubles`（賽後評分）
   - 注意 `N` 對應的是該球員在隊內的位置（player1 → 1，player2 → 2）。
4. **比分**：`game1..game5` 中，雙方都 `>= 0` 的局才算有效，存成 `[[我方, 對方], ...]`。
5. **勝負**：取我方隊伍的 `winner`。
6. **修正中文亂碼**（見下方「踩雷紀錄」）。
7. **排序**：由舊到新，同一天內以評分銜接排序（見下方）。
8. **精簡輸出**：只保留報表需要的欄位（不保留 `imageUrl`，那是會過期的簽名網址），以 JSON 嵌入模板。
   - 嵌入時把 `</` 換成 `<\/`，避免資料中的字串提前結束 `<script>`。

## 二、踩雷紀錄 ⚠️

### 1. 中文亂碼（mojibake）
JSON 內的中文長得像 `è¥¿æ\x9d¾DUPR`，原因是 UTF-8 位元組被當成 Latin-1 解碼後再存檔。修正方式：

```python
def fix_text(s):
    try:
        return s.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s   # 本來就正常的字串原樣保留
```
套用於：賽事名稱、俱樂部、地點、球員姓名。

### 2. 同一天的比賽順序不可靠
`created` 時間戳記常常同一秒寫入多場，順序與實際比賽順序不符，會造成評分走勢圖鋸齒。
解法：同一天內用「**上一場賽後評分 ≈ 下一場賽前評分**」貪婪串接：

```python
cur = 前一場的 post
下一場 = min(當天剩餘比賽, key=lambda m: abs(m.me.pre - cur))
```
- 賽前評分為 `None` 的（例如第一場尚無評分）優先排前面。
- 偶爾會有 DUPR 本身資料不連續（例：2026-11-20 有兩場差約 0.01），屬正常。

### 3. 評分缺值
- 第一場比賽自己的 `pre` 為 `None`，起始評分改用該場 `post`。
- 部分對手沒有 `pre`，需要時以 `post` 代替（報表中以 `*` 標示）。
- 賽後評分：優先用 `post`，沒有時用 `pre + impact`。

### 4. Windows 終端機輸出中文
用 Python 在 PowerShell 印中文前先 `sys.stdout.reconfigure(encoding="utf-8")`，否則可能出現亂碼或編碼錯誤。
