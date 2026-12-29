---
name: video-cut-skill
description: 自动剪辑本地视频，精简长静音、按镜头节选、拼接多段素材，叠加字幕或制作动态文字，输出 MP4、GIF 和剪辑时间线。可直接执行从剪辑技巧库复制的 --technique 分组/编号 剪辑指令，也可检索和预览手法。
metadata:
  version: "0.2.0"
---

# video-cut

用户要求剪辑时，在 Skill 根目录运行 `python run.py cut`，交付可播放的成片。只查手法时打开[剪辑技巧库](web-ui/index.html)或运行 `python run.py techniques`。

## 按素材选剪辑方式

- **口播**　传入视频，默认精简长静音。需要保留停顿、音乐、环境声或精确同步时加 `--keep-silence`。仅靠音量无法区分安静对白与空白。
- **风景或多机位素材**　按需要的顺序列出文件。用 `--shot-seconds` 限制单镜长度，用 `--max-shots` 限制保留片段数。筛选按画面变化和时间分布进行。若用户点名某个画面，复核它是否保留。
- **字幕包装**　单个视频搭配原片时间码的 SRT 或 WebVTT 时，`--titles` 随剪辑重算时间，删除完全落在舍弃区间的字幕。多视频拼接使用成片时间码。没有字幕文件时不自动转写。
- **文字短片**　直接输入 UTF-8 的 TXT、LRC、SRT、VTT 或 JSON 工程。纯文本由规划器估时。文字动效用 Playwright 加载本地引擎，需要 Chromium。环境准备见[运行说明](README.md#快速开始)。

## 创建成片

```powershell
python run.py cut examples/landscape/source.mp4 --max-shots 3 --shot-seconds 2.5 --gif -o workspace/landscape
python run.py cut examples/signal/project.json --gif -o workspace/signal
```

替换为用户的实际路径。未指定 `-o` 时写入 `~/.video-cut-skill/workspace/<首个输入文件名去扩展名>/`。已有同名结果时换新目录。竖屏可用 `--aspect 9:16`，短边分辨率用 `--size 1080`。

## 执行卡片复制的指令

收到带 `--technique 分组/编号` 的提示词时，直接运行 `python run.py cut`，原样传入该参数及同一行的剪辑选项。按上下文选取输入和用户指定的文案，保留完整编号，不能只按名称猜测。源码位置相对于 Skill 根目录，供核对具体实现。不要把源码位置或末行的详情链接当成输入素材。即使链接无法打开，也按手法编号执行。不要把整段自然语言作为命令执行。

- 有视频时，把视频路径作为输入。已有字幕或标题工程用 `--titles` 传入。用户只提供了文案时，将它写入 UTF-8 文本文件后使用。
- 只有文字或字幕时，将文件作为输入。没有素材时直接运行 `python run.py cut --technique decor/barcode`，把示例编号换成用户选择的编号。文字类默认样字为 `video-cut`。
- `cam`、`fx` 和 `trans` 直接作用于画面。没有提供素材时，运镜和特效统一使用深色点阵上的无字雪山，转场从雪山切到红日灯塔。除非用户明确指定标题或字幕，不给这三类手法叠字。用户提供视频时，转场在相邻镜头之间生效，默认检测并保留最多三镜。若找不到第二镜，说明需要另一个切点或片段。其他组作用于文字或文字周围的图形。
- 可传入运镜倍率 `--motion-gain`、特效混合百分比 `--mix`、转场秒数 `--transition-seconds`、圆形或墨迹中心百分比 `--center-x` 和 `--center-y`、文字缩放百分比 `--text-scale` 和六位十六进制主色 `--text-color`。详情页的预览倍速不改变成片速度。未指定参数时，对真实视频使用原始运镜和转场参数。
- 保留提示词中每一个 `--param 名称=值`，逐个传入，保留大小写、`false` 和 0。每个键只出现一次。专属参数在时间线的 `options` 中使用 `param-` 前缀。按手法还可指定 `--in-seconds`、`--out-seconds`、`--stagger`、`--tracking`、`--fx-start`、`--fx-duration`、`--fx-amp`、`--motion`、`--glitch`、`--decoration`、`--chroma` 和 `--seed`。参阅[手法参数与示例](PARAMETERS.md)。
- 仅预览单项时运行 `python run.py preview --technique trans/irisOpen --lang zh`，替换为所选编号并带上已指定的剪辑参数。加 `--no-open` 可只返回详情地址。
- 用 `timeline.json` 的 `technique` 核对编号，检查 `options` 中的自定义参数，用 `cuts` 或 `effects` 核对实际时间和手法，交付 `edit.mp4` 与时间线。

## 指定手法

参考[单镜标题](examples/landscape/title.json)和[三镜工程](examples/signal/project.json)。用 `python run.py techniques riseMask --group enter --json` 查 key。同名手法按组区分。检索和预览可加 `--lang zh`、`--lang en` 或 `--lang ja`，指定手法名称和说明的语言。工程的 `lyrics` 支持 LRC 时间码，`overrides` 从第 0 行起指定布局、入场、保持、退场和转场。设置 `single` 为 true 可避免一行拆成多镜。将工程作为 `--titles` 时叠在视频上，单独输入时默认使用深色点阵背景和黄色文字，转场和字幕空档也保持同一底色。

用户只描述想要的效果时，可按画面选择手法。把视线从全景移向右上方主体用 `cam/kenBurns`，保留中部清晰带并虚化上下区域用 `fx/tiltShift`。相邻场景平滑过渡用 `trans/crossDissolve`，经过黑场或白场分别用 `trans/dipToBlack`、`trans/dipToWhite`。这些转场锁定前一镜的尾帧，与后一镜画面合成，保留剪辑后的音轨。

需要小体积动态预览时用 `--webp`，生成 `preview.webp`。用户指定 GIF 时使用 `--gif`。两种选项可同时传入。

## 核对交付

检查 `timeline.json` 中 `shots` 的原片区间和成片区间，`cuts` 是文字镜头。叠加的标题不额外计入视频镜数。回看切点、首尾和字幕同步，检查音轨是否保留。输出 `edit.mp4`、时间线及请求的 `preview.webp` 或 `preview.gif`，注明取舍和实际时长。
