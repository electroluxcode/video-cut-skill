[中文](README.md) · **English**

# video-cut-skill

Browse **1,720 [editing techniques](https://electroluxcode.github.io/video-cut-skill/web-ui/index.html?g=trans&lang=en)** across transitions, camera moves, effects, and text animation. Preview a technique, adjust its settings, and send the copied prompt and your footage to Codex, Claude Code, or another AI agent to render the video locally.

[Quick start](#quick-start) · [Interface preview](#interface-preview) · [Example prompts](#example-prompts) · [Skill guide](SKILL.md) · [Parameters and extensions](PARAMETERS.md)

## Quick start

**1. Install the skill**

Open your project in Codex, Claude Code, or another AI agent and send it this prompt.

```text
Please install video-cut-skill for the current project.
Place the full repository from https://github.com/electroluxcode/video-cut-skill in your project-level skills directory so you can load video-cut-skill/SKILL.md.
Check for Python 3.10+, FFmpeg, and ffprobe and install anything missing. In the Python environment you’ll use for editing, install the dependencies listed in pyproject.toml and Playwright’s Chromium browser.
Render the bundled examples/signal/project.json to a temporary directory. Verify that the MP4 plays, then report the installation path and test result.
```

<details>
<summary>Set up the runtime manually</summary>

Install Python 3.10+ and [FFmpeg](https://ffmpeg.org/download.html) with ffprobe. For subtitles, animated text, or a specific editing technique, install Playwright and Chromium in the Python environment your agent uses to run the editor.

```sh
python -m pip install "playwright>=1.49,<2"
python -m playwright install chromium
```

</details>

**2. Apply an effect to your video**

Open the [Tilt-shift blur preview](https://electroluxcode.github.io/video-cut-skill/web-ui/detail.html?g=fx&key=tiltShift&lang=en&mix=75), click **Copy prompt**, and send the prompt and your video to your agent. You can also try this example.

> $video-cut-skill Apply tilt-shift blur to my street footage. Keep the street in the middle sharp and gradually blur the top and bottom edges for a miniature look. Set the effect mix to 75%. Keep the full clip and its original audio. Export an MP4 without text.
>
> `--technique fx/tiltShift --mix 75 --keep-silence`

By default, the skill saves the finished video (`edit.mp4`) and edit timeline (`timeline.json`) in a project folder under `~/.video-cut-skill/workspace/`. You can specify an output directory or request an animated WebP or GIF preview.

## Interface preview

### Editing techniques

Open `web-ui/index.html` in the skill directory to browse offline. The library opens on **59 transitions** that use the same mountain and lighthouse shots for easy comparison.

![The Transition tab with 12 preview cards, including Iris opens, Push, and Diagonal band wipe.](docs/images/library-preview.en.webp)

### Transitions and adjustments

Select **Strip Slam**, set the duration to 0.6 seconds and the strip count to 5, then turn on **Reverse**. Expand **Advanced** to adjust the random seed. Click **Copy prompt** and send the prompt to your agent along with your footage.

![Strip Slam reveals a lighthouse over the mountains. The expanded Advanced section shows the random seed.](docs/images/transition-preview.en.webp)

## Example prompts

**Animate a title**

> $video-cut-skill Create a yellow “video-cut” title on a dark dotted grid. Bring the letters up from below, one at a time, over 1.2 seconds.
>
> `--technique enter/riseMask --in-seconds 1.2 --stagger 0.045`

**Connect shots**

> $video-cut-skill Select up to three shots in their original order. Keep the middle two seconds of each. Reveal the next shot in five vertical strips in reverse order. Leave out text.
>
> `--technique trans/knStripSlam --param n=5 --param rev=true --transition-seconds 0.6 --max-shots 3 --shot-seconds 2`

<details>
<summary>Run the bundled example from the command line</summary>

Run this command from the skill's root directory. The example includes everything you need to render the title sequence.

```sh
python run.py cut examples/signal/project.json --webp -o workspace/signal
```

[Animated text preview](examples/signal/preview.webp) · [Sample project](examples/signal/project.json)

</details>

## Sources and acknowledgments

The preview interface, rendering engine, and technique registry draw on [JIZURA](https://github.com/852wa/JIZURA/) v0.14.0. Thanks to hakoniwa for sharing the project. See the [source and modification notes](web-ui/NOTICE.md) and [MIT license](web-ui/LICENSE).
