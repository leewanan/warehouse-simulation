# !pip install simpy pandas matplotlib openpyxl


import simpy                    # 模擬時鐘、資源、排隊
import random                     # 抽隨機時間
import os                     # 建立報表資料夾
import pandas as pd               # 整理表格、輸出 Excel
import matplotlib.pyplot as plt         # 畫圖


simulationDuration = 8 * 60  # 一班 8 小時 換成分鐘
batchesPerArrival = 1  # 一次 1 張
pickerCount = 3  # 揀貨員 3 人
checkerCount = 1  # 覆核員 1 人
packerCount = 2  # 包裝員 2 人

meanArrivalInterval = 4  # 平均 4 分鐘來一張
pickingTimeMin = 6  # 揀貨最快 6 分鐘
pickingTimeMode = 9  # 揀貨最常 9 分鐘
pickingTimeMax = 15  # 揀貨最慢 15 分鐘
checkingTimeMin = 2  # 覆核最快 2 分鐘
checkingTimeMax = 4  # 覆核最慢 4 分鐘
meanPackingTime = 6.5  # 包裝平均 6.5 分鐘
packingTimeDeviation = 1  # 包裝時間的標準差

rushRatio = 0.2  # 急件占兩成
reworkRate = 0.05  # 覆核 5% 不合格要重揀


print(simulationDuration, pickerCount, checkerCount)


def runProductionFlow(env, batchName, pickingStation, checkingStation, packingStation):  # 一張訂單的流程
    global pickerBusyTime, checkerBusyTime, packerBusyTime, reworkCount  # 要改外面的變數

    if typeRandomGenerator.random() < rushRatio:  # 兩成機率是急件
        orderType, orderPriority = '急件', 1  # 數字小的先做
    else:
        orderType, orderPriority = '一般', 2

    batchRecord = {  # 這張訂單的紀錄表
        '批號': batchName,  # 訂單編號
        '訂單類型': orderType,  # 急件或一般
        '重揀次數': 0,  # 被退回幾次
        '到達時間（分鐘）': env.now,  # 現在幾分
        'picking開始時間（分鐘）': None,  # 先空著
        'picking完成時間（分鐘）': None,  # 先空著
        'picking等待時間（分鐘）': None,  # 先空著
        'checking開始時間（分鐘）': None,  # 覆核站用
        'checking完成時間（分鐘）': None,  # 覆核站用
        'checking等待時間（分鐘）': None,  # 覆核站用
        'packing開始時間（分鐘）': None,  # 包裝站用
        'packing完成時間（分鐘）': None,  # 包裝站用
        'packing等待時間（分鐘）': None,  # 包裝站用
        '總流程時間（分鐘）': None,  # 最後才算
        '目前狀態': '等待picking'  # 剛到
    }
    batchRecords.append(batchRecord)  # 收進清單
    print(f'[{env.now:6.2f}] {batchName} 到達倉庫')

    queueStartTime = env.now  # 開始排揀貨的時間
    while True:  # 沒通過就再做一次
        with pickingStation.request(priority=orderPriority) as pickingRequest:  # 抽號碼牌
            yield pickingRequest  # 等揀貨員有空

            pickingStartTime = env.now  # 輪到了
            pickingWaitingTime = pickingStartTime - queueStartTime  # 開始 - 開始排隊
            batchRecord['picking開始時間（分鐘）'] = pickingStartTime  # 填回紀錄表
            batchRecord['picking等待時間（分鐘）'] = pickingWaitingTime  # 填回紀錄表
            batchRecord['目前狀態'] = '揀貨中'
            pickingTime = pickingRandomGenerator.triangular(pickingTimeMin, pickingTimeMax, pickingTimeMode)  # 抽這張要揀多久
            pickerBusyTime += min(pickingTime, simulationDuration - pickingStartTime)  # 下班後不算
            print(f'[{env.now:6.2f}] {batchName} 開始picking，等待批次={len(pickingStation.queue)}')

            yield env.timeout(pickingTime)  # 照抽到的時間揀貨
            batchRecord['picking完成時間（分鐘）'] = env.now  # 做完了
            pickingWaitingTimeList.append(pickingWaitingTime)  # 之後算平均
            print(f'[{env.now:6.2f}] {batchName} 完成picking')

        batchRecord['目前狀態'] = '等待checking'  # 揀貨員空出來了 去排覆核

        with checkingStation.request(priority=orderPriority) as checkingRequest:  # 換排覆核的隊
            yield checkingRequest  # 等覆核員有空

            checkingStartTime = env.now  # 輪到了
            checkingWaitingTime = checkingStartTime - batchRecord['picking完成時間（分鐘）']  # 從揀貨完開始算
            batchRecord['checking開始時間（分鐘）'] = checkingStartTime
            batchRecord['checking等待時間（分鐘）'] = checkingWaitingTime
            batchRecord['目前狀態'] = '覆核中'
            checkingTime = checkingRandomGenerator.uniform(checkingTimeMin, checkingTimeMax)  # 抽這張要覆核多久
            checkerBusyTime += min(checkingTime, simulationDuration - checkingStartTime)  # 下班後不算
            print(f'[{env.now:6.2f}] {batchName} 開始checking，等待批次={len(checkingStation.queue)}')

            yield env.timeout(checkingTime)  # 照抽到的時間覆核
            batchRecord['checking完成時間（分鐘）'] = env.now
            checkingWaitingTimeList.append(checkingWaitingTime)  # 之後算平均
            print(f'[{env.now:6.2f}] {batchName} 完成checking')

        if reworkRandomGenerator.random() >= reworkRate:  # 95% 會通過
            break  # 通過了 離開迴圈
        reworkCount += 1  # 沒通過 記一次重揀
        batchRecord['重揀次數'] += 1
        queueStartTime = env.now  # 從現在重新排揀貨

    batchRecord['目前狀態'] = '等待packing'  # 覆核員空出來了 去排包裝

    with packingStation.request(priority=orderPriority) as packingRequest:  # 換排包裝的隊
        yield packingRequest  # 等包裝員有空

        packingStartTime = env.now  # 輪到了
        packingWaitingTime = packingStartTime - batchRecord['checking完成時間（分鐘）']  # 從覆核完開始算
        batchRecord['packing開始時間（分鐘）'] = packingStartTime
        batchRecord['packing等待時間（分鐘）'] = packingWaitingTime
        batchRecord['目前狀態'] = '包裝中'
        packingTime = packingRandomGenerator.gauss(meanPackingTime, packingTimeDeviation)  # 抽這張要包多久
        while packingTime <= 0:  # 抽到 0 或負的就重抽
            packingTime = packingRandomGenerator.gauss(meanPackingTime, packingTimeDeviation)
        packerBusyTime += min(packingTime, simulationDuration - packingStartTime)  # 下班後不算
        print(f'[{env.now:6.2f}] {batchName} 開始packing，等待批次={len(packingStation.queue)}')

        yield env.timeout(packingTime)  # 照抽到的時間包裝
        batchRecord['packing完成時間（分鐘）'] = env.now
        packingWaitingTimeList.append(packingWaitingTime)  # 之後算平均

        cycleTime = env.now - batchRecord['到達時間（分鐘）']  # 從進來到離開
        batchRecord['總流程時間（分鐘）'] = cycleTime
        completedCycleTimeList.append(cycleTime)
        if orderType == '急件':  # 急件和一般分開算
            rushCycleTimeList.append(cycleTime)
        else:
            normalCycleTimeList.append(cycleTime)
        batchRecord['目前狀態'] = '全部完成'
        print(f'[{env.now:6.2f}] {batchName} 完成三站，總流程時間={cycleTime:.2f}分鐘')


