# video-cut

把视频自动剪成短片，或从文本和字幕制作动态标题。输出为 MP4 和可核对的剪辑时间线，可一起导出 GIF。

[手法浏览器](web-ui/index.html) · [使用指南](SKILL.md) · [测试用例](tests/)

## 二次元风景剪辑

![白天的浮空岛、黄昏的海鸟与月夜流星](examples/landscape/preview.gif)

9 秒素材包含三个镜头。自动检测切点后，每镜保留中间 2.5 秒。成片 7.5 秒，全程无字。

[源视频](examples/landscape/source.mp4) · [成片](examples/landscape/edit.mp4) · [时间线](examples/landscape/timeline.json) · [全景素材与制作说明](examples/landscape/SOURCES.md)

## 文字动效

![video-cut 文字的进场、横向推移和圆形转场](examples/signal/preview.gif)

三段各 2 秒，全程使用深色点阵背景和黄色 `video-cut` 字样，展示布局、字距和转场。两套示例都是静音片。

[工程参数](examples/signal/project.json) · [成片](examples/signal/edit.mp4) · [时间线](examples/signal/timeline.json)

## 运行

需要 Python 3.10 以上版本、FFmpeg 和 ffprobe。基础视频剪辑直接用 Python 标准库。制作文字动效或指定手法需要 Playwright 与 Chromium。

```powershell
python -m pip install "playwright>=1.49,<2"
python -m playwright install chromium
```

从仓库根目录运行。以下命令把结果写入独立目录，保留输入素材。

```powershell
python run.py cut examples/landscape/source.mp4 --max-shots 3 --shot-seconds 2.5 --size 540 --gif -o workspace/landscape
python run.py cut examples/signal/project.json --size 540 --gif -o workspace/signal
```

| 选项 | 行为 |
| --- | --- |
| `--keep-silence` | 保留停顿。默认检测低于 −38 dB、持续至少 0.8 秒的静音，在语音两端各留约 0.12 秒。无音轨和整段静音的素材会保留 |
| `--max-shots N` | 识别场景变化，在时间轴上均匀选取最多 N 个候选片段，保留时间顺序 |
| `--shot-seconds S` | 识别场景变化，长镜头保留中间 S 秒，短镜头保留原长 |
| `--titles 文件` | 叠加 SRT、VTT、TXT、LRC 或文字工程 JSON。单个视频的 SRT 和 VTT 用原片时间码，其余情况用成片时间码 |
| `--aspect`、`--size` | 默认按首个视频选择 16:9 或 9:16，短边 720 像素，等比缩放并补黑边，输出 24 fps |
| `--seed` | 指定动效随机种子。纯文字短片固定为深色点阵底、黄色文字，视频叠字保留原画面 |
| `--gif` | 从导出的 MP4 生成 10 fps 循环预览 |

## 从卡片直接剪辑

点击手法卡片，把复制的指令连同素材发给 `$video-cut-skill`。每条指令都单独列出 `--technique 分组/编号`，可直接用于命令行。末行链接会以当前语言打开对应卡片。本地链接指向当前安装目录，移动目录后请重新复制。

以下命令分别生成条码装饰示例、给风景片加标题和在真实镜头间做圆形转场。

```powershell
python run.py cut --technique decor/barcode -o workspace/barcode
python run.py cut examples/landscape/source.mp4 --titles examples/landscape/title.json --technique enter/riseMask -o workspace/entrance
python run.py cut examples/landscape/source.mp4 --technique trans/irisOpen --shot-seconds 2.5 -o workspace/iris
```

每次指定一种手法。文字类手法使用卡片的配套动效和输入的文字、时间码。有视频但没有文案时，默认在开头叠加 `video-cut`。运镜、特效和转场会逐帧处理已剪辑的视频，保留音轨。未提供素材时，运镜与特效共用文字卡片的深色点阵底，不加文字。转场固定从同一底图的全景切到两倍近景。使用自己的视频时，转场默认选取最多三个镜头，至少需要两个，可用 `--max-shots` 调整。时间线的 `technique` 保存所选编号。

## 手法与验证

侧边栏包含四个入口。「文字」内先选布局、入场、保持、退场、装饰、文字处理或背景，再按氛围筛选。运镜、特效和转场可直接从侧边栏打开。各入口都支持多选氛围标签，再次点击即可取消。

| 侧边栏 | 预览素材 | 数量 |
| --- | --- | ---: |
| 文字 | 深色点阵底和黄色 `video-cut` 样字 | 1,450 |
| 运镜 | 无字深色点阵 | 71 |
| 特效 | 无字深色点阵 | 138 |
| 转场 | 无字深色点阵全景 → 两倍近景 | 56 |

右上角可切换简体中文、英语和日语，搜索支持三种语言和手法 key。切换时保留筛选条件与页码，复制的提示词使用当前语言。网页优先使用链接中的 `lang=zh`、`lang=en` 或 `lang=ja`，其次使用上次选择和浏览器语言。命令行检索默认简中。

双击 `web-ui/index.html` 预览 10 组共 1,715 项手法。见[来源和许可](web-ui/NOTICE.md)。

```powershell
python run.py techniques riseMask --group enter --lang en --json
python run.py preview --group layout --query tyFullTrack --lang zh
python -m unittest discover -s tests -v
python tests/check_browser.py
```

`python scripts/build_examples.py` 可从随附素材离线重跑两套示例并替换其 MP4、GIF 和时间线。卡片的点阵背景由渲染引擎直接绘制，无需生成预览帧。网页预览和导出共用本机 Arial 700，缺字时回退到微软雅黑、Noto Sans 或系统无衬线字体。压缩、描边等手法仍会改变文字外观。
