# System B PSF research status, 2026-12-01

**Evidence snapshot, not the live work queue.** For the subsequent user-directed parallel physics/metrology plan and current step, use the [roadmap](../roadmap.md) and [handoff](../psf-current-state.md). That plan supersedes the serial work priority described below, while preserving the findings and limits.

For a component-based synthesis, read the [current PSF component stage report](2026-12-02-psf-component-stage-report.md): established primary structures, supported secondary features, unresolved contributions, and research questions. The index below retains the detailed evidence trail.

The Axon 20 measurements support an ordered diffraction array, repeatable weaker lattice classes, and a broad illumination-dependent envelope. They do not yet identify unique physical orders, a separately measured scattering halo, or accepted model kernels. A/B/C below are phone poses within system B; system A's LCD kernels remain the reconstruction protocol's inputs.

## Evidence and report index

| Work | Current finding | Owning report |
|---|---|---|
| Apparatus and modelling contract | Equivalent periodic complex transmission, cross terms retained; source, calibration, acquisition and system response all contribute to uncertainty | [Register](2026-11-30-apparatus-register.md), [contract](2026-11-30-psf-model-contract.md) |
| B1 initial collapse | Negative result preserved | [B1 result](2026-11-30-b1-collapse-result.md) |
| Three-pose acquisition | Native data, matched darks and C600 correction recorded; acquisition commit distinct from current software | [Acquisition](2026-12-01-ghost-series-acquisition.md), [retake](2026-12-01-c600-retake.md), [quantitative analysis](2026-12-01-three-pose-analysis.md) |
| Stability | Same-band shape changes remain after recentering; cross-band residuals cannot be assigned solely to wavelength | [Follow-up](2026-12-01-three-pose-followup.md) |
| Ordered geometry | Visual inspection, position periodicity and masked autocorrelation agree on a 2D array | [Lattice exploration](2026-12-01-lattice-exploration.md) |
| Component separation | 60 band/pose/parity groups retain weak classes beyond the strongest supercell; pose B consistently prefers a half-cell component | [Joint components](2026-12-01-grid-guided-components.md) |
| Finer lattice and energy | Half-cell information survives a first-order shape control, but local aperture signals are background/overlap sensitive | [Finer-grid results](2026-12-01-finer-grid-result.md) |
| Broad halo and ghosts | B/C550/600 retain positive broad remainders under tested subtraction choices; B500 is subtraction-sensitive. Known remote ghost cores are outside the analysis domain; A's overlapping ghost remains unresolved | [Halo results](2026-12-01-halo-result.md) |
| Raw-domain decomposition | Broad wings and smooth background exchange substantial sampled signal with little repeat-prediction penalty. Half-cell integrals are conditional; block prediction fails where local peaks lack training support | [Raw halo components](2026-12-01-raw-halo-components.md) |
| Supported spatial validation and extended wings | Weighted/unweighted peak support repaired; short-exposure central peak and outer candidate sources included. Structured residual remains; no unique non-wing energy attribution or new half-cell energy conclusion | [Supported halo wings](2026-12-01-supported-halo-wings.md) |
| Directional residual controls | Single-exposure, gain/response and dark-endpoint controls retain residual; tested shared core shapes do not resolve it, and bounded local position updates worsen held prediction | [Pipeline and peak controls](2026-12-01-residual-pipeline-controls.md) |
| Ghost return path and pose A | Product identification establishes a powered OAP, not a plane fold. A near-focus external return can reverse motion, but the simple model disagrees at the reported 115 mm source distance. Internal UDC reflections remain a competing mechanism; A subtraction is unvalidated | [Ghost return model](2026-12-01-ghost-return-model.md) |

The initial B-pose vectors at 550 nm are approximately `(4.76,6.52)` and `(-4.76,6.58)` acquired px. Their union with the half-cell class admits a finer near-rectangular candidate with vectors `(4.762,-0.028)` and `(0,6.548)` px. This is an image-coordinate hypothesis, not an absolute display pitch or recovered OLED layout.

## Historical component-analysis stopping point (superseded work priority)

Work is focused on identifying and constraining the broad envelope before returning to half-cell energy assignment. Peak wings, unresolved overlap, source angular/spectral properties, ghost wings, calibration/processing and finite system response remain possible contributors. A residual is not automatically a defect in the physical PSF model. Do not absorb unmeasured source or pipeline effects into new optical parameters merely to reduce error.

Raw-domain joint fits now provide conditional half-cell sample integrals, not admitted order energies. In the tested family, B550 is comparatively stable while B600 changes across exposure; broad-wing/background attribution and spatial extrapolation remain unresolved. See the raw-domain report for the negative checks and limits.