def generateIncomingBatches(env, pickingStation, checkingStation, packingStation):  # 負責一直送訂單進來
    batchNumber = 1  # 從第 1 張開始

    while env.now < simulationDuration:  # 還沒下班就繼續
        for batchInThisArrival in range(batchesPerArrival):  # 這次來幾張
            batchName = f'Order{batchNumber}'
            env.process(runProductionFlow(env, batchName, pickingStation, checkingStation, packingStation))  # 這張開始跑流程
            batchNumber += 1  # 下一張的編號

        arrivalInterval = arrivalRandomGenerator.expovariate(1 / meanArrivalInterval)  # 抽下一張隔多久來
        yield env.timeout(arrivalInterval)  # 等到下一張來


def monitorStations(env, pickingStation, checkingStation, packingStation):  # 每分鐘看一次現場
    while env.now < simulationDuration:  # 看到下班為止
        queueLengthHistory.append({  # 記下這一分鐘的狀況
            '時間（分鐘）': env.now,
            'picking等待訂單': len(pickingStation.queue),  # 揀貨排幾張
            'picking忙碌人數': pickingStation.count,  # 揀貨幾個人在忙
            'checking等待訂單': len(checkingStation.queue),  # 覆核排幾張
            'checking忙碌人數': checkingStation.count,  # 覆核幾個人在忙
            'packing等待訂單': len(packingStation.queue),  # 包裝排幾張
            'packing忙碌人數': packingStation.count  # 包裝幾個人在忙
        })
        yield env.timeout(1)  # 過 1 分鐘再看


