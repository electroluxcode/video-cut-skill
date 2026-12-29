[JIZURA](https://github.com/852wa/JIZURA) v0.14.0 · Copyright (c) 2026 hakoniwa · [MIT](LICENSE)

`index.html` 与 `technique_browser_engine.js` 分别来自本地 JIZURA 的 `tools/technique_browser.html` 和同目录配套引擎。保留上游手法编号，按六种氛围标签重新归类。原始 src 和 ae 字段仅供检索参考，不写入剪辑提示词。此版本调整了页面、预览样字和居中布局的字号上限。新增的 `video-cut.js` 让预览与命令行渲染共用本地字体和深色点阵背景。

手法英文名来自同一版本的 `app/english.js` 和各手法定义。简中名沿用手法目录和 `app/chinese_hans.js`，补译第二批扩展手法。日文名取自原目录。此版本已移除可选风格预设、风格注册与选择逻辑。

[extensions.js](extensions.js) 中的缓移变焦、移轴虚化、交叉叠化、淡至黑场和淡至白场由 video-cut 项目新增。对应的[动态 WebP 示例](../examples/extensions/) 使用本项目的深色点阵风景素材，在本地渲染生成。
