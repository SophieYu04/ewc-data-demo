#!/usr/bin/env python3
"""產生虛擬福利測試資料（固定亂數種子，可重現）。

公開資料 -> data/public/   （特約商店、優惠、分類；會部署到網站）
個人資料 -> data/private/  （員工點數、點數批次、交易紀錄；絕不部署）

所有商店、員工、地址、電話皆為虛構，僅供展示與測試使用。
"""
import csv
import json
import random
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "data" / "public"
PRIVATE = ROOT / "data" / "private"
SEED = 20261221
AS_OF = date(2026, 12, 21)  # 資料基準日
DISCLAIMER = "本資料全部為虛構測試資料，商店名稱、地址、電話與人員皆非真實。"

CATEGORIES = [
    {"slug": "food", "name": "餐飲美食", "icon": "🍱"},
    {"slug": "cafe", "name": "咖啡烘焙", "icon": "☕"},
    {"slug": "fitness", "name": "運動健身", "icon": "🏋️"},
    {"slug": "travel", "name": "旅遊住宿", "icon": "🧳"},
    {"slug": "health", "name": "醫療保健", "icon": "🩺"},
    {"slug": "family", "name": "親子教育", "icon": "🧸"},
    {"slug": "beauty", "name": "美容美髮", "icon": "💇"},
    {"slug": "tech", "name": "3C 家電", "icon": "💻"},
    {"slug": "life", "name": "生活百貨", "icon": "🛍️"},
    {"slug": "culture", "name": "文化娛樂", "icon": "🎭"},
]

MERCHANT_NAMES = {
    "food": ["稻禾小館", "青葉定食屋", "港邊海鮮食堂", "山城牛肉麵", "晴川素食坊", "好伙伴便當"],
    "cafe": ["晨曦咖啡實驗所", "木匠烘焙坊", "雲朵甜點室", "午後豆行", "麥香手作麵包", "綠意茶飲研究室"],
    "fitness": ["動力健身俱樂部", "森呼吸瑜珈", "浪花游泳學苑", "攀岩實驗室", "單車驛站", "羽球運動館"],
    "travel": ["海岸線度假旅店", "山嵐溫泉會館", "城市漫遊商旅", "星空露營區", "島嶼旅行社", "老街時光民宿"],
    "health": ["安心牙醫診所", "明亮眼鏡行", "康健物理治療所", "好眠寢具館", "青松中醫診所", "樂活健檢中心"],
    "family": ["小樹親子館", "彩虹美語學苑", "積木科學教室", "童趣才藝中心", "繪本森林書屋", "小小廚師烹飪教室"],
    "beauty": ["髮絲工作室", "清顏美容坊", "指尖藝術美甲", "舒壓按摩會館", "型男理髮廳", "香氛精油小舖"],
    "tech": ["數位生活館", "快修手機站", "智慧家電廣場", "影音設備行", "電腦達人工坊", "光點攝影器材"],
    "life": ["好物生活百貨", "綠手指花藝", "木作家具行", "毛孩寵物用品", "書香文具店", "乾淨洗衣坊"],
    "culture": ["光影電影院", "藍調音樂展演", "手作陶藝教室", "劇場之夜", "桌遊基地", "星空天文館"],
}

# (城市, 區域, 電話區碼)
LOCATIONS = [
    ("臺北市", "信義區", "02"), ("臺北市", "大安區", "02"), ("臺北市", "中山區", "02"),
    ("臺北市", "內湖區", "02"), ("新北市", "板橋區", "02"), ("新北市", "新店區", "02"),
    ("桃園市", "桃園區", "03"), ("桃園市", "中壢區", "03"), ("新竹市", "東區", "03"),
    ("臺中市", "西屯區", "04"), ("臺中市", "北區", "04"), ("臺南市", "東區", "06"),
    ("臺南市", "中西區", "06"), ("高雄市", "前鎮區", "07"), ("高雄市", "苓雅區", "07"),
    ("宜蘭縣", "礁溪鄉", "03"), ("花蓮縣", "花蓮市", "03"),
]

HOURS = ["週一至週日 10:00–21:00", "週一至週五 11:00–20:30", "週二至週日 09:00–18:00",
         "每日 07:00–22:00", "週一至週六 10:00–19:00"]

