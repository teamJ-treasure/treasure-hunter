# 尋寶大作戰（V1.0）

一款以 Python Flask（後端 JSON API）搭配 HTML / CSS / JavaScript 與 Three.js（前端互動畫面）開發的回合制尋寶桌遊網頁應用。

## 第一階段（V1.0）功能範圍
- 支援 2～4 位玩家開局，初始分數 `0` 分，起始每人抽取 `3` 張手牌。
- 隨機抽籤決定行動順序，共進行 `8` 輪。
- 每回合可選擇「1. 抽取卡牌」或「2. 使用效果卡牌」（金幣卡 +1 分、紅寶石卡 +3 分、寶箱卡 +4 分、偷竊卡偷 2 分、防禦卡被動抵擋偷竊）。
- 偷竊扣分設 `0` 分下限，8 輪結束後結算最高分獲勝（支援平手並列）。

## 專案結構
```
treasure_hunt_3d/
├── app.py              # Flask 主程式與 API
├── game_logic.py       # 遊戲邏輯
├── requirements.txt    # Python 套件
├── Procfile            # 啟動指令（Render / Heroku 類平台）
├── render.yaml         # Render Blueprint 設定
├── runtime.txt         # Python 版本
├── templates/
│   └── index.html
└── static/
    ├── css/style.css
    └── js/game.js
```

## 本機啟動（Windows + Chrome）

1. 開啟終端機（CMD / PowerShell），進入專案資料夾：
   ```bash
   cd treasure_hunt_3d
   ```
2. 建立並啟用虛擬環境：
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
3. 安裝套件：
   ```bash
   pip install -r requirements.txt
   ```
4. 啟動伺服器：
   ```bash
   python app.py
   ```
5. 用 Chrome 開啟 http://127.0.0.1:5000

## 部署到 Render
1. 將專案推送到 GitHub。
2. Render → New → Web Service，連結該 GitHub 儲存庫（或使用 Blueprint 讀取 `render.yaml`）。
3. 設定：
   - Build Command：`pip install -r requirements.txt`
   - Start Command：`gunicorn app:app --workers 1 --threads 4 --bind 0.0.0.0:$PORT`
   - Health Check Path：`/api/health`

> 注意：遊戲狀態存在記憶體（全域變數），所以必須使用 **1 個 worker**；Render 免費方案閒置後休眠，重啟會重置遊戲。
