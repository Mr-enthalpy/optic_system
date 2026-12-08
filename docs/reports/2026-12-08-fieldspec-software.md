# FieldSpec 参考谱采集入口

## 12月9日实验机部署更新

FieldSpecCaptrue 本地源码已至 `4cdc2d8`。新增暗白参考、带证书的反射率批次及 Windows 登录启动的持久 Web 服务。上游部署记录验证了服务重启后实机历史批次的64个 ZIP 成员内容一致，未完成批次的续做另以模拟器验证。本次经实验机 SSH 只读访问环回 `GET /api/v1/status` 得到 HTTP 200、DISCONNECTED、UNCALIBRATED。此检查验证当前服务可达，未辨认运行包的 Git SHA。部署使用普通用户登录启动，端口8775，数据目录独立于程序版本。

**开发波段的建议入口。** 由实验机持久服务持有仪器连接。获准采谱后，通过 FieldSpec 原生 CLI 的 service 模式提交原始 acquire，指定 label 为 plan_id、setup 为本次 session（对应固定光路）、conditions 为参考头状态 open 或 occluded，保存返回的 measurement_id。UDC 参考臂使用原始谱与独立暗谱。上游白板、证书及反射率结果用于其相应测量流程。

开发机可通过既有严格主机密钥校验的 SSH 连接，使用本地转发 `-L 127.0.0.1:18775:127.0.0.1:8775 -N` 访问实验机环回服务。以下开发机命令只导入已知测量，不发送任何采集命令：

```powershell
python scripts/capture_fieldspec_reference.py --service-measurement <UUID> --service-url http://127.0.0.1:18775 --packet <packet> --plan-id <plan_id> --session <session> --root <archive-root> --reference-head open
```

按源测量ID、硬件来源和三个归属字段核对，下载CSV/BIN/JSON并经SDK校验后发布。收据保留仪器会话、测量时间、原始摘要及计划哈希。相同目标的重试先复核已有归档。服务重启后先查询现有UUID，再决定是否需要重新采集。时间戳与手机曝光窗的配对仍须现场核验。

共享服务会保存历史并提供预览。保留波段须在采谱前选定独立的封存实例/数据目录或既有隔离直连流程。当前导入入口只接受 development 分区；事后移动文件无法消除先前可见性。以下旧版直连入口仍可用于独立调试、隔离及模拟验证，使用前确保仪器没有其他活动会话。

开发机通过可选的 `fieldspec` 高层 SDK 采谱。与 `devices/tls_service.py` 相同，设备模块延迟导入，连接由调用者显式建立。FieldSpec 使用自己的 TCP 会话。每个计划可以连续取多条谱，采集过程中沿用当前仪器设置。开发机成员虚拟环境已从 FieldSpecCaptrue 本地检出以 editable 方式安装 0.1.0，本次验证的驱动提交为 `8ef08af0`。运行前核对源码版本，editable 安装会跟随该检出的变更。

在其他开发环境中，以对应解释器执行 `python -m pip install -e <FieldSpecCaptrue检出路径>`。适配层位于 `devices/fieldspec_service.py`，单计划入口为 `scripts/capture_fieldspec_reference.py`。运行时使用含 data_partition 的计划包，输入明确的 session、plan-id 和参考头遮光状态。封存计划自动使用 sealed_validation 子树。仅打印完成收据的路径。

无设备演练可在第一个终端执行 `fieldspec simulate --port 18080`，在另一个终端使用同一环境：

```powershell
python scripts/capture_fieldspec_reference.py --simulator --host 127.0.0.1 --port 18080 --packet <计划包目录> --plan-id <计划ID> --session smoke --root <测试输出根> --reference-head open --scans 4 --repeat 2
```

现场另行授权后用 `--hardware`、实际仪器地址和必要的 `--bind` 指定本机网卡，实机配置为 fieldspec4-fr。参考头遮挡时选 occluded，与手机计划的遮光条件分别登记。每条谱独立保存 SDK 原始 BIN、CSV、JSON 和 reference.json。收据记录 SDK 请求起止 UTC、源类型、设定波长、计划哈希、扫描数及两文件摘要。明确知道对应 run 时可传 `--phone-run-id`，未绑定时留空。关联到同一计划只支持同设置比较，逐批重叠须另核对两台主机时钟和曝光窗口。

读取一条开发谱可用 `fieldspec inspect <spectrum.csv> --json`。保留波段的元数据与响应一起隔离。出现异常时保留当前目录，只有完成 SDK 回读且关联收据发布成功的样本计作完成。重试分配新的样本目录，若中断已留下原始文件，应先对账再决定是否重新取谱。

本轮用实际 SDK 的环回模拟器执行了两个连续请求，两份模拟保留角色记录分别写入 synthetic/sealed_validation，均经 SDK 回读校验，并以安装后的原生 CLI 再次检查一份。尚待现场绑定的事项包括分光镜光路标识、耦合、暗谱、时间偏差和仪器参数。该入口独立运行，手机采集程序尚未联动调度参考谱。
