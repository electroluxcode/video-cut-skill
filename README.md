# video-cut

本地自动剪辑、字幕与文字动效。打开剪辑技巧库，从 **1,720 项手法**里挑选文字、运镜、特效或转场，调整参数后把提示词交给 `$video-cut-skill`。

[快速开始](#快速开始) · [界面预览](#界面预览) · [Skill 使用指南](SKILL.md) · [参数与扩展](PARAMETERS.md)

## 快速开始

下载仓库后双击 `web-ui/index.html` 即可离线预览。点卡片进入详情，点「复制提示词」直接复制。详情页会把你调整过的参数写入提示词。

剪辑需要 Python 3.10+、FFmpeg 和 ffprobe。制作动效或使用指定手法时，先安装 Playwright 和 Chromium。在仓库根目录运行以下命令即可生成示例。

```powershell
python -m pip install "playwright>=1.49,<2"
python -m playwright install chromium
python run.py cut examples/signal/project.json -o workspace/signal
```

输出目录包含 `edit.mp4` 和 `timeline.json`。加 `--webp` 可导出小体积动态预览，也可用 `--gif` 导出 GIF。

## 界面预览

[打开剪辑技巧库](web-ui/index.html) · [文字动效预览](examples/signal/preview.webp) · [示例工程](examples/signal/project.json)

### 剪辑技巧库

![剪辑技巧库的文字布局页，展示分类、标签筛选和中央、飞散、圆环等 12 种排版预览。](docs/images/library-preview.webp)

### 转场与参数调整

![「竖条落下」转场从雪山切到灯塔，右侧将时长设为 0.6 秒、条带数设为 5，并开启反向排列，右上角可复制提示词。](docs/images/transition-preview.webp)

## 提示词示例 · Few-shot

**精剪口播**

> $video-cut-skill 请剪辑我上传的口播视频，去掉长停顿，保留原声。按剪后的时间线同步我提供的 SRT 字幕，导出竖屏 MP4。

**文字入场**

> $video-cut-skill 用深色点阵背景和黄色文字制作「video-cut」标题。文字从下方逐字出现，入场用 1.2 秒。
>
> `--technique enter/riseMask --in-seconds 1.2 --stagger 0.045`

**镜头衔接**

> $video-cut-skill 从素材中按原顺序选取最多三个镜头，每镜保留中间 2 秒。用五条带反向依次切入下一镜，不加文字。
>
> `--technique trans/knStripSlam --param n=5 --param rev=true --transition-seconds 0.6 --max-shots 3 --shot-seconds 2`

## 来源与致谢

本项目借鉴了 [JIZURA](https://github.com/852wa/JIZURA/) v0.14.0 的源码和设计思路，包括手法预览界面、渲染引擎和按编号注册手法的方式。感谢 hakoniwa 的开源工作。详见[来源与改动说明](web-ui/NOTICE.md)及 [MIT 许可证](web-ui/LICENSE)。
