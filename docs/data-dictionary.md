# 資料字典（Data Dictionary）

> 全部資料為虛構測試資料。資料基準日：**2026-12-21**；亂數種子 `20261221`（重新執行 `generate_data.py` 會得到相同結果）。
> 檔案編碼：JSON 為 UTF-8；CSV 為 UTF-8 with BOM（可直接用 Excel 開啟），清單欄位以 `;` 分隔。

## 資料分級

| 分級 | 位置 | 內容 | 是否部署 |
|---|---|---|---|
| 公開 Public | `data/public/` → 建置時複製到 `site/data/` | 分類、特約商店、優惠 | ✅ 部署 |
| 個人 Private | `data/private/` | 員工基本資料、點數批次、交易紀錄 | ❌ 永不部署（`check_separation.py` 於 CI 把關） |

---

## 公開資料

### categories（`categories.json` / `categories.csv`）— 10 筆

| 欄位 | 型別 | 說明 | 範例 |
|---|---|---|---|
| slug | string | 分類代碼，也用於網址 `category/<slug>.html` | `food` |
| name | string | 分類名稱 | `餐飲美食` |
| icon | string | 顯示用 emoji | `🍱` |

### merchants（`merchants.json` / `merchants.csv`）— 60 筆（每分類 6 家）

| 欄位 | 型別 | 說明 | 範例 |
|---|---|---|---|
| merchant_id | string | 商店編號，主鍵，`M001`–`M060` | `M001` |
| name | string | 商店名稱（虛構） | `稻禾小館` |
| branch | string | 分店名稱 | `信義區店` |
| category | string | 分類代碼，對應 categories.slug | `food` |
| city | string | 縣市（使用「臺」字） | `臺北市` |
| district | string | 鄉鎮市區 | `信義區` |
| address | string | 虛構地址（「福利示範路」） | `臺北市信義區福利示範路12號` |
| phone | string | 虛構電話，固定 `區碼-0000-XXXX` 格式 | `02-0000-1234` |
| opening_hours | string | 營業時間 | `週一至週日 10:00–21:00` |
| website | string | 範例網址（example.com 保留網域） | `https://example.com/merchants/m001` |
| description | string | 商店簡介 | |
| tags | string[]（CSV 以 `;` 分隔） | 搜尋用標籤 | `聚餐;午餐;外帶;臺北市` |

### offers（`offers.json` / `offers.csv`）— 60 筆（每家商店 1 筆）

| 欄位 | 型別 | 說明 | 範例 |
|---|---|---|---|
| offer_id | string | 優惠編號，主鍵；個別頁面 `offers/<offer_id>.html` | `O001` |
| merchant_id | string | 外鍵 → merchants.merchant_id | `M001` |
| title | string | 優惠標題 | `員工專屬 9 折` |
| summary | string | 優惠摘要 | |
| discount_type | enum | `percent` 折扣／`amount` 滿額折抵／`points` 點數兌換／`gift` 消費贈品 | `percent` |
| discount_value | int | percent：折扣百分比（10 = 9 折）；amount：折抵金額（NT$）；其他為 0 | `10` |
| min_spend | int | 最低消費金額（NT$），無門檻為 0 | `800` |
| points_required | int | 兌換所需點數（僅 points 類型），其他為 0 | `500` |
| valid_from | date (YYYY-MM-DD) | 生效日 | `2026-01-01` |
| valid_to | date (YYYY-MM-DD) | 截止日（含當日） | `2027-06-30` |
| eligibility | enum | `員工本人`／`員工及眷屬` | |
| how_to_use | string | 使用方式 | |
| terms | string[]（CSV 以 `;` 分隔） | 注意事項 | |
| featured | bool | 是否為推薦優惠（首頁預設排序優先） | `true` |

**優惠狀態**（網站依瀏覽日即時計算，不存於資料）：`upcoming` 即將開始（今日 < valid_from）、`expired` 已結束（今日 > valid_to）、`ending` 即將到期（30 天內截止）、`active` 進行中。測試資料刻意包含 6 筆 2027-01-01 才開始、6 筆 2026-12-31 截止、3 筆已於 2026-11-30 結束。

---

## 個人資料（PRIVATE，不得部署）

### employees（`employees.json` 巢狀含 lots / transactions；`employees.csv` 為摘要）— 10 筆

| 欄位 | 型別 | 說明 | 範例 |
|---|---|---|---|
| employee_id | string | 員工編號，主鍵 | `EMP0001` |
| name | string | 虛構姓名 | `陳怡君` |
| email | string | 範例信箱（example.com） | `employee01@example.com` |
| department | string | 部門 | `行銷部` |
| grade | enum | 職等 A／B／C，決定年度點數 8,000／10,000／12,000 | `B` |
| birthday_mmdd | string | 生日（MM-DD），用於生日禮金點數 | `03-14` |
| points_balance | int | 基準日可用點數 = 所有 lots.remaining_points 加總 = transactions.points 加總 | `7870` |
| points_expiring_30d | int | 30 天內（≤ 2027-01-20）到期的點數 | `5870` |
| next_expiry_date | date | 最近一批有餘額點數的到期日 | `2026-12-31` |
| next_expiry_points | int | 該批剩餘點數 | |

### point_lots（`point_lots.csv`；JSON 中為 `employees[].lots`）— 點數批次

| 欄位 | 型別 | 說明 |
|---|---|---|
| lot_id | string | 批次編號，主鍵（`L` + 員工序號 + 批次序號） |
| employee_id | string | 外鍵 → employees |
| source | string | 來源：年度福利點數 2025／2026、生日禮金點數 2026、年中加碼點數 2026 |
| granted_on | date | 發放日 |
| expires_on | date | 到期日（當日 23:59 前可用） |
| granted_points | int | 發放點數 |
| used_points | int | 已使用點數 |
| expired_points | int | 到期失效點數 |
| remaining_points | int | 剩餘點數；恆等式：granted = used + expired + remaining |
| status | enum | `active` 有效／`depleted` 已用完／`expired` 已到期 |

### transactions（`transactions.csv`；JSON 中為 `employees[].transactions`）— 交易紀錄

| 欄位 | 型別 | 說明 |
|---|---|---|
| txn_id | string | 交易編號，主鍵 |
| employee_id | string | 外鍵 → employees |
| date | date | 交易日期（皆 ≤ 2026-12-21） |
| type | enum | `grant` 發放（正數）／`redeem` 兌換或折抵（負數）／`expire` 到期失效（負數） |
| points | int | 點數異動（有正負號） |
| balance_after | int | 交易後餘額（依日期累計，恆 ≥ 0） |
| merchant_id | string | redeem 時對應商店，否則空白 |
| offer_id | string | redeem 時對應優惠，否則空白 |
| lot_ids | string | 扣抵或發放的批次（多筆以 `;` 分隔） |
| description | string | 說明 |

**扣點規則**：兌換時依「先到期先扣（FIFO by expires_on）」扣抵；批次到期日之後剩餘點數自動產生 `expire` 交易。
