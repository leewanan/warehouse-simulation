# 電商倉儲出貨中心人力配置模擬

系統模擬課程期末專題。用 Python（SimPy）和 Arena 模擬同一間倉庫，再用 Excel VBA 整理結果，比較大促期間人力該加在哪一站。

## 研究問題

大促時訂單變多，只加揀貨員夠不夠？還是覆核和包裝也要一起加人？

## 系統流程

```mermaid
flowchart LR
    A[訂單到達] --> B{急件？}
    B -- 是 20% --> C[急件 順序 1]
    B -- 否 80% --> D[一般件 順序 2]
    C --> E[揀貨]
    D --> E
    E --> F[覆核]
    F --> G{合格？}
    G -- 是 95% --> H[包裝] --> I[出貨]
    G -- 否 5% --> J[重揀計次] --> E
```

- 急件占 20%，排隊時優先，但不會打斷正在處理的訂單
- 覆核有 5% 不合格，要退回重新揀貨
- 平日人數：揀貨 3 人、覆核 1 人、包裝 2 人

## 參數

| 項目 | 設定 |
|---|---|
| 訂單到達間隔 | 指數分配，平日平均 4 分鐘、大促平均 3 分鐘 |
| 揀貨時間 | 三角分配 6 / 9 / 15 分鐘 |
| 覆核時間 | 均勻分配 2～4 分鐘 |
| 包裝時間 | 常態分配，平均 6.5、標準差 1 分鐘 |
| 模擬長度 | 每天 480 分鐘，每種情境 30 天 |

> 以上參數目前為假設值，不是實際倉庫的量測資料。

## 檔案說明

| 檔案 | 內容 |
|---|---|
| `warehouse_simulation.ipynb` | 課堂 Lec2 的兩站範例（X-Ray、雷射切割），後面的程式都從這個架構改來 |
| `warehouse_three_stations.ipynb` | 基本版：改成揀貨、覆核、包裝三站，加入隨機時間 |
| `warehouse_full.ipynb` | 升級版：再加入急件優先和不合格重揀 |
| `warehouse_full.py` | 升級版的純程式碼，內容和 `warehouse_full.ipynb` 相同 |
| `warehouse_full.doe` | Arena 模型，規則和升級版相同 |
| `warehouse_scenarios.pan` | Arena Process Analyzer，四種情境比較 |
| `warehouse_dashboard.vba` | Excel VBA 程式碼，按按鈕匯入 Python 結果並畫比較圖 |

## 執行方式

**Python**：用 Google Colab 開啟 `.ipynb`，按「執行階段 → 全部執行」。報表會存在 `/content/Warehouse_Reports`。要跑 300 天，把 `replicationCount = 30` 改成 `300`。

**Arena**：用 Arena 16.1 開啟 `warehouse_full.doe`，按 Run。要看四種情境，先執行一次模型產生 `.p` 檔，再開啟 `warehouse_scenarios.pan`；換電腦時要重新指定 Program File。

**Excel VBA**：先執行 `warehouse_full.ipynb`，下載 `Scenarios_Report.xlsx`。開新的 Excel 檔，存成 `.xlsm`，按 Alt + F11，插入模組並貼上 `warehouse_dashboard.vba` 的程式碼。執行 `SetupDashboard` 建立按鈕，再按「匯入並比較」選剛下載的檔案。

## 結果

平均總流程時間（分鐘，各 30 天）：

| 情境 | 揀貨／覆核／包裝人數 | Python | Arena |
|---|---|---|---|
| A 平日 | 3 / 1 / 2 | 29.04 | 30.86 |
| B 大促不加人 | 3 / 1 / 2 | 53.76 | 55.24 |
| C 大促只加揀貨 | 4 / 1 / 2 | 45.50 | 54.67 |
| D 大促三站都加 | 4 / 2 / 3 | 25.80 | 26.99 |

- 三站都加 1 人最快，Python 和 Arena 的結論相同
- 只加揀貨員時，瓶頸會從揀貨移到覆核
- 30 天時情境 C 兩邊差距較大，主要是抽樣差異，所以再把天數拉長來核對

兩邊都跑 300 天後，四種情境都只差 4% 以內：

| 情境 | Python 300 天 | Arena 300 天 |
|---|---|---|
| A 平日 | 30.10 | 31.06 |
| B 大促不加人 | 57.57 | 58.51 |
| C 大促只加揀貨 | 48.84 | 50.66 |
| D 大促三站都加 | 26.72 | 27.02 |

兩套軟體抽到的隨機數不同，所以數字不會完全一樣。

## AI 使用說明

- **Claude**：協助撰寫與除錯 Python 和 VBA 程式、建立 Arena 模型、操作 Process Analyzer、檢查結果
- **Microsoft 365 Copilot Agent**：建立課程助教 `WarehouseSim-TA-Copilot`，用來練習 PriorityResource 與實驗設計觀念，部分回答由 Claude 協助
