[中文](README.md) · **English**

# video-cut-skill

Use Codex, Claude Code, or another AI agent to edit video locally. Trim long pauses, join shots, and sync subtitles. Browse **1,720 editing techniques** across transitions, camera moves, effects, and text animation, then copy a prompt with your settings.

[Quick start](#quick-start) · [Interface preview](#interface-preview) · [Example prompts](#example-prompts) · [Skill guide](SKILL.md) · [Parameters and extensions](PARAMETERS.md)

## Quick start

**1. Install the skill**

Install Node.js, Git, Python 3.10+, and [FFmpeg](https://ffmpeg.org/download.html) with ffprobe. Run this command from your project's root directory.

```sh
npx skills add https://github.com/electroluxcode/video-cut-skill
```

For subtitles, animated text, or a specific editing technique, install Playwright and Chromium in the Python environment your agent uses to run the editor.

```sh
python -m pip install "playwright>=1.49,<2"
python -m playwright install chromium
```

**2. Give your agent a video**

> $video-cut-skill Edit `interview.mp4` into a vertical MP4. Trim long pauses, keep the original audio, and retime the subtitles in `interview.srt` to match the edit.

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
