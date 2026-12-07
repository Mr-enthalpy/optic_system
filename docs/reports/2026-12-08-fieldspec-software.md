# FieldSpec 参考谱采集入口

开发机通过可选的 `fieldspec` 高层 SDK 采谱。与 `devices/tls_service.py` 相同，设备模块延迟导入，连接由调用者显式建立。FieldSpec 使用自己的 TCP 会话。每个计划可以连续取多条谱，采集过程中沿用当前仪器设置。开发机成员虚拟环境已从 FieldSpecCaptrue 本地检出以 editable 方式安装 0.1.0，本次验证的驱动提交为 `8ef08af0`。运行前核对源码版本，editable 安装会跟随该检出的变更。

在其他开发环境中，以对应解释器执行 `python -m pip install -e <FieldSpecCaptrue检出路径>`。适配层位于 `devices/fieldspec_service.py`，单计划入口为 `scripts/capture_fieldspec_reference.py`。运行时使用含 data_partition 的计划包，输入明确的 session、plan-id 和参考头遮光状态。封存计划自动使用 sealed_validation 子树。仅打印完成收据的路径。

无设备演练可在第一个终端执行 `fieldspec simulate --port 18080`，在另一个终端使用同一环境：

```powershell
python scripts/capture_fieldspec_reference.py --simulator --host 127.0.0.1 --port 18080 --packet <计划包目录> --plan-id <计划ID> --session smoke --root <测试输出根> --reference-head open --scans 4 --repeat 2
```

现场另行授权后用 `--hardware`、实际仪器地址和必要的 `--bind` 指定本机网卡，实机配置为 fieldspec4-fr。参考头遮挡时选 occluded，与手机计划的遮光条件分别登记。每条谱独立保存 SDK 原始 BIN、CSV、JSON 和 reference.json。收据记录 SDK 请求起止 UTC、源类型、设定波长、计划哈希、扫描数及两文件摘要。明确知道对应 run 时可传 `--phone-run-id`，未绑定时留空。关联到同一计划只支持同设置比较，逐批重叠须另核对两台主机时钟和曝光窗口。

读取一条开发谱可用 `fieldspec inspect <spectrum.csv> --json`。保留波段的元数据与响应一起隔离。出现异常时保留当前目录，只有完成 SDK 回读且关联收据发布成功的样本计作完成。重试分配新的样本目录，若中断已留下原始文件，应先对账再决定是否重新取谱。

本轮用实际 SDK 的环回模拟器执行了两个连续请求，两份模拟保留角色记录分别写入 synthetic/sealed_validation，均经 SDK 回读校验，并以安装后的原生 CLI 再次检查一份。尚待现场绑定的事项包括分光镜光路标识、耦合、暗谱、时间偏差和仪器参数。该入口独立运行，手机采集程序尚未联动调度参考谱。
