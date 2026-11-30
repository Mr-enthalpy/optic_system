> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# 新 UDC 管线首次暗场实拍验收（2026-11-25）

用户明确要求使用新管线在实验机实拍，并在本次执行前重新确认“已完全遮挡，可以拍暗场”。随后执行 ISO100、10/40/100 ms 各 10 帧的预定序列，取得 **30 帧 RAW_SENSOR 和 30 个 DNG**。新版任务的 capture -> selected-run export -> decode 成功路径已实际完成；原始数据、解码和终态记录通过独立复核。

这是一次真实手机暗场的工程链路验收，不是纯传感器噪声、辐射线性、点源 PSF 或波长编码验收。承接[管线重设与软件验证](2026-11-25-udc-task-pipeline.md)；此前报告中的“尚未实拍”是当时状态，本报告新增此次实拍事实。

## 真实条件和来源

- 用户确认从外部完全遮挡前摄、保持手机位置和屏幕亮度，并保持实验机开发环境窗口打开。遮挡材料、残余环境/屏幕漏光和传感器温度未独立测量。
- 新宿主任务管线实际源码为 **`5d97dc8e1ebbf9d783c38f8f59836e7419b93f98`**，运行前核对 HEAD 和干净状态。后续文档提交没有被当作此次采集版本。
- 手机为 ZTE A2121，既有 Camera2 RAW Probe **0.2 / versionCode 2**；原生批次记录的实际应用源码为 **`360df7df23283636458e7422d2a44b6c6947174f`**、source_dirty=false，源码 SHA256 为 `766a90cca2b5f9a31168a7e20ec96796382ffe077c669e1a51bfb9f4c73f550c`。宿主任务提交与 Android 应用提交分别保留。
- 前摄 RAW_SENSOR，3264×2448，little-endian uint16。每 plane 15,980,544 bytes，rowStride=6528、pixelStride=2；16-bit 容器不表示 16-bit ADC。手机仍声明 blackLevel 四项均 64、whiteLevel=1023、lensShadingApplied=true。
- 预检及三批原生记录均为手动屏幕亮度 mode=0、setting=108。应用保持固定黑底，OS 栏、真实光学亮度与厂商 UDC 区域显示状态仍未独立确认；本次没有修改亮度或显示控制。
- 每帧 ISO100、AE OFF，曝光回读与请求分别精确相同。请求/回读相同只确认控制，没有辐射精度含义。
- 前置检查观察到 19 个既有批次均已结束，手机/宿主空间充足。没有并行启动旧采集任务、更新 APK、Root、清空应用或删除观测。

## 实拍序列及终态

实际计划 ID 为 `udc_dark_acceptance_20261125_202211`，三档顺序和每档帧数在启动前写入私有实际计划。宿主 CLI 通过 `scripts/capture_udc.py --hardware ... --condition-verified` 执行；未调用旧版独立手工采集代替新管线。

| 曝光 | run_id | RAW / DNG | 全图均值 DN | 固定像素时间 std 中位数 / p95 DN | 单帧全图均值范围 DN | 所有帧 RAW 范围 DN |
|---|---|---:|---:|---:|---|---|
| 10 ms | run_1795609381569_742b1f25 | 10 / 10 | 64.055576 | 0.568 / 0.823 | 64.042393–64.060099 | 59–83 |
| 40 ms | run_1795609420017_5c5b6a53 | 10 / 10 | 64.017958 | 0.527 / 0.789 | 63.988210–64.256515 | 58–83 |
| 100 ms | run_1795609458066_ae3b0819 | 10 / 10 | 64.047681 | 0.568 / 0.823 | 64.005529–64.401029 | 58–83 |

宿主调用约于北京时间 20:22:59 开始、20:24:57 返回，约 118 s；SSH 退出码为 0。未自动重试或重拍。最终：

- `status/state.json`：phase=completed、stage=done、completed=true、error=null。
- `status/pipeline.json`：capture_complete=true、run_succeeded=true。
- 每批 capture_complete、phone_run_succeeded、export_complete、decode_complete 均为 true；三批原生记录各完成 10 帧。
- 三批导出仅包含各自选定的真实 run ID，没有重复导出 19 个历史批次。

## 独立观测及文件复核