typeRandomGenerator = random.Random(50)  # 抽急件用的
reworkRandomGenerator = random.Random(60)  # 抽合不合格用的
reworkCount = 0  # 重揀幾次
rushCycleTimeList = []  # 急件的總流程時間
normalCycleTimeList = []  # 一般件的總流程時間

arrivalRandomGenerator = random.Random(42)  # 到達用的亂數 種子固定才能重現
pickingRandomGenerator = random.Random(10)  # 揀貨用的
checkingRandomGenerator = random.Random(20)  # 覆核用的
packingRandomGenerator = random.Random(30)  # 包裝用的
simulationEnvironment = simpy.Environment()  # 開一個新的模擬 時鐘從 0 開始
pickingStation = simpy.PriorityResource(simulationEnvironment, capacity=pickerCount)  # 揀貨員 3 人
checkingStation = simpy.PriorityResource(simulationEnvironment, capacity=checkerCount)  # 覆核員 1 人
packingStation = simpy.PriorityResource(simulationEnvironment, capacity=packerCount)  # 包裝員 2 人

pickerBusyTime = 0  # 忙碌時間先歸零
checkerBusyTime = 0
packerBusyTime = 0
batchRecords = []  # 放每張訂單的紀錄表
pickingWaitingTimeList = []  # 放揀貨等多久

checkingWaitingTimeList = []  # 放覆核等多久
packingWaitingTimeList = []  # 放包裝等多久
completedCycleTimeList = []  # 放總流程時間
queueLengthHistory = []  # 放每分鐘的排隊紀錄

simulationEnvironment.process(generateIncomingBatches(simulationEnvironment, pickingStation, checkingStation, packingStation))  # 開始送訂單
simulationEnvironment.process(monitorStations(simulationEnvironment, pickingStation, checkingStation, packingStation))  # 開始監控


simulationEnvironment.run(until=simulationDuration)  # 跑到 480 分鐘
print('到達訂單', len(batchRecords))  # 一天來幾張
print('完成三站', len(completedCycleTimeList))  # 做完幾張


pickingUtilization = pickerBusyTime / (pickerCount * simulationDuration)  # 忙碌時間 / 揀貨人力總時間
checkingUtilization = checkerBusyTime / (checkerCount * simulationDuration)  # 忙碌時間 / 覆核人力總時間
packingUtilization = packerBusyTime / (packerCount * simulationDuration)  # 忙碌時間 / 包裝人力總時間

averagePickingWaitingTime = sum(pickingWaitingTimeList) / len(pickingWaitingTimeList)  # 揀貨平均等多久
averageCheckingWaitingTime = sum(checkingWaitingTimeList) / len(checkingWaitingTimeList)  # 覆核平均等多久
averagePackingWaitingTime = sum(packingWaitingTimeList) / len(packingWaitingTimeList)  # 包裝平均等多久
averageCycleTime = sum(completedCycleTimeList) / len(completedCycleTimeList)  # 平均總流程時間

print(f'利用率 揀貨={pickingUtilization:.2%} 覆核={checkingUtilization:.2%} 包裝={packingUtilization:.2%}')
print(f'等待 揀貨={averagePickingWaitingTime:.2f} 覆核={averageCheckingWaitingTime:.2f} 包裝={averagePackingWaitingTime:.2f}')
print(f'總流程時間={averageCycleTime:.2f}')


stationKpiDataFrame = pd.DataFrame([  # 三站各自的績效
    {'工作站': '揀貨', '人數': pickerCount, '本站完成訂單': len(pickingWaitingTimeList),
     '平均等待（分鐘）': averagePickingWaitingTime, '人員利用率': pickingUtilization},
    {'工作站': '覆核', '人數': checkerCount, '本站完成訂單': len(checkingWaitingTimeList),
     '平均等待（分鐘）': averageCheckingWaitingTime, '人員利用率': checkingUtilization},
    {'工作站': '包裝', '人數': packerCount, '本站完成訂單': len(packingWaitingTimeList),
     '平均等待（分鐘）': averagePackingWaitingTime, '人員利用率': packingUtilization}
])

systemKpiDataFrame = pd.DataFrame({  # 整個倉庫的績效
    '指標': ['到達訂單數', '完成訂單數', '下班時沒做完', '平均總流程時間（分鐘）'],
    '數值': [len(batchRecords), len(completedCycleTimeList),
           len(batchRecords) - len(completedCycleTimeList), averageCycleTime]  # 沒做完 = 到達 - 完成
})

