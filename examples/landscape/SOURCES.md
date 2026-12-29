# 三镜风景素材

全景来自 Free Game 3D Assets。三个下载页均标注 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。表中的文件名供可选的源视频重建使用。

| 顺序 | 来源 | 本地文件名 |
| --- | --- | --- |
| 1 | [昼空浮岛](https://3d.freegameui.net/skyboxes/anime-day-floating-islands) | `day-floating-islands.png` |
| 2 | [日落海面](https://3d.freegameui.net/skyboxes/anime-sunset-ocean) | `sunset-ocean.png` |
| 3 | [月夜星空](https://3d.freegameui.net/skyboxes/anime-night-starry-moon) | `night-starry-moon.png` |

[scene.js](scene.js) 用 WebGL 对球面全景进行透视投影，并逐帧绘制海鸟、水面反光和流星。每镜原长 3 秒，合成 9 秒的 [source.mp4](source.mp4)。剪辑命令识别场景切换，每镜取中间 2.5 秒，成片和 GIF 均不叠字。网页的运镜和特效共用月夜星空（第 6 至 9 秒），转场从月夜星空切到日落海面（第 3 至 6 秒）。两组预览画面按每秒 10 帧从原片提取，保存在 `web-ui/landscapes.js` 中，支持直接从本地打开。

从仓库根目录运行 `python scripts/build_examples.py` 即可用随附的源视频离线生成两套示例。如果还要重建源视频，把三张 4096 × 2048 PNG 按表格命名放在同一目录，运行 `python scripts/build_examples.py --panoramas "D:\全景图"`。
