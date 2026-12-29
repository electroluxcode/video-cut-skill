**中文** · [English](README.en.md)

# video-cut-skill

从[剪辑技巧库](https://electroluxcode.github.io/video-cut-skill/web-ui/index.html?g=trans&lang=zh)的 **1,720 种剪辑技巧**中挑选转场、运镜、特效或文字动效。预览效果、调整参数，再把复制的提示词和视频交给 Codex、Claude Code 等 AI 助手，在本地导出成片。

[快速开始](#快速开始) · [界面预览](#界面预览) · [提示词示例](#提示词示例) · [Skill 使用指南](SKILL.md) · [参数与扩展](PARAMETERS.md) 

## 快速开始

**1. 安装 Skill**

在目标项目中打开 Codex、Claude Code 等 AI 助手，复制下面这段话发给它即可。

```text
请帮我在当前项目中安装 video-cut-skill。
把 https://github.com/electroluxcode/video-cut-skill 的完整仓库放到你能识别的项目级 Skills 目录下，确保 video-cut-skill/SKILL.md 可用。
检查并补齐 Python 3.10+、FFmpeg（含 ffprobe），在运行剪辑脚本的 Python 环境中按 pyproject.toml 安装依赖，并安装 Playwright 的 Chromium。
用内置示例 examples/signal/project.json 试渲染到临时目录，确认生成的 MP4 可以播放，再告诉我安装路径和验证结果。
```

<details>
<summary>手动配置运行环境</summary>

准备好 Python 3.10+ 和 [FFmpeg](https://ffmpeg.org/download.html)（含 ffprobe）。使用字幕、文字动效或指定剪辑技巧时，在助手运行剪辑脚本的 Python 环境中安装 Playwright 和 Chromium。

```sh
python -m pip install "playwright>=1.49,<2"
python -m playwright install chromium
```

</details>

**2. 给视频加一个特效**

打开[移轴虚化预览](https://electroluxcode.github.io/video-cut-skill/web-ui/detail.html?g=fx&key=tiltShift&lang=zh&mix=75)，点「复制提示词」，把提示词和视频一起发给助手。也可以直接试用下面的示例。

> $video-cut-skill 给我上传的街景视频加上「移轴虚化」特效。保持画面中间的街道清晰，让上下边缘逐渐模糊，营造微缩模型的感觉。特效混合设为 75%，保留完整时长和原声，不加文字，导出 MP4。
>
> `--technique fx/tiltShift --mix 75 --keep-silence`

默认输出到 `~/.video-cut-skill/workspace/` 下的独立目录，包含成片 `edit.mp4` 和剪辑时间线 `timeline.json`。也可以指定输出目录，或要求额外生成 WebP、GIF 动态预览。

## 界面预览

### 剪辑技巧库

在 Skill 目录中双击 `web-ui/index.html` 即可离线浏览。首页默认展示 **59 种转场**，用同一组雪山和灯塔镜头方便对比。

![转场首页，展示圆形展开、推移、斜带擦除等 12 张预览卡片。](docs/images/library-preview.webp)

### 转场与参数调整

点击「竖条落下」，将时长设为 0.6 秒、条带数设为 5，再开启「反向」。展开「高级设置」可以调整随机种子。点「复制提示词」，将提示词和素材一起交给助手。

![竖条落下转场从雪山切换到灯塔，右侧高级设置已展开，显示随机种子。](docs/images/transition-preview.webp)

## 提示词示例

**文字入场**

> $video-cut-skill 用深色点阵背景和黄色文字制作「video-cut」标题。文字从下方逐字出现，入场用 1.2 秒。
>
> `--technique enter/riseMask --in-seconds 1.2 --stagger 0.045`

**镜头衔接**

> $video-cut-skill 从素材中按原顺序选取最多三个镜头，每镜保留中间 2 秒。用五条竖带反向依次切入下一镜，不加文字。
>
> `--technique trans/knStripSlam --param n=5 --param rev=true --transition-seconds 0.6 --max-shots 3 --shot-seconds 2`

<details>
<summary>用命令行试跑内置示例</summary>

在 Skill 根目录运行以下命令，无需自备视频。

```sh
python run.py cut examples/signal/project.json --webp -o workspace/signal
```

[文字动效预览](examples/signal/preview.webp) · [示例工程](examples/signal/project.json)

</details>

## 来源与致谢

本项目借鉴了 [JIZURA](https://github.com/852wa/JIZURA/) v0.14.0 的源码和设计思路，包括手法预览界面、渲染引擎和按编号注册手法的方式。感谢 hakoniwa 的开源工作。详见[来源与改动说明](web-ui/NOTICE.md)及 [MIT 许可证](web-ui/LICENSE)。