batchDataFrame = pd.DataFrame(batchRecords)  # 每張訂單的紀錄
queueDataFrame = pd.DataFrame(queueLengthHistory)  # 每分鐘的排隊紀錄

print(stationKpiDataFrame.to_string(index=False))
print(systemKpiDataFrame.to_string(index=False))


outputFolder = '/content/Warehouse_Reports'  # 報表放這裡
os.makedirs(outputFolder, exist_ok=True)  # 沒有資料夾就建一個

with pd.ExcelWriter(f'{outputFolder}/ThreeStations_Report.xlsx', engine='openpyxl') as reportWriter:  # 一個檔案四張表
    stationKpiDataFrame.to_excel(reportWriter, sheet_name='Stations', index=False)
    systemKpiDataFrame.to_excel(reportWriter, sheet_name='System', index=False)
    batchDataFrame.to_excel(reportWriter, sheet_name='Batches', index=False)
    queueDataFrame.to_excel(reportWriter, sheet_name='Queues', index=False)


plt.figure(figsize=(8, 4))  # 第一張 利用率
plt.bar(['Picking', 'Checking', 'Packing'], [pickingUtilization, checkingUtilization, packingUtilization],
        color=['steelblue', 'darkorange', 'seagreen'])
plt.ylim(0, 1.1)  # 上面留空間寫百分比
plt.title('Worker Utilization by Station')
plt.ylabel('Average Utilization')
for stationIndex, utilization in enumerate([pickingUtilization, checkingUtilization, packingUtilization]):  # 標上數字
    plt.text(stationIndex, utilization + 0.02, f'{utilization:.2%}', ha='center')
plt.tight_layout()
plt.savefig(f'{outputFolder}/ThreeStations_Utilization.png', dpi=300)  # 存成高畫質
plt.show()

plt.figure(figsize=(8, 4))  # 第二張 排隊長度
plt.plot(queueDataFrame['時間（分鐘）'], queueDataFrame['picking等待訂單'], label='Picking Queue')
plt.plot(queueDataFrame['時間（分鐘）'], queueDataFrame['checking等待訂單'], label='Checking Queue')
plt.plot(queueDataFrame['時間（分鐘）'], queueDataFrame['packing等待訂單'], label='Packing Queue')
plt.title('Queue Length by Station')
plt.xlabel('Time (min)')
plt.ylabel('Waiting Orders')
plt.legend()  # 哪條線是哪一站
plt.tight_layout()
plt.savefig(f'{outputFolder}/ThreeStations_QueueLength.png', dpi=300)
plt.show()


import io  # 用來把過程訊息收起來
from contextlib import redirect_stdout

def runOneDay(seed, arrivalMean, pickers, checkers, packers):  # 模擬一天 回傳這天的績效
    global meanArrivalInterval, batchRecords, completedCycleTimeList
    global pickerBusyTime, checkerBusyTime, packerBusyTime
    global pickingWaitingTimeList, checkingWaitingTimeList, packingWaitingTimeList
    global arrivalRandomGenerator, pickingRandomGenerator, checkingRandomGenerator, packingRandomGenerator
    global typeRandomGenerator, reworkRandomGenerator, reworkCount
    global rushCycleTimeList, normalCycleTimeList

    meanArrivalInterval = arrivalMean  # 平日 4 大促 3
    arrivalRandomGenerator = random.Random(seed * 10 + 1)  # 每天換不同種子
    pickingRandomGenerator = random.Random(seed * 10 + 2)
    checkingRandomGenerator = random.Random(seed * 10 + 3)
    packingRandomGenerator = random.Random(seed * 10 + 4)
    typeRandomGenerator = random.Random(seed * 10 + 5)  # 抽急件用的
    reworkRandomGenerator = random.Random(seed * 10 + 6)  # 抽合不合格用的

    pickerBusyTime = checkerBusyTime = packerBusyTime = 0  # 每天都要歸零
    reworkCount = 0  # 重揀次數也要歸零
    batchRecords = []
    pickingWaitingTimeList = []
    checkingWaitingTimeList = []
    packingWaitingTimeList = []
    completedCycleTimeList = []
    rushCycleTimeList = []  # 急件的
    normalCycleTimeList = []  # 一般件的

    env = simpy.Environment()
    pickingStation = simpy.PriorityResource(env, capacity=pickers)  # 人數照情境給
    checkingStation = simpy.PriorityResource(env, capacity=checkers)
    packingStation = simpy.PriorityResource(env, capacity=packers)
    env.process(generateIncomingBatches(env, pickingStation, checkingStation, packingStation))

    with redirect_stdout(io.StringIO()):  # 不要印出每張訂單 不然會有幾萬行
        env.run(until=simulationDuration)

    return {
        '完成訂單': len(completedCycleTimeList),
        '沒做完': len(batchRecords) - len(completedCycleTimeList),
        '總流程時間': sum(completedCycleTimeList) / len(completedCycleTimeList),
        '急件流程時間': sum(rushCycleTimeList) / len(rushCycleTimeList),  # 急件平均多久
        '一般流程時間': sum(normalCycleTimeList) / len(normalCycleTimeList),  # 一般件平均多久
        '重揀次數': reworkCount,  # 這天退回幾次
        '揀貨等待': sum(pickingWaitingTimeList) / len(pickingWaitingTimeList),
        '覆核等待': sum(checkingWaitingTimeList) / len(checkingWaitingTimeList),
        '包裝等待': sum(packingWaitingTimeList) / len(packingWaitingTimeList),
        '揀貨利用率': pickerBusyTime / (pickers * simulationDuration),
        '覆核利用率': checkerBusyTime / (checkers * simulationDuration),
        '包裝利用率': packerBusyTime / (packers * simulationDuration)
    }


