> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# Axon 20 主衍射与鬼影重拍工作计划

版本为拍摄前计划。起始姿态 A 已由实验员就位。源端 50 µm 出口小孔、750 mm 布置、软件黑屏、ISO 100、全帧 RAW_SENSOR、shading off 和 high_quality tonemap 贯穿全轮。姿态 B、C 只在上一个姿态采完并核查后调整。无绝对入射角要求。

## 现场顺序

| 步骤 | 实验员动作 | 采集与检查 |
|---|---|---|
| A 预览与冻结 | 保持起始姿态、光束畅通 | 用 450、650、白光做稀疏曝光预览，必要时查 550。查看 decoded 帧及 summary，确认短档核心未截顶、长档能见外围点、相邻档有共同线性区。冻结单色和白光曝光表。 |
| 开场暗场 | **在源端手动插入遮光片**，保持手机、针孔、单色仪原位；明确回复已插入 | dark_start 拍两表去重并集，每档六帧。检查最长档暗帧无可辨点源、星芒或漏光。 |
| A 正式拍摄 | **手动抽出遮光片**并确认光束恢复、手机仍在 A | 一次完成 550 起始、450、650、500、600、550 结束、零级白光。每档六帧。 |
| B 正式拍摄 | 在 550 nm 预览下改变手机倾斜，使鬼影与主 PSF 分开；确认姿态 B 固定 | 完整重复 A 的软件序列。记录鬼影相对主峰的方向、位移与重叠区域。 |
| C 正式拍摄 | 再调一次，使鬼影落到另一相对位置，尽量露出 B 中受污染的级次；确认姿态 C 固定 | 完整重复同一序列。 |
| 收场暗场 | 保持 C，**手动插入遮光片**并确认 | dark_end 重拍全表并集。核查暗场漂移、漏光与逐帧曝光回读。 |
| 恢复 | **手动抽出遮光片**并确认 | restore 仅登记恢复。 |

离开每个姿态前查看全帧及核心/外围放大图，用首尾 550 的同姿态差异估计漂移。检查白光星芒、短档核心和长档鬼影均在画幅中。若没有可分辨鬼影，记录“未分离”；若采集中装夹移动，保留该次尝试，重新标明实际姿态，不能拼接成同一固定姿态。正式采集完成与科学验收分别记录。

## 脚本用法

脚本为 scripts/udc_hdr_psf/drive_ghost_series.py。在采集主机的 optic_system 环境运行。下列变量指向操作者选择的新目录、本机 adb 和该脚本。仅 plan 在省略 --freeze 时无写入且不访问设备。

```powershell
# 示例梯度，仅供预览和容量估算；根据本轮预览决定正式值。
$mono = '100,400,1600,6400,25600,102400,400000'
$white = '25,100,400,1600,6400'
python $driver plan --mono-us $mono --white-us $white
python $driver preview --output $newPreviewDir --adb $adb --source 450 --tiers-us 100,6400,400000 --confirm plate-out-A
# 每个预览使用新目录。检查后按实际选档创建新的正式会话。
python $driver plan --mono-us $mono --white-us $white --freeze $session
```

正式命令格式为 `python $driver run <stage> --output $session --adb $adb --confirm <confirmation>`。可传 --serial 和 --camera-id 选择设备。每次命令只处理一个阶段并退出。确认值只能在实验员完成对应动作并回复后传入，禁止将下表串成无人值守批处理。

| stage | confirmation |
|---|---|
| dark_start | plate-in-A |
| A | plate-out-A |
| B | ghost-moved-B |
| C | ghost-moved-C |
| dark_end | plate-in-C |
| restore | plate-out-C |

调整 B/C 时，可用已有实时预览或单独的 preview 命令检查 550 nm；相应确认值为 plate-out-B、plate-out-C。正式会话目录保留 protocol.json、progress.json、各次尝试的 TLS 回读、原生 run ID、逐帧结果和全帧数据。每次重新执行中断的阶段，都要重新确认当前物理状态；脚本跳过已记录成功块，给新的尝试分配新目录。硬中断留下 running.lock 时先核对是否仍有采集进程和未登记的完整块，再处理锁。导出、解码、帧数或精确暗场曝光匹配失败均不能放行。计划预估整轮空间，开始前按实际可用空间核对；原始文件保留。

## 分析交付

先在每个 CFA 平面定位可重复的单色峰，使用相对主峰坐标及 r/λ 窗跨波长匹配。白光图独立检查预测芒向。同波长跨姿态登记主点阵、鬼影候选位置、覆盖和不确定度。优先使用另一姿态中露出的干净观测；鬼影相加模型需在第三姿态检验后才用于数值扣除。输出原始路径、未修正和修正估计、污染掩膜与无法恢复区域。T1、T2、T3 按各自判据评估。
