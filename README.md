# Breakout Radar V1.0-dev2
原創初版，僅盤後行情、SQLite、MA 與日K。沒有假資料。尚未驗證交易所線上端點，若欄位變動會停止發布。未還原權息，未含法人、營收、週K、支撐壓力及盤中警報。

## 部署
1. GitHub 建立空白 repository `breakout-radar`，解壓後上傳全部檔案（包含隱藏 `.github`）。建議使用 Git CLI：`git init -b main`、`git add .`、`git commit -m "Initial dev"`、`git remote add origin <你的repo網址>`、`git push -u origin main`。
2. Settings → Pages → Source 選 GitHub Actions。Settings → Actions → General 確認允許工作流程及寫入 repository。
3. Actions → Breakout Radar update → Run workflow，days 填 300（曆日）。首次下載可能耗時數十分鐘。失敗查看 log；交易所假日回應格式可能需修正。
4. 成功後在 Settings → Pages 查看網址。每天台灣時間 16:30 排程，可能延遲；回補最近10曆日。首次歷史不足不會偽造均線。
5. 本機：Python 3.12，`pip install -r requirements.txt`，`python update.py --days 300`，`python -m http.server 8000 --directory docs`，開啟 http://localhost:8000。

## 資料
官方上市/上櫃公司名冊交集限制普通四位數公司代號；不下載興櫃。SQLite prices 主鍵 code/day，completed 主鍵 day/market；每股最近300筆輸出 JSON。成交量為股。每次發布應檢查兩市場日期、數量及抽樣行情。SQLite 與 JSON 長期增長需監控 GitHub 容量。此版本使用公開資料，部署前確認來源使用及再散布條款。

## dev2 驗收
執行 `python -m unittest -v`。四項模擬測試：上市解析、上櫃解析、未知格式拒絕、MA20/120及JSON輸出。另已執行 Python 與 JavaScript 語法檢查。測試資料不會發布。真實 API 尚未驗證（開發環境 DNS 無法解析交易所）。首次可先以 days=10 測試，再以 days=300 回補。確認兩市場最新交易日、抽查 2330 與 6488 收盤及成交股數、確認 MA120 有足夠資料、再次執行確認無重複紀錄。失敗時保留 SQLite checkpoint，重新執行相同天數。65% 覆蓋率是初步防呆而非完整性保證；需實測調整。網站仍為未還原日K。
