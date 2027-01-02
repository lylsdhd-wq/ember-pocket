# Ember Pocket

一款为手机设计的 3D 烟盒模拟器。首次打开显示死亡搁浅，之后会回到上次使用的款式。每款都有独立的打火机、烟灰缸、场景和存档。

| 货架位置 | 款式 | 素材目录 |
| --- | --- | --- |
| 第一层左 | 食蛇者 · Metal Gear Solid 3 | `assets/snake/` |
| 第一层右 | 龙如 · 龍が如く | `assets/ryu/` |
| 第二层左 | 搁浅 · Death Stranding | `assets/ds/` |
| 第二层右 | 酒保 · VA-11 HALL-A | `assets/va/` |
| 第三层左 | Lucy · 赛博朋克边缘行者 | `assets/lucy/` |
| 第四层居中 | 八尺夫人 · 生化危机 8 | `assets/village/` |

## 操作

- 用一根手指拖动烟盒可以旋转。双击开始自动展示，再次触摸即可中止。系统开启「减少动态效果」时，双击会短暂高亮并回正。
- 点烟盒依次拆封、掀盖、撕锡纸，再点一支取出。点燃后才扣除这支烟，未点燃就放回或刷新都会保留原槽。
- 点左上角的四格按钮打开货架。重选正在使用的款式会换一盒新的。已完整缓存的款式可以离线使用。
- Lucy 的「外观 → 封条」可以切换青、红、紫、金和黑底青字。已拆封时，换一盒新的就能看到选中的颜色。
- Lucy 的打火机可单独把玩。点机身开盖，正面朝向自己时向左搓动右侧银色滚筒，或轻点滚筒打出双黄焰。再次点机身合盖熄火。
- 八尺夫人使用侧翻横盒。双击未拆封的盒子会自动拆封、开盖、取下纸页和挡纸，再取出一支烟，等你选择「点烟」或「放回」。这款外观固定，右上角可以调节音量。
- 桌面浏览器用滚轮缩放。网址加 `?fps` 可以查看刷新画面时的帧率。

## 本地运行

仓库已包含构建好的静态页面。在根目录启动本地服务器即可打开 [本机预览](http://127.0.0.1:8080/)。

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

离线缓存需要 HTTPS 或本机回环地址。部署时保留根目录的 `index.html`、`app.js`、`app.css`、`sw.js`、`manifest.webmanifest`、`icon.png`、`assets/`、`fonts/` 和 `THREE-LICENSE.txt`。音效包 `assets/foley.bin` 会在进入场景后从本站加载，制作声音用的原始录音无需部署。

## 字体和静态资源

页面只从当前站点加载字体，无需连接 Google Fonts。共用的 BIZ UDPGothic、Cormorant Garamond、Jost 和 Share Tech Mono 在 `fonts/`，食蛇者使用的 Barlow Condensed 在 `assets/snake/slab.woff2`。发布时保留这两个目录的相对路径，服务器应将 `.woff2` 作为 `font/woff2` 返回。操作界面使用设备系统字体。

制作贴图用的字体位于 `tools/ds/`、`tools/va/` 和 `tools/village/src/fonts/`。字体版权和许可见 [fonts/OFL.txt](fonts/OFL.txt)。制作反射贴图所用的 `tools/studio/` 灯光基于 Poly Haven 的 CC0 摄影棚环境。

## 构建和测试

建议使用 Node.js 24。修改源码、资源或字体后，在根目录运行以下命令，并将生成的 `index.html`、`app.js` 和 `app.css` 与源码一起提交。

```sh
npm --prefix tools install
npm --prefix tools run bundle
npm --prefix tools test
```

安装 Python Playwright 和对应浏览器后，可以运行手机货架回归测试。测试会使用独立的浏览器环境，检查各款封面、横盒布局、打火机、离线切换、损坏图片的回退和刷新后的存档恢复。

```sh
python3 -m pip install playwright
python3 -m playwright install webkit chromium
python3 tools/check-shelf.py
```

项目结构和缓存逻辑见 [交接手册](交接手册.md)。印刷、材质和素材制作见 [做烟手册](做烟手册.md)。