# 每個分類：(兌換品項, 贈品, 適用範圍說明, 標籤)
CATEGORY_DETAIL = {
    "food": ("雙人主廚套餐", "招牌小菜一份", "內用與外帶", ["聚餐", "午餐", "外帶"]),
    "cafe": ("精品咖啡＋甜點組", "手工餅乾一包", "門市現場消費", ["下午茶", "甜點", "咖啡"]),
    "fitness": ("單次體驗課程", "運動毛巾一條", "課程與會籍", ["健身", "課程", "健康"]),
    "travel": ("平日雙人住宿券", "雙人早餐", "平日住宿與行程", ["住宿", "旅遊", "假期"]),
    "health": ("基礎健康檢查", "清潔保養組", "自費項目", ["健康", "檢查", "保健"]),
    "family": ("親子體驗課一堂", "兒童繪本一本", "課程與門票", ["親子", "課程", "兒童"]),
    "beauty": ("精緻剪髮服務", "護髮療程一次", "門市服務項目", ["美髮", "保養", "放鬆"]),
    "tech": ("手機螢幕保護貼施工", "原廠充電線一條", "門市商品與維修", ["3C", "維修", "家電"]),
    "life": ("生活選物禮盒", "環保購物袋", "門市商品", ["生活", "選物", "居家"]),
    "culture": ("雙人電影/展演票", "爆米花或飲品一份", "票券與體驗活動", ["休閒", "展演", "週末"]),
}

PERCENT_LABEL = {10: "9 折", 12: "88 折", 15: "85 折", 20: "8 折"}


