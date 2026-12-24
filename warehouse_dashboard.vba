Option Explicit

Const firstDataRow As Long = 7  ' 結果表從第 7 列開始

Sub SetupDashboard()  ' 第一次用才要執行 建立工作表和按鈕
    Dim dashboardSheet As Worksheet
    Dim runButton As Object

    Set dashboardSheet = ThisWorkbook.Worksheets(1)
    dashboardSheet.Name = "Dashboard"
    dashboardSheet.Range("A1").Value = "倉儲人力情境比較"
    dashboardSheet.Range("A1").Font.Size = 18
    dashboardSheet.Range("A1").Font.Bold = True
    dashboardSheet.Range("A2").Value = "資料來源：Python 產生的 Scenarios_Report.xlsx，每種情境模擬 30 天"

    Set runButton = dashboardSheet.Buttons.Add(5, 45, 150, 28)  ' 左 上 寬 高
    runButton.Caption = "匯入並比較"
    runButton.OnAction = "BuildDashboard"  ' 按下去執行這個程式
End Sub

Sub BuildDashboard()  ' 按鈕執行的主程式
    Dim reportPath As Variant

    reportPath = Application.GetOpenFilename("Excel 檔案 (*.xlsx),*.xlsx", , "請選 Scenarios_Report.xlsx")
    If VarType(reportPath) = vbBoolean Then Exit Sub  ' 按取消就結束

    If Not ImportSummary(CStr(reportPath)) Then Exit Sub  ' 讀檔失敗就不往下做
    CompareScenarios
    DrawCharts
    MsgBox "完成，已更新比較表和圖表"
End Sub

Function ImportSummary(reportPath As String) As Boolean  ' 讀 Python 的結果
    Dim dashboardSheet As Worksheet
    Dim reportBook As Workbook
    Dim summarySheet As Worksheet
    Dim headerNames As Variant
    Dim headerIndex As Long
    Dim sourceColumn As Long
    Dim scenarioRow As Long

    Set dashboardSheet = ThisWorkbook.Worksheets("Dashboard")
    headerNames = Array("情境", "總流程時間", "急件流程時間", "一般流程時間", "揀貨等待", "覆核等待", "包裝等待", "揀貨利用率", "覆核利用率", "包裝利用率")

    dashboardSheet.Range("A6:L30").Clear  ' 清掉上次的結果
    Set reportBook = Workbooks.Open(reportPath)

    On Error Resume Next  ' 找不到工作表先不要當掉
    Set summarySheet = reportBook.Worksheets("Summary")
    On Error GoTo 0
    If summarySheet Is Nothing Then
        reportBook.Close False
        MsgBox "這個檔案沒有 Summary 工作表，是不是選錯檔了？"
        Exit Function
    End If

    For headerIndex = 0 To UBound(headerNames)  ' 一欄一欄找
        sourceColumn = FindColumn(summarySheet, CStr(headerNames(headerIndex)))
        If sourceColumn = 0 Then
            reportBook.Close False
            MsgBox "找不到欄位：" & headerNames(headerIndex)
            Exit Function
        End If
        dashboardSheet.Cells(6, headerIndex + 1).Value = headerNames(headerIndex)
        For scenarioRow = 2 To 5  ' 四種情境
            dashboardSheet.Cells(firstDataRow + scenarioRow - 2, headerIndex + 1).Value = summarySheet.Cells(scenarioRow, sourceColumn).Value
        Next scenarioRow
    Next headerIndex

    reportBook.Close False  ' 關掉來源檔 不存檔
    ImportSummary = True
End Function

Function FindColumn(targetSheet As Worksheet, headerName As String) As Long  ' 回傳標題在第幾欄 沒有就是 0
    Dim columnIndex As Long

    For columnIndex = 1 To 30
        If targetSheet.Cells(1, columnIndex).Value = headerName Then
            FindColumn = columnIndex
            Exit Function
        End If
    Next columnIndex
End Function