The subsequent supported-halo analysis repairs the nearly invisible local-column failure in spatial validation and explicitly tests central/outer-source wings. Structured residuals persist under those controls; attribution remains open. Current work prioritizes that residual rather than advancing half-cell energy estimates.

The latest controls do not justify an independent scattering parameter. Pose A can supply masked/conditional sensitivity evidence, but has not been admitted as a fully ghost-subtracted PSF. The operator-confirmed folded illumination geometry and reflective source-end assembly are recorded in the apparatus register. The OAP specification invalidates the earlier plane-fold interpretation. The external candidate must explain both the reported distance and reversed motion; its wavefront, aperture feasibility and intensity predictions remain unvalidated. Collimation was the alignment goal, not an independently measured result.

T1 positions, T2 order energies and T3 full PSF remain separate and unaccepted. High-pass local coefficients are not integrated energies. No system B kernel has been admitted to reconstruction, no hardware redeployment follows this source publication, and no new acquisition was performed during this consolidation.

## Reproducibility and storage

Detailed reports retain the real acquisition versions, input hashes, script hashes, domains, masks, limitations and checks. Raw frames, environments and generated outputs remain outside Git. The later joint-component, finer-grid and halo outputs reside in the local private analysis directory; earlier reports separately document the batches copied to the acquisition host. Publishing these reports does not imply all private artifacts were uploaded or independently reproduced on another machine.

The early [diffraction/ghost observation note](2026-11-30-diffraction-observations.md) is retained as historical exploration. Its fixed-background diagnostic must not replace the subsequent matched-dark analysis.

The [source publication record](2026-12-01-source-publication.md) documents branch consolidation and the full no-hardware regression separately from scientific acceptance and historical acquisition versions.

## I1 后续证据

[最小候选协议](2026-12-01-i1-minimal-protocol.md)已提交并执行；[离线结果](2026-12-01-i1-offline-result.md)记录复系数合成检查与 240 个条件模型，未识别稳定物理比例。[E1/E2 方案](2026-12-01-e1-e2-experiment-protocol.md)已按操作者条件整理，光谱仪配置明确延期，无新硬件实验。

## I2 后续证据

[相干有限瞳结果](2026-12-01-i2-result.md)：完整交叉项在 14/16 条件优于独立级次强度和，奇偶比例的重复条件跨度减小；瞳尺度触边，未识别真实传播参数。光谱仪配置继续延期，无新硬件实验。

## I2 稳健性更新

[扩展瞳与源平均结果](2026-12-01-i2-robustness-result.md)未稳定复现首轮相干优势：各自选优 C/D 长档中位比 1.0133，去偏置角向比 1.0215。真实物理参数仍未识别，光谱仪配置继续延期。

## I2 固定假设检查

[几何、包络与域外截断结果](2026-12-01-i2-nuisance-result.md)：495 候选完成。几何压力可改变少数配置，包络影响可被幅相/尺度吸收；多数截断变化小，但 C550/C600 第二折近抵消解是显著例外。相干收益仍不稳定，未取得独立光晕或半胞能量。数值审计、离线全帧审计与 E1/E2 的边界已列明；光谱仪配置继续延期。执行位置以状态页为准。

## 2026-12-02 外域观测和近抵消数值审计

[新报告](2026-12-02-i2-coverage-stability-result.md)区分三类问题：原模型的截断敏感性、不同起点的优化结果、极端新解的浮点抵消。已有原生裁剪提供 0.14–0.28λ 格点对比；鬼影附近有合成正信号但曝光不相容，不能独立分离远翼。全帧访问待操作者恢复，尚未完成全帧逐帧审计。光谱仪配置继续延期。

## 当前阶段综合报告

[2026-12-02 成分阶段报告](2026-12-02-psf-component-stage-report.md)按主成分、次成分、未定成分与研究问题汇总至 `1d8b03e` 的证据。旧成分报告保留为快照；当前执行状态仅维护于状态页。本次为文档综合，无新增采集或拟合。

## 2026-12-02 阶段方向更新

[阶段决策](2026-12-02-expanded-experiment-decision.md)结束以旧数据成分分离/优化为主的阶段，转入 E1/E2 扩展观测主线。[分层设计](2026-12-02-e1-e2-expanded-design.md)区分密集基准、参数筛选、关键状态扩展与独立验证；原 I1/I2 解释冻结为探索性基线，不代表验收。本次无新硬件或拟合。执行进度仅在状态页维护。

## E1/E2 操作准备

[操作协议](2026-12-02-e1-e2-execution-protocol.md)按光路配置组织；[能力和存储审计](2026-12-02-acquisition-readiness-audit.md)记录 79 项合成测试、95 计划草案、容量预算及远端不可访问。没有启动硬件或删除历史数据。
