# Z30 Viewfinder

Z30 构图取景器 PRO — 拍照时只管构图：参考线、曝光模拟、景深计算、黄金时刻。

- `index.html` / `manifest.json` / `sw.js` — PWA 本体（离线可用）
- `app/` — Android WebView 壳工程（离线打包，含摄像头权限）
- `.github/workflows/build-apk.yml` — 推送后自动打包 APK 并发布到 Releases

## 版本

- v1.2 (versionCode 3)：「玩练」改版 — 灵感库 36 个场景补充光圈/快门/ISO（与学习页参数速查同源）+ 构图建议 + 一键应用参考线；新增「构图方案推荐」（8 种方案，含示意图与适用场景）、「安全快门计算器」、「曝光速查表（阳光十六法）」；移除构图练习卡与拍摄日志。曝光三角模拟重绘四张场景图，新增分参数 EV 偏差、等效曝光一键切换、切场景回到参考曝光、挑战不再白送达成
- v1.1 (versionCode 2)：升级为 V5 单文件版页面（图标与 manifest 内嵌 data URI），Service Worker v2（页面网络优先，推送更新后打开即生效；静态资源缓存优先）
- v1.0 (versionCode 1)：初版

## 测试

`tests/smoke_test.py` — 本地起静态服务后运行，用无头 Edge 渲染页面并模拟点击，输出 PASS/FAIL 清单。