Sub CompareScenarios()  ' 算改善幅度 找瓶頸和最快的情境
    Dim dashboardSheet As Worksheet
    Dim stationNames As Variant
    Dim rowIndex As Long
    Dim stationIndex As Long
    Dim busiestStation As Long
    Dim fastestRow As Long
    Dim peakCycleTime As Double

    Set dashboardSheet = ThisWorkbook.Worksheets("Dashboard")
    stationNames = Array("揀貨", "覆核", "包裝")
    dashboardSheet.Cells(6, 11).Value = "比 B 改善"
    dashboardSheet.Cells(6, 12).Value = "最忙的站"
    peakCycleTime = dashboardSheet.Cells(firstDataRow + 1, 2).Value  ' B 是大促不加人 當比較基準
    fastestRow = firstDataRow

    For rowIndex = firstDataRow To firstDataRow + 3
        If rowIndex > firstDataRow + 1 Then  ' 只有 C 和 D 跟 B 比 A 的訂單量不同
            dashboardSheet.Cells(rowIndex, 11).Value = (peakCycleTime - dashboardSheet.Cells(rowIndex, 2).Value) / peakCycleTime
        Else
            dashboardSheet.Cells(rowIndex, 11).Value = "-"
        End If

        busiestStation = 0
        For stationIndex = 1 To 2  ' 三站的利用率 誰最高
            If dashboardSheet.Cells(rowIndex, 8 + stationIndex).Value > dashboardSheet.Cells(rowIndex, 8 + busiestStation).Value Then busiestStation = stationIndex
        Next stationIndex
        dashboardSheet.Cells(rowIndex, 12).Value = stationNames(busiestStation)

        If dashboardSheet.Cells(rowIndex, 2).Value < dashboardSheet.Cells(fastestRow, 2).Value Then fastestRow = rowIndex
    Next rowIndex

    dashboardSheet.Range("B7:G10").NumberFormat = "0.00"
    dashboardSheet.Range("H7:K10").NumberFormat = "0.0%"
    dashboardSheet.Range("A6:L6").Font.Bold = True
    dashboardSheet.Range("A6:L6").Interior.Color = RGB(221, 235, 247)
    dashboardSheet.Range("A" & fastestRow & ":L" & fastestRow).Interior.Color = RGB(198, 239, 206)  ' 最快的標綠色
    dashboardSheet.Range("A12").Value = "最快的情境：" & dashboardSheet.Cells(fastestRow, 1).Value & "，平均 " & Format(dashboardSheet.Cells(fastestRow, 2).Value, "0.00") & " 分鐘"
    dashboardSheet.Range("A6:L10").HorizontalAlignment = xlCenter
    dashboardSheet.Range("A:L").ColumnWidth = 14
End Sub

Sub DrawCharts()  ' 畫兩張比較圖
    Dim dashboardSheet As Worksheet
    Dim chartIndex As Long

    Set dashboardSheet = ThisWorkbook.Worksheets("Dashboard")
    For chartIndex = dashboardSheet.ChartObjects.Count To 1 Step -1  ' 先刪掉舊圖 從後面刪才不會跳號
        dashboardSheet.ChartObjects(chartIndex).Delete
    Next chartIndex

    AddColumnChart dashboardSheet, "A6:B10", "平均總流程時間（分鐘）", 5
    AddColumnChart dashboardSheet, "A6:A10,E6:G10", "三站平均等待時間（分鐘）", 440
End Sub

Sub AddColumnChart(dashboardSheet As Worksheet, dataAddress As String, titleText As String, leftPosition As Double)  ' 畫一張直條圖
    Dim newChart As Object

    Set newChart = dashboardSheet.ChartObjects.Add(leftPosition, 240, 420, 260)  ' 左 上 寬 高
    With newChart.Chart
        .ChartType = xlColumnClustered
        .SetSourceData dashboardSheet.Range(dataAddress), xlColumns
        .HasTitle = True
        .ChartTitle.Text = titleText
        .HasLegend = (InStr(dataAddress, ",") > 0)  ' 有三站時才需要圖例
    End With
    LabelBars newChart.Chart
End Sub

Sub LabelBars(targetChart As Object)  ' 在柱子上標數字
    Dim seriesIndex As Long

    For seriesIndex = 1 To targetChart.SeriesCollection.Count
        targetChart.SeriesCollection(seriesIndex).HasDataLabels = True
        targetChart.SeriesCollection(seriesIndex).DataLabels.NumberFormat = "0.0"
    Next seriesIndex
End Sub