1. 重读原生 planes，重新核对 SHA256、字节数、前摄来源、RAW 内存布局、请求/结果/图像关联和维度。30 个 sensor timestamp 跨批次均唯一；实际曝光/ISO符合预定值，元数据序列化问题为空。
2. 每个原始 RAW 数组与对应保存的 uint16 NPY **逐像素精确相同**。从所有原始帧重新计算均值和逐像素样本标准差，与保存数组 **逐像素精确相同**；没有排除首帧或像素。
3. 通过共享测量入口重新取 acquired-frame ROI `(817,613,128,96)`，其值与全幅均值对应切片 **精确相同**。坐标仍标为 acquired_frame、sensor_origin_verified=false，不据此宣称物理 CFA/传感器原点已校准。
4. 30 个 DNG 均检查实际存在、非空及 TIFF 文件头；**没有执行 DNG 像素解码与 RAW 的逐像素比对**，不能把文件头检查称为该项验证。
5. 在实验机独立重新计算三份原始 tar SHA256，与导出记录和管线记录一致。每份 tar 为 321,127,424 bytes：

| 曝光 | 原始 tar SHA256 |
|---|---|
| 10 ms | `cab115f94b8606a1316091372c35bdcc33dd3667e38483b65a3c27a9bb187922` |
| 40 ms | `e1b028a51b347bfe6e13c1854f74fcc0622bee1507a6f4d94a7b63833cb5b945` |
| 100 ms | `952171bc90bc74d6329e9436c434d3fb6eddf0514f1186c99eb0ae852acb0cd2` |

复查手机目录后，原有 19 个 run ID 全部仍在，新增集合恰好等于本次三批，合计 **22 批**。完整原生数据仍在手机，原生导出副本与原始 tar 保留在实验机的新目录；本地只接收小型验收 JSON/状态/计划和诊断 PNG，没有宣称完成三份 RAW 归档跨主机交付复核。

## 暗场图像和稳定性解释

三档 10 帧均值图在共同 **60–68 DN** 显示范围下目视未见明显场景结构或大面积亮区。完整均值图的 p01/p99 三档均约为 63.6/64.5 DN；存在少量较高值尾部，均值图最高约 77.8/80.1/80.4 DN，未按坏点删除。

诊断图左侧为仅显示用的四倍抽样和固定 DN 映射，所以黑电平附近的暗场呈灰色；右侧直方图使用完整像素。原始 planes 和 NPY 没有黑电平相减、降噪、强度归一化、去马赛克或坏点处理。

40/100 ms 的首帧全图均值相对其余九帧均值分别高约 **+0.265/+0.393 DN**；10 ms 的对应差约 −0.01465 DN。全部帧均纳入均值和 std，没有通过选择稳定帧改善结果，也没有把首帧差异归因于已证实的物理机制。

均值接近声明黑电平支持其作为当前设置的一次遮挡基线；不能据此证明完全无光、RAW 未经处理，或把时间 std 解释为纯读出噪声/暗电流。三档均值也不是暗电流的曝光拟合。此次未做跨时间/温度重复、真实断线或写盘故障注入；失败语义仍由此前合成测试覆盖，不冒充本次硬件故障验收。

## 证据、结论与下一项条件

实验机私有会话目录名称为 `dark_acceptance_20261125_202211`，位于预先配置的手机数据根目录。其实际计划、preflight、`pipeline/batch_NNN/export/`、`decoded/`、`status/` 和 `acceptance/` 均保留；机器绝对路径不进入源码。

本地忽略目录 `outputs/udc_dark_acceptance_20261125/` 保留实际调用/分析脚本、SSH 终态、监控快照和 `evidence/` 中的验收汇总、计划/终态、`dark_overview.png`、`frame_means.png`。`analyze.py` 从原生记录独立重核并只写新的 acceptance 输出；重跑需选择新输出目录，不覆盖此次结果。

**此次通过：新版宿主任务 + 既有手机应用的单次暗场 capture/export/decode 成功路径，以及对应数据/完成语义一致性检查。** 没有源代码修改，也没有为本次数据重复运行此前 420 项软件回归。没有执行 LCD/TLS 实验、均匀照明、点源或多波长实拍。

下一项均匀照明/点源验收需由研究人员重新布置、记录并确认真实条件后另开计划。当前暗场成功不改变此前曝光响应及物理机制限制。Meta pins、旧采集目录和重建成员未改，原始数据未公开发布。
