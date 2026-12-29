---
name: video-cut-skill
description: 自动剪辑本地视频，精简长静音、按镜头节选、拼接多段素材，叠加字幕或制作动态文字，输出 MP4、GIF 和剪辑时间线。也可按名称和 key 检索或预览 JIZURA 手法。
---

# video-cut

用户要求剪辑时，在 Skill 根目录运行 `python run.py cut`，交付可播放的成片。只查手法时打开[手法浏览器](web-ui/index.html)或运行 `python run.py techniques`。

## 按素材选剪辑方式

- **口播**　传入视频，默认精简长静音。需要保留停顿、音乐、环境声或精确同步时加 `--keep-silence`。仅靠音量无法区分安静对白与空白。
- **风景或多机位素材**　按需要的顺序列出文件。用 `--shot-seconds` 限制单镜长度，用 `--max-shots` 限制保留片段数。筛选按画面变化和时间分布进行。若用户点名某个画面，复核它是否保留。
- **字幕包装**　单个视频搭配原片时间码的 SRT 或 WebVTT 时，`--titles` 随剪辑重算时间，删除完全落在舍弃区间的字幕。多视频拼接使用成片时间码。没有字幕文件时不自动转写。
- **文字短片**　直接输入 UTF-8 的 TXT、LRC、SRT、VTT 或 JSON 工程。纯文本由规划器估时。文字动效用 Playwright 加载本地引擎，需要 Chromium。环境准备见[运行说明](README.md#运行)。

## 创建成片

```powershell
python run.py cut examples/landscape/source.mp4 --max-shots 3 --shot-seconds 2.5 --titles examples/landscape/title.json --gif -o workspace/landscape
python run.py cut examples/signal/project.json --gif -o workspace/signal
```

替换为用户的实际路径。未指定 `-o` 时写入 `~/.video-cut-skill/workspace/<首个输入文件名去扩展名>/`。已有同名结果时换新目录。竖屏可用 `--aspect 9:16`，短边分辨率用 `--size 1080`。

## 指定手法

参考[单镜标题](examples/landscape/title.json)和[三镜工程](examples/signal/project.json)。用 `python run.py techniques riseMask --group enter --json` 查 key。同名手法按组区分。检索和预览可加 `--lang zh`、`--lang en` 或 `--lang ja`，指定手法名称和说明的语言。工程的 `lyrics` 支持 LRC 时间码，`overrides` 从第 0 行起指定布局、入场、保持、退场和转场。设置 `single` 为 true 可避免一行拆成多镜。将工程作为 `--titles` 时叠在视频上，单独输入时始终使用深色点阵背景和黄色文字，转场和字幕空档也保持同一底色。

## 核对交付

检查 `timeline.json` 中 `shots` 的原片区间和成片区间，`cuts` 是文字镜头。叠加的标题不额外计入视频镜数。回看切点、首尾和字幕同步，检查音轨是否保留。输出 `edit.mp4`、时间线及请求的 `preview.gif`，注明取舍和实际时长。
