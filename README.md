# 樂活福利網（虛擬示範）

可直接部署的**員工福利靜態網站**與**測試資料**。純 Python + HTML + CSS + JavaScript + JSON，
不使用 React、資料庫或登入。所有商店、員工與交易皆為虛構。

## 功能
- 60 家台灣模擬特約商店（10 分類 × 6 家，涵蓋 9 個縣市）與 60 項優惠
- 首頁：關鍵字搜尋（台／臺通用、多關鍵字）、分類、縣市、優惠類型篩選、排序、隱藏已結束；篩選條件同步到網址可分享
- 分類頁（`category/`）、60 個個別優惠頁（`offers/O001.html`…，含 schema.org JSON-LD）
- 優惠狀態依瀏覽日即時計算：進行中／即將到期／即將開始／已結束（測試可加 `?today=2027-01-15`）
- `sitemap.xml`、`robots.txt`、`404.html`；不啟用 JS 也能瀏覽全部優惠
- 10 位虛擬員工的點數批次、到期日與 171 筆交易紀錄（**不部署**）

## 專案結構
```
data/public/     公開資料（JSON + CSV）→ 會部署
data/private/    個人點數資料（JSON + CSV）→ 永不部署
scripts/
  generate_data.py     產生測試資料（固定種子，可重現）
  build_site.py        只讀 data/public，建置 site/
  check_separation.py  部署前檢查 site/ 不含任何個人資料
src/             CSS、JS、Azure SWA 設定（建置時複製進 site/）
site/            建置結果＝部署根目錄
tests/           單元測試（筆數、點數恆等式、sitemap、資料分離）
tools/points-viewer.html  本機個人點數檢視器（不部署）
docs/data-dictionary.md   資料字典
.github/workflows/        GitHub Pages、Azure Static Web Apps 部署
```

## 本機執行
```bash
python scripts/generate_data.py
SITE_URL=http://localhost:8000 python scripts/build_site.py
python scripts/check_separation.py
python -m unittest discover -s tests -v
python -m http.server 8000 -d site      # 開啟 http://localhost:8000
```
個人點數：用瀏覽器開啟 `tools/points-viewer.html`，選擇 `data/private/employees.json`。

## 部署
### A. GitHub Pages（預設）
1. 將專案推送到 GitHub 的 `main` 分支。
2. Settings → Pages → Build and deployment → Source 選 **GitHub Actions**。
3. Workflow `Deploy to GitHub Pages` 會產生資料、建置、檢查、測試後只上傳 `site/`；`SITE_URL` 自動帶入 Pages 網址。

### B. Azure Static Web Apps
1. Azure 入口網站建立 Static Web App（Free 方案，部署來源選 Other），複製部署權杖。
2. Repo Settings → Secrets：`AZURE_STATIC_WEB_APPS_API_TOKEN`；Variables：`DEPLOY_TARGET=azure`、`SITE_URL=https://<名稱>.azurestaticapps.net`。
3. 推送到 `main`；`site/staticwebapp.config.json` 已設定 404、快取與安全標頭（CSP 等）。
（設定 `DEPLOY_TARGET=azure` 後 GitHub Pages workflow 會自動略過。）

## 公開／個人資料分離
- `build_site.py` 只讀 `data/public/`；兩個部署 workflow 都只上傳 `site/`。
- `check_separation.py` 會掃描 `site/` 所有檔案，若出現員工編號、姓名、Email、批次或交易編號即讓 CI 失敗。
- 本專案的個人資料為虛構，所以放在版控中方便測試；若換成真實資料，請把 `data/private/` 加入 `.gitignore` 並改由安全的後端／身分驗證提供。
