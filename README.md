# Z30 Viewfinder

Z30 构图取景器 PRO — 拍照时只管构图：参考线、曝光模拟、景深计算、黄金时刻。

- `index.html` / `manifest.json` / `sw.js` — PWA 本体（离线可用）
- `app/` — Android WebView 壳工程（离线打包，含摄像头权限）
- `.github/workflows/build-apk.yml` — 推送后自动打包 APK 并发布到 Releases

## 版本

- v1.1 (versionCode 2)：升级为 V5 单文件版页面（图标与 manifest 内嵌 data URI），Service Worker v2（页面网络优先，推送更新后打开即生效；静态资源缓存优先）
- v1.0 (versionCode 1)：初版
