# Z30 Viewfinder

Z30 构图取景器 PRO — 拍照时只管构图：参考线、曝光模拟、景深计算、黄金时刻。

- `index.html` / `manifest.json` / `sw.js` — PWA 本体（离线可用）
- `app/` — Android WebView 壳工程（离线打包，含摄像头权限）
- `.github/workflows/build-apk.yml` — 推送后自动打包 APK 并发布到 Releases

## 版本

- v1.5.1 (versionCode 7)：打包流程修复 — `app/src/main/assets/index.html` 旧副本与根目录脱节，导致 APK 打包旧页面（v1.5 的 APK 实际为 v4.5 内容）；删除副本改为 CI 构建时从仓库根目录复制 index/manifest/sw（单一来源），冒烟测试新增防脱节检查。v1.5 APK 请以本版为准
- v1.5 (versionCode 6)：监看模块两处修复 — (1) RGB 波形轨迹线原实现误用全图直方图均值，画成了水平直线，改为逐列 R/G/B 中点连线，波形随画面起伏；(2) 峰值/斑马/假色叠层原把固定 160×90 采样铺满整个取景框，与 object-fit:contain 的实际画面错位（3:2/竖幅尤甚），改为采样缓冲随画面比例变形 + contain 矩形对齐绘制，letterbox 区不再误染。新增 3 项回归测试（共 80 项）。页脚 v4.6
- v1.4 (versionCode 5)：融合两个 GitHub 开源工具的可离线部分 — (1) 1dlut-z30-filters 的 40 套内置影调曲线规格（JS 等价复现 curve_from_spec，逐点核对），新增影调库/分类筛选/曲线图/照片前后分界对比/PNG 导出/C1–C9 槽位规划；(2) 帧澈 ZENCHE 的监看思路（RGB 直方图与波形、峰值对焦、斑马纹、假色，基于本机画面实时计算）与联机参数助手（Z30 USB VID/PID、PTP/IP 15740、FTP/HTTP/WebDAV 参数生成、Nikon 术语映射、USB 连接清单）。Android 外壳新增外链 JS 桥，下载页/文档在系统中打开。页脚 v4.5
- v1.3 (versionCode 4)：采纳 v4.3 页面（前后摄像头切换、摄像头故障分类诊断）；全线融入 35mm f/1.4 定焦——场景参数速查（人像/美食/夜景/暗光给出定焦与套机头两套光圈）、景深计算器新增 f/1.4-f/2 档（35mm 按定焦、其余焦段按套机头限制并自动收拢）、曝光模拟新增 f/1.4 档、焦距速查与文案更新
- v1.2 (versionCode 3)：「玩练」改版 — 灵感库 36 个场景补充光圈/快门/ISO（与学习页参数速查同源）+ 构图建议 + 一键应用参考线；新增「构图方案推荐」（8 种方案，含示意图与适用场景）、「安全快门计算器」、「曝光速查表（阳光十六法）」；移除构图练习卡与拍摄日志。曝光三角模拟重绘四张场景图，新增分参数 EV 偏差、等效曝光一键切换、切场景回到参考曝光、挑战不再白送达成
- v1.1 (versionCode 2)：升级为 V5 单文件版页面（图标与 manifest 内嵌 data URI），Service Worker v2（页面网络优先，推送更新后打开即生效；静态资源缓存优先）
- v1.0 (versionCode 1)：初版

## 测试

`tests/smoke_test.py` — 本地起静态服务后运行，用无头 Edge 渲染页面并模拟点击，输出 PASS/FAIL 清单。
