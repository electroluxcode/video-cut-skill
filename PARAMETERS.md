# video-cut 手法参数

在剪辑技巧库中点击卡片进入详情页。调整后点「复制提示词」，把完整指令连同素材交给 Skill。「复制链接」可恢复语言、已改参数和播放倍速。重置会清空这些自定义参数。首页复制使用默认设置。

## 复制与复用

提示词中的 `--technique` 行可直接接到 `python run.py cut` 或 `python run.py preview` 后面。例如让条带转场使用五条带，反向排列，向下落入画面。

```powershell
python run.py preview --technique trans/knStripSlam --transition-seconds 0.8 --param n=5 --param rev=true --param up=false --lang zh
python run.py cut examples/landscape/source.mp4 --technique trans/knStripSlam --transition-seconds 0.8 --param n=5 --param rev=true --param up=false --max-shots 3 -o workspace/strips
```

每个专属设置使用一次 `--param 名称=值`。名称区分大小写，只接受当前手法的字段。下拉选项使用脚本标识或安全的选项编号，开关使用 `true` 和 `false`。复制时请保留每个 `--param`，包括零和关闭值。时间线中用 `options` 核对，专属设置会加上 `param-` 前缀。未调整的演示倍率、演示转场时长和预览倍速不会写入剪辑命令。

| 手法 | 可复制的参数示例 | 画面变化 |
| --- | --- | --- |
| 环绕 | `--technique cam/orbitDrift --param dir=-1 --param a0=2.3 --param sp=1.53` | 反向环绕，指定起始角和速度 |
| 对焦 | `--technique cam/focusIn --param d=0.68 --param b=12` | 设置对焦秒数和初始模糊量 |
| 擦除 | `--technique trans/wipe --param dir=R` | 从左到右显出下一镜 |
| 中心布局 | `--technique layout/center --param track=0.08 --param under=true` | 设置字距并加下划线 |
| 入场 | `--technique enter/riseMask --in-seconds 1.2 --stagger 0.045 --tracking 0.12` | 设置入场时长、逐字间隔和字距 |
| 局部放大 | `--technique fx/zoom --fx-start 0.4 --fx-duration 0.6 --fx-amp 0.8 --mix 75` | 每镜开始 0.4 秒后触发，持续 0.6 秒，设置振幅和混合比例 |

## 哪些设置会生效

- **文字**　按手法提供 `--in-seconds` 或 `--out-seconds`。支持分字或分块延迟的手法会显示 `--stagger`。中心排版的字距由 `--tracking` 或布局自己的 `--param track=值` 控制。保留统一字体与深色底图。
- **运镜**　`--motion-gain` 调节整条运镜路径的倍率。`--motion` 调节脚本中的动效强度。各手法另有自己的方向、角度、周期或幅度，单位以手法源码为准。
- **特效**　`--fx-start` 和 `--fx-duration` 以秒为单位，相对每一镜单独计算。时间超出时会限制在镜头内。手动设置时间后，详情按实际秒数预览。仅使用事件振幅的手法提供 `--fx-amp`，部分效果内部会进一步限制振幅。`--mix` 控制与原画的混合比例。
- **转场**　`--transition-seconds` 在导出时最多占后一镜的 80%。圆形展开和墨迹扩散沿用百分比 `--center-x`、`--center-y`。其他方向、条数、旋转、反向等设置按各自脚本提供。
- **随机性与附加图层**　`--seed` 影响随机生成的参数，已经手动指定的值优先。固定手法可能不随种子改变。文字的 `--glitch` 和 `--decoration` 调整自动规划的故障和额外装饰密度，具体结果取决于种子。指定装饰手法本身始终保留。`--chroma` 调整文字色差。

某些控件只影响部分帧、特定文字或某个分支。例如副行需要素材中实际存在副行。书脊、分片等索引项随样例生成的数量变化。导出使用不同长度的文案时，只应用实际存在的条目。

## 扩展手法

新增运镜、特效或转场可参考 [extensions.js](web-ui/extensions.js)，网页和命令行共用同一份定义。

1. 在 `EXTENSIONS` 中增加唯一的 `分组/编号`。`names` 和 `notes` 依次填写中文、英文、日文，`tags` 复用 [locales.js](web-ui/data/locales.js) 中的标签。元数据保持 JSON 格式。
2. 另起一行用 `extend('分组/编号', 定义)` 注册手法，使用单引号以便索引定位。运镜的 `get` 返回缩放和位移，特效的 `draw` 处理当前帧，转场的 `draw` 按 0 到 1 的进度合成两帧。
3. 按下节重建索引与参数清单，补充导出断言并更新各分组数量。运行 `python scripts/build_examples.py --extensions` 生成[动态 WebP 示例](examples/extensions/)。

扩展手法的设计参考了 [Apple 的平移与缩放说明](https://support.apple.com/en-mide/guide/final-cut-pro/verb8e5de9c/mac)、[Adobe 移轴模糊说明](https://helpx.adobe.com/ee/photoshop/using/blur-gallery.html)和 [Premiere 溶解转场说明](https://helpx.adobe.com/uk/premiere/desktop/add-video-effects/effects-and-transitions-library/list-of-video-dissolve-transitions.html)。

## 开发与验证

[通用选项](web-ui/data/controls.js)由浏览器和命令行共用。[专属选项清单](web-ui/data/parameters.js)由本地引擎的计划函数和渲染时读取的字段生成。检查器使用固定种子采样、随机数区间端点和部分明确的边界修正。清单覆盖检测到的可编辑参数，不包含文字素材、字体引用和内部手法标识。罕见条件分支或后续加入的参数可能需要更新检查器。

修改引擎后，在仓库根目录运行以下命令。

```powershell
python scripts/build_sources.py
python scripts/build_parameters.py
python -m unittest discover -s tests
python tests/check_parameters.py
python tests/check_controls.py
python tests/check_browser.py
python tests/check_motion.py
```