def offer_for(i, cat, merchant_id, merchant_name):
    redeem_item, gift_item, scope, _ = CATEGORY_DETAIL[cat]
    kind = ["percent", "amount", "points", "gift"][i % 4]
    discount_value, min_spend, points_required = 0, 0, 0
    if kind == "percent":
        discount_value = [10, 12, 15, 20][rng.randrange(4)]
        title = f"員工專屬 {PERCENT_LABEL[discount_value]}"
        summary = f"出示員工福利憑證，{scope}享 {PERCENT_LABEL[discount_value]}優惠。"
    elif kind == "amount":
        min_spend = rng.choice([500, 800, 1000, 1500, 2000])
        discount_value = int(min_spend * rng.choice([0.1, 0.15, 0.2]) // 10 * 10)
        title = f"滿 {min_spend:,} 折 {discount_value}"
        summary = f"單筆消費滿 NT${min_spend:,}，現折 NT${discount_value}（{scope}）。"
    elif kind == "points":
        points_required = rng.choice([300, 500, 800, 1200, 1500, 2000])
        title = f"{points_required:,} 點兌換{redeem_item}"
        summary = f"使用福利點數 {points_required:,} 點，即可兌換{redeem_item}。"
    else:
        min_spend = rng.choice([300, 500, 800, 1000])
        title = f"消費滿 {min_spend:,} 送{gift_item}"
        summary = f"單筆消費滿 NT${min_spend:,}，加贈{gift_item}，數量有限送完為止。"

    # 有效期間：大部分為長期合作，少數做為「即將開始 / 即將到期 / 已結束」測試案例
    valid_from, valid_to = date(2026, 1, 1), date(2027, 6, 30)
    if i % 10 == 3:
        valid_from, valid_to = date(2027, 1, 1), date(2027, 12, 31)
    elif i % 10 == 7:
        valid_from, valid_to = date(2026, 1, 1), date(2026, 12, 31)
    elif i % 20 == 11:
        valid_from, valid_to = date(2026, 3, 1), date(2026, 11, 30)

    how = ("於福利網站點選本優惠，結帳前向店員出示員工識別證或福利 App 條碼。"
           if kind != "points" else
           "於福利 App 選擇本兌換項目並產生兌換碼，至門市出示兌換碼核銷，系統即扣除點數。")
    terms = [
        "限本公司在職員工使用" + ("，眷屬（配偶、子女、父母）同行亦適用。" if i % 3 == 0 else "。"),
        "不得與店內其他優惠合併使用。" if kind in ("percent", "amount") else "每人每月限兌換／領取 1 次。",
        "國定假日或特殊檔期依店家公告為準。",
        "本優惠為虛構測試資料，非真實商家承諾。",
    ]
    return {
        "offer_id": f"O{i + 1:03d}",
        "merchant_id": merchant_id,
        "title": title,
        "summary": summary,
        "discount_type": kind,
        "discount_value": discount_value,
        "min_spend": min_spend,
        "points_required": points_required,
        "valid_from": valid_from.isoformat(),
        "valid_to": valid_to.isoformat(),
        "eligibility": "員工及眷屬" if i % 3 == 0 else "員工本人",
        "how_to_use": how,
        "terms": terms,
        "featured": i % 7 == 0,
    }


def build_public():
    merchants, offers = [], []
    i = 0
    for cat in CATEGORIES:
        slug = cat["slug"]
        for j, name in enumerate(MERCHANT_NAMES[slug]):
            city, district, area = LOCATIONS[(i * 7 + j) % len(LOCATIONS)]
            mid = f"M{i + 1:03d}"
            merchants.append({
                "merchant_id": mid,
                "name": name,
                "branch": f"{district}店",
                "category": slug,
                "city": city,
                "district": district,
                "address": f"{city}{district}福利示範路{rng.randint(1, 300)}號",
                "phone": f"{area}-0000-{rng.randint(1000, 9999)}",
                "opening_hours": rng.choice(HOURS),
                "website": f"https://example.com/merchants/{mid.lower()}",
                "description": f"{name}（虛構）位於{city}{district}，提供{CATEGORY_DETAIL[slug][2]}的員工專屬福利。",
                "tags": CATEGORY_DETAIL[slug][3] + [city],
            })
            offers.append(offer_for(i, slug, mid, name))
            i += 1
    return merchants, offers


EMPLOYEES = [
    ("陳怡君", "行銷部", "B", "03-14"), ("林志豪", "業務部", "C", "07-02"),
    ("黃雅婷", "人資部", "A", "11-23"), ("張家豪", "資訊部", "B", "02-08"),
    ("李佳穎", "財務部", "A", "05-30"), ("王俊傑", "研發部", "C", "09-17"),
    ("吳淑芬", "客服部", "A", "12-05"), ("劉冠廷", "研發部", "B", "06-11"),
    ("蔡宜庭", "行銷部", "B", "08-26"), ("楊承恩", "業務部", "A", "04-19"),
]
ANNUAL_POINTS = {"A": 8000, "B": 10000, "C": 12000}


def simulate_employee(idx, emp, offers):
    name, dept, grade, bday = emp
    eid = f"EMP{idx + 1:04d}"
    annual = ANNUAL_POINTS[grade]
    grants = [
        ("年度福利點數 2025", date(2025, 1, 1), date(2025, 12, 31), annual),
        ("年度福利點數 2026", date(2026, 1, 1), date(2026, 12, 31), annual),
    ]
    bmonth, bdayn = map(int, bday.split("-"))
    bdate = date(2026, bmonth, 1)
    if bdate <= AS_OF:
        grants.append(("生日禮金點數 2026", bdate, bdate + timedelta(days=180), 1000))
    grants.append(("年中加碼點數 2026", date(2026, 7, 1), date(2027, 6, 30), rng.choice([1000, 1500, 2000])))

    usable = [o for o in offers]
    redeems = []
    for year, n in ((2025, rng.randint(4, 7)), (2026, rng.randint(5, 9))):
        start = date(year, 1, 5)
        end = date(year, 12, 20) if year == 2025 else AS_OF - timedelta(days=1)
        for _ in range(n):
            d = start + timedelta(days=rng.randint(0, (end - start).days))
            o = rng.choice(usable)
            pts = o["points_required"] if o["points_required"] else rng.randrange(150, 1500, 10)
            redeems.append((d, o, pts))
    redeems.sort(key=lambda r: r[0])

    lots, txns = [], []
    balance = 0
    events = [(g[1], 0, ("grant", g)) for g in grants] + [(r[0], 1, ("redeem", r)) for r in redeems]
    events.sort(key=lambda e: (e[0], e[1]))

    def add_txn(d, kind, pts, desc, lot_ids="", merchant_id="", offer_id=""):
        nonlocal balance
        balance += pts
        txns.append({
            "txn_id": f"T{idx + 1:02d}{len(txns) + 1:03d}", "employee_id": eid, "date": d.isoformat(),
            "type": kind, "points": pts, "balance_after": balance, "merchant_id": merchant_id,
            "offer_id": offer_id, "lot_ids": lot_ids, "description": desc,
        })

    def expire_until(d):
        for lot in sorted(lots, key=lambda l: l["expires_on"]):
            exp = date.fromisoformat(lot["expires_on"])
            if exp < d and lot["remaining_points"] > 0:
                left = lot["remaining_points"]
                lot["expired_points"] += left
                lot["remaining_points"] = 0
                add_txn(exp, "expire", -left, f"{lot['source']} 到期失效", lot["lot_id"])

    for d, _, (kind, data) in events:
        expire_until(d)
        if kind == "grant":
            src, g_on, exp, pts = data
            lot = {"lot_id": f"L{idx + 1:02d}{len(lots) + 1:02d}", "employee_id": eid, "source": src,
                   "granted_on": g_on.isoformat(), "expires_on": exp.isoformat(), "granted_points": pts,
                   "used_points": 0, "expired_points": 0, "remaining_points": pts}
            lots.append(lot)
            add_txn(g_on, "grant", pts, f"發放：{src}", lot["lot_id"])
        else:
            _, o, pts = data
            avail = sum(l["remaining_points"] for l in lots)
            if o["points_required"]:
                if avail < pts:
                    continue
            else:
                pts = min(pts, avail // 10 * 10)
                if pts < 100:
                    continue
            need, used = pts, []
            for lot in sorted(lots, key=lambda l: l["expires_on"]):  # 先到期先扣
                if need == 0:
                    break
                take = min(need, lot["remaining_points"])
                if take:
                    lot["remaining_points"] -= take
                    lot["used_points"] += take
                    need -= take
                    used.append(lot["lot_id"])
            desc = (f"兌換：{o['title']}" if o["points_required"] else "點數折抵消費")
            add_txn(d, "redeem", -pts, desc, ";".join(used), o["merchant_id"], o["offer_id"])
    expire_until(AS_OF)

    for lot in lots:
        exp = date.fromisoformat(lot["expires_on"])
        lot["status"] = ("expired" if exp < AS_OF else
                         "depleted" if lot["remaining_points"] == 0 else "active")
    active = sorted([l for l in lots if l["status"] == "active"], key=lambda l: l["expires_on"])
    soon = [l for l in active if date.fromisoformat(l["expires_on"]) <= AS_OF + timedelta(days=30)]
    return {
        "employee_id": eid,
        "name": name,
        "email": f"employee{idx + 1:02d}@example.com",
        "department": dept,
        "grade": grade,
        "birthday_mmdd": bday,
        "points_balance": balance,
        "points_expiring_30d": sum(l["remaining_points"] for l in soon),
        "next_expiry_date": active[0]["expires_on"] if active else None,
        "next_expiry_points": active[0]["remaining_points"] if active else 0,
        "lots": lots,
        "transactions": txns,
    }


def write_csv(path, rows, fields):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (";".join(map(str, v)) if isinstance(v, list) else v)
                        for k, v in r.items() if k in fields})