scenarioList = [  # 名稱 到達間隔 揀貨 覆核 包裝人數
    ('A 平日', 4, 3, 1, 2),
    ('B 大促不加人', 3, 3, 1, 2),
    ('C 只加揀貨', 3, 4, 1, 2),
    ('D 三站都加', 3, 4, 2, 3)
]
replicationCount = 30  # 每種情境跑 30 天

scenarioResults = []  # 放每一天的結果
for scenarioName, arrivalMean, pickers, checkers, packers in scenarioList:
    for seed in range(1, replicationCount + 1):  # 四種情境用同一組種子 比較才公平
        dayResult = runOneDay(seed, arrivalMean, pickers, checkers, packers)
        dayResult['情境'] = scenarioName
        scenarioResults.append(dayResult)
meanArrivalInterval = 4  # 跑完改回平日

scenarioDataFrame = pd.DataFrame(scenarioResults)  # 4 種 x 30 天 = 120 筆
scenarioSummary = scenarioDataFrame.groupby('情境').mean()  # 每種情境取平均
halfWidth = 2.045 * scenarioDataFrame.groupby('情境')['總流程時間'].std() / replicationCount ** 0.5  # 95% 信賴區間的半寬
scenarioSummary['總流程時間半寬'] = halfWidth

print('總筆數', len(scenarioDataFrame))
print(scenarioSummary.round(2).T.to_string())


with pd.ExcelWriter(f'{outputFolder}/Scenarios_Report.xlsx', engine='openpyxl') as reportWriter:  # 一個檔案兩張表
    scenarioSummary.reset_index().to_excel(reportWriter, sheet_name='Summary', index=False)  # 四種情境的平均
    scenarioDataFrame.to_excel(reportWriter, sheet_name='Days', index=False)  # 120 天的明細


scenarioLabels = ['A Normal', 'B Peak', 'C Peak +1 picker', 'D Peak +all']  # 圖上用英文 中文會變方框

plt.figure(figsize=(8, 4))  # 第一張 總流程時間
plt.bar(scenarioLabels, scenarioSummary['總流程時間'], yerr=scenarioSummary['總流程時間半寬'],
        capsize=5, width=0.5, color='steelblue')  # 黑線是 95% 信賴區間
for barIndex, cycleTime in enumerate(scenarioSummary['總流程時間']):  # 標上數字
    plt.text(barIndex, 2, f'{cycleTime:.1f}', ha='center', color='white')
plt.title('Average Cycle Time by Scenario (30 days)')
plt.ylabel('Minutes')
plt.tight_layout()
plt.savefig(f'{outputFolder}/Scenarios_CycleTime.png', dpi=300)
plt.show()

waitingData = scenarioSummary[['揀貨等待', '覆核等待', '包裝等待']]  # 第二張 三站等待
waitingData.columns = ['Picking', 'Checking', 'Packing']
waitingData.index = scenarioLabels
waitingChart = waitingData.plot(kind='bar', figsize=(8, 4), rot=0, width=0.75,
                                color=['steelblue', 'darkorange', 'seagreen'])
for barGroup in waitingChart.containers:  # 標上數字
    waitingChart.bar_label(barGroup, fmt='%.1f', fontsize=8)
plt.title('Average Waiting Time by Station (30 days)')
plt.ylabel('Minutes')
plt.tight_layout()
plt.savefig(f'{outputFolder}/Scenarios_WaitingTime.png', dpi=300)
plt.show()
