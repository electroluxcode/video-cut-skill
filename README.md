# video-cut

把视频自动剪成短片，或从文本和字幕制作动态标题。输出为 MP4 和可核对的剪辑时间线，可一起导出 GIF。

[手法浏览器](web-ui/index.html) · [使用指南](SKILL.md) · [测试用例](tests/)

## 来源与致谢

video-cut 借鉴了 [JIZURA](https://github.com/852wa/JIZURA/) v0.14.0 的**源码和设计思路**。手法库首页从上游的 `tools/technique_browser.html` 改写，渲染引擎沿用 [technique_browser_engine.js](web-ui/technique_browser_engine.js)。按分组和编号注册手法、用时间线驱动预览的方式也来自 JIZURA。这里将同一套手法接入本地视频剪辑、参数调整和命令行导出，新增实现单独放在 [extensions.js](web-ui/extensions.js)。

JIZURA © 2026 hakoniwa，按 [MIT 许可证](web-ui/LICENSE) 使用。详见[来源与改动说明](web-ui/NOTICE.md)。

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
| `--seed` | 指定动效随机种子。纯文字短片默认为深色点阵底、黄色文字，视频叠字保留原画面 |
| `--gif` | 从导出的 MP4 生成 10 fps 循环预览 |

## 从卡片直接剪辑

- **复制指令**　鼠标移到卡片上，点击「复制提示词」。触屏上按钮在预览右下角。复制成功会显示提示，页面保持不动。把指令连同素材发给 `$video-cut-skill` 即可剪辑。
- **查看效果**　点击卡片边缘、预览中按钮以外的区域、名称或标签，进入该手法的详情页。键盘用户可用 Tab 分别选中详情链接和复制按钮，再按 Enter。

每条指令都单独列出 `--technique 分组/编号`，可直接用于命令行。提示词还包含相对于 Skill 根目录的源码文件与行号，末行链接打开单项详情。本地链接指向当前安装目录，移动目录后请重新复制。

以下命令分别生成条码装饰示例、给风景片加标题和在真实镜头间做圆形转场。

```powershell
python run.py cut --technique decor/barcode -o workspace/barcode
python run.py cut examples/landscape/source.mp4 --titles examples/landscape/title.json --technique enter/riseMask -o workspace/entrance
python run.py cut examples/landscape/source.mp4 --technique trans/irisOpen --shot-seconds 2.5 -o workspace/iris
```

每次指定一种手法。文字类手法使用卡片的配套动效和输入的文字、时间码。有视频但没有文案时，默认在开头叠加 `video-cut`。运镜、特效和转场会逐帧处理已剪辑的视频，保留音轨。未提供素材时，运镜与特效共用无字雪山图，转场从雪山切到红日灯塔。两镜都保留文字卡片的深色点阵底。使用自己的视频时，转场默认选取最多三个镜头，至少需要两个，可用 `--max-shots` 调整。时间线的 `technique` 保存所选编号。

## 单项详情与实时调整

详情页内，点击画面暂停或继续，拖动进度条定位到一帧，再调整滑块即可在原位置比较。点「复制链接」保存参数和语言，点「复制提示词」把手法编号和已调整的剪辑参数一起交给 Skill。重置会恢复演示参数。源码链接使用 VS Code 打开本地文件，也可以在编辑器中按显示的路径和行号查看。

```powershell
python run.py preview --technique cam/push --motion-gain 6 --lang zh
python run.py preview --technique trans/irisOpen --transition-seconds 1.2 --center-x 35 --no-open
python run.py cut --technique fx/invert --mix 45 --gif -o workspace/invert
```

| 分组 | 可用于 preview 和 cut 的参数 |
| --- | --- |
| 运镜 | `--motion-gain` 取 0 到 14，1 为原幅度。演示放大部分运镜。实际素材默认保留原幅度，手动设置后按指定倍率处理。大幅平移或旋转可能露出边缘 |
| 特效 | `--mix` 取 0 到 100，0 完全保留原画面，100 使用完整特效。演示放慢短促效果 |
| 转场 | `--transition-seconds` 取 0.15 到 1.8 秒，导出上限为后一镜时长的 80%。圆形展开和墨迹扩散还可用 `--center-x`、`--center-y` 设置中心位置，取 5 到 95，单位为画面宽高的百分比 |
| 文字 | `--text-scale` 取 50 到 150，单位为百分比。`--text-color` 为六位十六进制主色，如 `f4d21f`。个别手法有独立的强调色 |

预览倍速只影响详情页播放，链接会保留倍速。实际导出的设置记录在 `timeline.json` 的 `options` 字段。用自己的视频时，示例中放大的幅度和延长的转场仅在明确传入相应参数时覆盖原值。

## 五种扩展手法

下表用同一张无字雪山图对比运镜和特效，三个转场都从雪山切到灯塔。点击预览可单独查看 GIF。

| 预览 | 手法与编号 | 适用场景与调整 |
| --- | --- | --- |
| [![缓移变焦](examples/extensions/cam-kenBurns.gif)](examples/extensions/cam-kenBurns.gif) | 缓移变焦 `cam/kenBurns` | 从全景推向右上方的主体，起止放慢。真实素材默认放大到 120%，用 `--motion-gain` 调整幅度。 |
| [![移轴虚化](examples/extensions/fx-tiltShift.gif)](examples/extensions/fx-tiltShift.gif) | 移轴虚化 `fx/tiltShift` | 适合俯拍街景。画面高度 40% 到 55% 之间保持清晰，上下渐虚。用 `--mix` 控制强度。预览交替展示原图和效果，真实视频全镜头生效。 |
| [![交叉叠化](examples/extensions/trans-crossDissolve.gif)](examples/extensions/trans-crossDissolve.gif) | 交叉叠化 `trans/crossDissolve` | 同一地点从白天过渡到夜晚，中点各占一半。 |
| [![淡至黑场](examples/extensions/trans-dipToBlack.gif)](examples/extensions/trans-dipToBlack.gif) | 淡至黑场 `trans/dipToBlack` | 两段之间短暂全黑，适合分隔章节。 |
| [![淡至白场](examples/extensions/trans-dipToWhite.gif)](examples/extensions/trans-dipToWhite.gif) | 淡至白场 `trans/dipToWhite` | 经过短暂白场再显出下一镜，适合从逆光切入回忆。 |

三种转场在后一镜开始时，用**前一镜的最后一帧**与后一镜的动态画面合成。前一镜在过渡期间静止，音频保持原剪辑。真实视频的默认过渡时长为 0.6 秒，可用 `--transition-seconds` 调整。

```powershell
python run.py cut examples/landscape/source.mp4 --technique trans/crossDissolve --transition-seconds 0.8 --max-shots 3 --gif -o workspace/dissolve
python run.py cut --technique fx/tiltShift --mix 75 --gif -o workspace/tilt
```

设计参考了 [Apple 对 Ken Burns 平移和缩放的说明](https://support.apple.com/en-mide/guide/final-cut-pro/verb8e5de9c/mac)、[Adobe 对移轴模糊清晰区域的说明](https://helpx.adobe.com/ee/photoshop/using/blur-gallery.html)和 [Premiere 溶解转场说明](https://helpx.adobe.com/uk/premiere/desktop/add-video-effects/effects-and-transitions-library/list-of-video-dissolve-transitions.html)。这五项的渲染代码由本项目实现。

## 如何扩展运镜、特效和转场

以 `trans/crossDissolve` 为例，网页与命令行都从 [web-ui/extensions.js](web-ui/extensions.js) 读取扩展项。

1. 在 `EXTENSIONS` 中以 `分组/编号` 为键新增一项。编号使用唯一的英文标识，`names` 和 `notes` 按中文、英文、日文排列，说明末尾的句号由界面添加。`tags` 复用 [locales.js](web-ui/locales.js) 中的标签。保留 JSON 语法，Python 会直接读取这段数据。
2. 在同一文件里另起一行写 `extend('分组/编号', 定义)`，沿用单引号，方便生成源码链接。选择下表对应的回调。现有的搜索、详情、复制提示词和 `cut --technique` 都会使用这个编号。
3. 执行 `python scripts/build_sources.py` 更新源码索引，再运行 `python scripts/build_examples.py --extensions` 重建扩展 GIF。用 `python run.py preview --technique trans/crossDissolve` 检查预览，把编号换成新增项。
4. 在 [导出测试](tests/test_cut.py) 添加输出断言，更新 [目录](tests/test_catalog.py)、[浏览器](tests/check_browser.py)和[动态预览](tests/check_motion.py)里的数量，再运行下方验证命令。转场应检查起点、中点、终点，运镜和虚化可检查主体位置或局部对比度。

| 分组 | 回调 | 可调参数 |
| --- | --- | --- |
| `cam` | `get({lt, cut, W, H})` 根据镜头内秒数 `lt` 和镜头时长 `cut.dur` 返回缩放 `s` 和位移 `x, y` | `--motion-gain` |
| `fx` | `draw(ctx, event, progress, info)` 处理当前帧。设 `scratch: true` 可从 `info.S` 读取原图。设 `wholeShot: true` 可覆盖真实视频的整段镜头 | `--mix` |
| `trans` | `draw(ctx, a, b, progress, info)` 将两帧合成到画布。`progress` 从 0 到 1，`dur` 的单位为秒 | `--transition-seconds` |

## 手法与验证

侧边栏包含四个入口。「文字」内先选布局、入场、保持、退场、装饰、文字处理或背景，再按氛围筛选。运镜、特效和转场可直接从侧边栏打开。各入口都可按故障、柔和、波普、图形、杂志、感性六个标签筛选。可以多选，再次点击即可取消。

| 侧边栏 | 预览素材 | 数量 |
| --- | --- | ---: |
| 文字 | 深色点阵底和黄色 `video-cut` 样字 | 1,450 |
| 运镜 | 深色点阵上的无字雪山 | 72 |
| 特效 | 深色点阵上的无字雪山 | 139 |
| 转场 | 深色点阵上的雪山 → 红日灯塔 | 59 |

右上角可切换简体中文、英语和日语，搜索支持三种语言和手法 key。切换时保留筛选条件与页码，复制的提示词使用当前语言。网页优先使用链接中的 `lang=zh`、`lang=en` 或 `lang=ja`，其次使用上次选择和浏览器语言。命令行检索默认简中。

双击 `web-ui/index.html` 预览 10 组共 1,720 项手法。见[来源和许可](web-ui/NOTICE.md)。

```powershell
python run.py techniques riseMask --group enter --lang en --json
python run.py preview --group layout --query tyFullTrack --lang zh
python -m unittest discover -s tests -v
python tests/check_browser.py
python tests/check_motion.py
python tests/check_controls.py
```

`python scripts/build_examples.py` 可从随附素材离线重跑两套示例并替换其 MP4、GIF 和时间线。卡片的点阵背景由渲染引擎直接绘制，无需生成预览帧。网页预览和导出共用本机 Arial 700，缺字时回退到微软雅黑、Noto Sans 或系统无衬线字体。压缩、描边等手法仍会改变文字外观。

修改渲染源码后，运行 `python scripts/build_sources.py` 更新源码定位索引。目录测试会检查 1,720 条索引与当前源码是否一致。