def main():
    PUBLIC.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    merchants, offers = build_public()
    meta = {"generated_for": AS_OF.isoformat(), "seed": SEED, "disclaimer": DISCLAIMER}

    (PUBLIC / "categories.json").write_text(json.dumps({"meta": meta, "categories": CATEGORIES}, ensure_ascii=False, indent=2), "utf-8")
    (PUBLIC / "merchants.json").write_text(json.dumps({"meta": meta, "merchants": merchants}, ensure_ascii=False, indent=2), "utf-8")
    (PUBLIC / "offers.json").write_text(json.dumps({"meta": meta, "offers": offers}, ensure_ascii=False, indent=2), "utf-8")
    write_csv(PUBLIC / "categories.csv", CATEGORIES, ["slug", "name", "icon"])
    write_csv(PUBLIC / "merchants.csv", merchants, list(merchants[0].keys()))
    write_csv(PUBLIC / "offers.csv", offers, list(offers[0].keys()))

    employees = [simulate_employee(i, e, offers) for i, e in enumerate(EMPLOYEES)]
    pmeta = dict(meta, as_of=AS_OF.isoformat(), classification="PRIVATE - 個人點數資料，不得部署至公開網站")
    (PRIVATE / "employees.json").write_text(json.dumps({"meta": pmeta, "employees": employees}, ensure_ascii=False, indent=2), "utf-8")
    emp_fields = ["employee_id", "name", "email", "department", "grade", "birthday_mmdd", "points_balance",
                  "points_expiring_30d", "next_expiry_date", "next_expiry_points"]
    write_csv(PRIVATE / "employees.csv", employees, emp_fields)
    all_lots = [l for e in employees for l in e["lots"]]
    write_csv(PRIVATE / "point_lots.csv", all_lots, list(all_lots[0].keys()))
    all_txns = [t for e in employees for t in e["transactions"]]
    write_csv(PRIVATE / "transactions.csv", all_txns, list(all_txns[0].keys()))
    print(f"public: {len(merchants)} merchants, {len(offers)} offers | private: {len(employees)} employees, "
          f"{len(all_lots)} lots, {len(all_txns)} transactions")


rng = random.Random(SEED)

if __name__ == "__main__":
    main()
