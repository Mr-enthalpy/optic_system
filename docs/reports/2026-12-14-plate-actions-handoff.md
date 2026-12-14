# 低开销执行会话交接 · E1_PLATE_ACTIONS_01

接手前读根仓和成员仓 AGENTS.md、光学仓 docs/psf-current-state.md 和[干预预登记](2026-12-14-plate-actions.md)。本文件不授予启动权限。只有操作者明确启动本组后，才连接并操作设备。独立会话，仅 M01–M06；不启动 X04 或密集组，不访问保留波段。

## 准备

确认自 X03 后干板架、手机黑屏、光路、光纤及线缆均未改动，遮挡位置为小孔前，操作者可在约 2–3 小时内配合八轮插拔。若发生重搭、未计划调节或现场冲突，先暂停。沿用[上轮预检](2026-12-13-plate-cross-handoff.md)的 ADB 目标、服务、真实参考能力、设备序列号、原始归档及容量检查。执行前核实单色仪已处于光栅 1、550 nm 且停稳；错误初态不自动纠正。同名会话存在时先对账，禁止覆盖。私有 wave.py 中读取设备序列号与实验机 SDK 目录，分别赋给 $tlsSerial 和 $sdkDir。使用光学仓根目录和成员虚拟环境。

~~~powershell
$py = '.venv/Scripts/python.exe'
$ops = 'outputs/p0_oap_split_20261210_ops'
$dense = 'outputs/e1_dense_v2_20261211_ops'
$plate = 'outputs/e1_plate_550_01_ops'
$env:UDC_PACKET = 'e1_plate_actions_01'
$env:UDC_SESSION = 'E1_PLATE_ACTIONS_01'
$env:UDC_CONFIG = 'docs/reports/2026-12-14-plate-actions.json'
~~~

启动授权后，首次上传运行以下一行，要求逐字节核验 25 个 JSON。若缺本地包，用 scripts/prepare_udc_condition.py 以本配置和 outputs/e1_plate_actions_01 生成。重开 shell 时只重设变量。

~~~powershell
& $py "$ops/stage.py"
~~~

## 逐计划操作

每次启动一个长运行子进程，保留会话 ID。示例为首计划，逐次更新 $idx 至 23。使用新入口 --actions，旧 cross_step.py 固定 X 包且只支持一次确认，不能用于本组。

~~~powershell
$idx = 0
& $py -u experiments/udc_hdr_psf/plate_550.py --actions --session $env:UDC_SESSION --ops $ops --dense-ops $dense --plate-ops $plate --tls-serial $tlsSerial --sdk-dir $sdkDir --hardware --file-confirm --index $idx
~~~

进程打印 Confirm 状态和本次唯一 token 路径后，核对相邻的 ready.json 及计划、尝试号和事件。仅收到操作者对应动作确认后，用另一 shell 将对应单词写到程序打印的确切路径。可用下例独占写入，$tokenPath 为打印路径，$answer 为 INSERTED 或 REMOVED。禁止提前写、覆盖、跨事件复用。每条提示等待上限 300 s，实际动作时间预算更短。终端可交互时也可省去 --file-confirm，逐次响应 stdin。

~~~powershell
$tokenPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($tokenPath)
$pending = $tokenPath + '.' + [guid]::NewGuid().ToString('N') + '.tmp'
[IO.File]::WriteAllText($pending, $answer, [Text.Encoding]::ASCII)
[IO.File]::Move($pending, $tokenPath)
~~~

| 块 | 前暗 | 第一锚 | 第二锚及额外动作 | 后暗 |
|---|---:|---:|---|---:|
| M01 A | 0 | 1 | 2 保持开放 | 3 |
| M02 B | 4 | 5 | 6 等提示插入、再等提示拔出 | 7 |
| M03 C | 8 | 9 | 10 自动调谐往返，保持开放 | 11 |
| M04 C | 12 | 13 | 14 自动调谐往返，保持开放 | 15 |
| M05 B | 16 | 17 | 18 等提示插入、再等提示拔出 | 19 |
| M06 A | 20 | 21 | 22 保持开放 | 23 |

- 第 0 号先自动读静置基线。每块前暗 INSERTED（连续已确认的遮挡可沿用），第一锚等提示提醒拔片并确认 REMOVED。首锚闭合后立即启动第二锚。A/C 第二锚无人工提示，程序自行等待。B 第二锚在第一锚发起约 3 分钟后出现 insert 提示，立即通知操作者，确认 INSERTED；约 30 s 后出现 remove 提示，再通知并确认 REMOVED。两次都应尽快响应。第二锚完成后立即启动后暗，等提示提醒插片并确认 INSERTED。
- 保持每块两暗中点 ≤25 min（2026-12-14 修订，原为 ≤20 min；见预登记文首修订）。逐批核对归档、参考谱 UUID 与哈希、重力、动作和初末波长。两锚实际间隔 375–465 s，动作在 +179 至 +270 s 开始、+360 s 前结束。不得另加 450 nm 拍摄或手动调谐。
- 每块后等进程正常结束，查 qc-04/08/12/16/20/24.json。仅本诊断中 continue_allowed=true 才可继续，位移造成的 passed=false 如实登记。双锚的 within_block=true 为主要结果。文件缺失、失败退出、意外触碰、计时失效、发生未登记动作、设备异常或判据不可用立即暂停。出错先检索手机与两端回执、动作日志和原参考 UUID，禁止直接重跑、重拍或新建会话绕过检查。QC 单独恢复仅在闭块索引将 --hardware 替换成 --qc-only，省去 --file-confirm。`continue_allowed` 为全会话累计量；若已发生失败块而经授权继续，必须用 `--override-qc <授权json>`，记录被拒 QC 的 SHA256 与理由，不得手改 QC 文件或改判据。
- 23 号后暗完成即停，保持遮挡。报告六对有符号位移、同序帧、相位、通量、实时间隔、重力、偏差和归档数量，另列跨块及对首锚结果。按预登记汇总两遍 B−A、C−A，注明时间与混淆。更新执行报告和续接状态，提交推送光学仓并核对远端，不更新 Meta 指针。
