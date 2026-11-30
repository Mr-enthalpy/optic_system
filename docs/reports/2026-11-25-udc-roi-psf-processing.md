> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# UDC 原始观测裁剪与单位总和 PSF（2026-11-25）

用户要求核对前图是否来自 RAW，并按既有管线裁剪、归一化。前图确实来自[逐波段参数实拍](2026-11-25-udc-band-camera-parameters.md)的原生 RAW：每档三帧算术平均后显示 128×128 局部，未扣背景、归一化或去马赛克；它不是已归一化的 PSF。本项在已有 31 档确认观测上执行离线分析，没有拍新帧、控制 TLS/相机或改变实际采集版本。

## 复用入口、版本和坐标

实验机仍使用实际采集源码 **`5d97dc8e1ebbf9d783c38f8f59836e7419b93f98`** 的 `load_udc_measurement(..., roi=ROI(...))`，从每档被选中的确认 run 读取全部三帧原生 planes，保留原 DN 均值。31 档都是名义 400–700 nm / 10 nm 步长、ISO100、579–783 µs；没有混入搜索档或最终重复参考代替该档确认。Android 实际应用源码仍为 **`360df7df23283636458e7422d2a44b6c6947174f`**。

所有波段使用同一 acquired-frame ROI，不逐波段移动或重对齐：

| 用途 | 半开 `(x,y,width,height)` | 输出采样 |
|---|---|---|
| 原始范围留存/边缘诊断 | `(1056,878,1024,1024)` | 原 DN 均值 |
| 沿用旧流程的主裁剪 | `(1312,1134,512,512)` | 原采样 512×512；2×2 平均后 256×256 |
| 紧凑核心比较 | `(1504,1326,128,128)` | 2×2 平均后 64×64 |

主裁剪参考 550 nm 确认均值图峰值 `(1568,1389)`，按共享 ROI 取整后将起点向下对齐到偶数 acquired-frame 坐标。所有起点 parity 为 `(0,0)`；这仅定义 2×2 单元，不是物理 sensor/CFA 原点校准。没有把 UDC 文件伪装为 LCD FullFramePSFSurvey 或移用其 Pupil/Camera/SensorCenterProfile。

归一化数组操作提取到 `tasks/measurement/intensity.py`，LCD 原有 `tasks.psf.roi.relative_response` 委托同一实现；操作返回副本、保留有符号值，归一化要求正且有限的总和。共享实现和离线处理版本为 **`7856e507b8442cf5af3796070fb1e19ee3eb88d8`**，在开发机执行；它没有被重新部署成采集宿主版本。

## 处理规则

沿用既有 ROI/背景/2×2 单元平均/有符号单位总和规则。对三帧均值裁剪 `I`：

```text
b = 64 + mean_border(I - 64)
S = I - b
P = mean of each nonoverlapping 2×2 cell in S
h = P / sum(P)
```

512 ROI 使用 40 native-pixel 边框；128 核心使用 16 pixel 边框。因没有匹配这些亚毫秒曝光的暗场，本项采用已有的边框背景分析方式，**没有拿 10/40/100 ms 暗场冒充匹配暗场**。扣声明黑电平再扣边框残差，数值上等价于扣原 ROI 边框均值。背景可能包含弱信号，不能据此证明尾部全部保留。

所有输出均为 **unit sum，不是 unit peak**。原始 DN 裁剪、背景扣除后有符号副本、归一化前总和及其曝光缩放值分别保留；每档曝光不同，单位总和仅用于形状表示，不保留辐射幅度或证明源功率/QE 校准。不去马赛克、不降噪、不去坏点，不在数值数据中截掉负残差。预览以共同正值对数色标显示，非正值仅在图中显示为黑色。

## 真实观测复核和结果

- 31 档原生 ROI 均与此前已独立验证的全幅均值对应切片**逐像素精确相同**。接收端核对整个原 DN ROI NPZ SHA256，并逐档核对数组 SHA256。
- 保存文件回读后，从原始 DN 使用独立的 `I - mean_border(I)` 公式重算，两种裁剪的 PSF 与保存数组一致；所有 31 档数值有限，单位总和最大误差为 **4.44×10⁻¹⁶**，原 DN 未改变。
- 原采样单位总和 PSF 与 2×2 单元 PSF 之间的块求和关系通过检查；文件不依赖 pickle。
- 此次共享操作、历史 ROI 路径及 UDC 路径专项 **50 passed in 2.14 s**。首次测试被 Windows 沙盒临时目录权限阻断，保留该目录，改用全新目录执行通过；没有把权限错误当成代码通过。未重复完整软件套件，未执行新的硬件采集。

弱尾部存在明显限制：512 ROI 的 `sum(abs(negative h))` 为 **0.754–1.255**，128 核心为 **0.0421–0.0581**。前者说明三帧均值大范围外围的背景/噪声残差不可忽略；这些是有符号经验响应，**不是已验证的非负物理卷积核**。将负值直接归零会引入整流偏差，本项没有用这种方式改善外观或伪装成新观测。较小 ROI 同样不代表全 PSF 能量覆盖；不据此给出完整能量百分比或光谱恢复性结论。

## 留存和读取

开发机私有 `outputs/udc_psf_20261125/source/` 保存收到的原 DN ROI 与来源清单；`processed/` 保存：

- `psf_kernels.npz`：`psf_unit_sum [31,256,256]`、`psf_unit_sum_native [31,512,512]`、`psf_unit_sum_compact [31,64,64]`，以及波长、曝光、ISO、两种 ROI。
- `roi_analysis.npz`：512 ROI 原 DN、背景扣除后有符号副本、背景估计；`measurements.csv` 保留归一化前幅度和质量诊断。
- `psf_manifest.json`、`files.json`、`readback_and_display.json`、读取说明 `README.md`，以及 `psf_atlas_v2.png` / `psf_references_v2.png` 预览。早期预览也保留，没有覆盖测量。

可用 `np.load('psf_kernels.npz', allow_pickle=False)['psf_unit_sum']` 读取主版本；按 `wavelength_nm` 查找波段，不假定重建成员的 21 档协议已改变。生成脚本位于本次私有逐波段实验记录，源文件和机器配置未提交。

关键 SHA256：原 DN ROI NPZ `8810fecb4cad8e98d09740673f94b15e717ff253e22ed359116411f78d62591e`；归一化 PSF NPZ `0c9f3401ee507bae88f1554184547a4b8cb17c2def1030b5636414fc301ac876`。完整原生 RAW/DNG 和全幅解码仍留在实验机；本项不删除、迁移或覆盖原始观测。派生结果已复制到原会话下的独立新目录 `psf_processed_20261125`，接收方 **11 个结果文件 SHA256 全部一致**；没有更新采集 checkout 或重跑观测。

本项完成的是已有观测的可追溯 ROI 和归一化结果。只有三帧确认、无匹配短曝光暗场、无带通滤波片且源带宽/纯度未知等限制仍在；归一化不能取代这些实验验证。Meta gitlinks 未推进，重建实现和冻结协议未改变。
