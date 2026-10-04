# 方拓工作室 Android 壳

WebView 套壳，首页 https://fangtuo.top/ ，词汇远征（letuluvme-hub.github.io）也在 App 内打开，
其余外链交给系统浏览器。

壳里补上的几样 WebView 默认不通的东西：

- **朗读**：`assets/bridge.js` 在页面脚本之前注入，用系统 TextToSpeech 顶替 `window.speechSynthesis`，
  站点代码不用改。UA 里去掉了 `; wv`，否则 `assets/tts.js` 会跳过 Web Speech 直接走有道音频。
  手机上没装英文朗读引擎时，`tts.js` 会照旧退到有道音频。
- **录音**：口试练习的 `getUserMedia`，用到时才申请麦克风权限。
- **导入**：`<input type=file>` 弹系统文件选择器。
- **导出**：`<a download href="blob:...">` 由注入脚本读出内容，原生写进系统「下载」目录。

## 构建

需要 JDK 17+ 和 Android SDK（platform 35、build-tools 35）。

```bash
cd android
echo "sdk.dir=/path/to/android-sdk" > local.properties
# 签名：keystore 不进仓库，从环境变量读
export FANGTUO_KEYSTORE=/path/to/fangtuo-release.jks
export FANGTUO_KEYSTORE_PASSWORD=...
./gradlew assembleRelease
# 产物：app/build/outputs/apk/release/app-release.apk
```

升级版本时改 `app/build.gradle` 的 `versionCode`（每次 +1）和 `versionName`。
**必须用同一个 keystore 签名**，换了证书手机上无法覆盖安装，只能卸载重装，本地数据（学习进度）会丢。
