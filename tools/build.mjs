// 改完 src/ 或 assets/ 跑一次：cd tools && npm install && node build.mjs。产出 app.js、app.css、index.html，跟源码一起提交，网站直接当静态文件放。
import { build } from "esbuild"; import fs from "fs"; import path from "path"; import crypto from "crypto"; import { fileURLToPath } from "url";
const here = path.dirname(fileURLToPath(import.meta.url)), root = path.join(here, ".."), rd = (f) => fs.readFileSync(path.join(root, f)), hash = (b) => crypto.createHash("sha1").update(b).digest("hex").slice(0, 8), files = {}, add = (f, b = rd(f)) => (files[f] = [hash(b), b.length]);
// 同步时只接收 Ember Pocket 已收录的主题。先查清单，避免意外打包其他版本的封面和根目录贴图。
const themes = ["ds", "lucy", "ryu", "snake", "va"];
const packs = themes.map((id) => "pack-" + id);
const sharedAssets = ["board-d.webp", "film-d.webp", "foil-d.webp", "foley.wav", "shade.webp", "shelf.webp", "steel-d.webp"];
function checkCatalog(folder, matches, expected) {
  const actual = fs.readdirSync(path.join(root, folder), { withFileTypes: true }).filter(matches).map((e) => e.name);
  const extra = actual.filter((n) => !expected.includes(n)), missing = expected.filter((n) => !actual.includes(n));
  if (extra.length || missing.length) throw Error(`Ember Pocket 货架清单不符（${folder}）  未收录 ${extra.join(", ") || "无"}  缺少 ${missing.join(", ") || "无"}`);
}
checkCatalog("src/themes", (e) => e.name.endsWith(".js"), themes.map((id) => id + ".js"));
checkCatalog("assets", (e) => e.isDirectory() || /\.(webp|woff2|wav|bin)$/.test(e.name), [...themes, ...packs.map((n) => n + ".webp"), ...sharedAssets]);
checkCatalog("tools", (e) => /^poster.*\.webp$/.test(e.name), themes.map((id) => "poster-" + id + ".webp"));
const css = fs.readFileSync(path.join(root, "src/app.css"), "utf8").replace(/__POSTER(_\w+)?__/g, (_, n = "") => "data:image/webp;base64," + fs.readFileSync(path.join(here, "poster" + n.toLowerCase().replace("_", "-") + ".webp")).toString("base64")); fs.writeFileSync(path.join(root, "app.css"), css);
for (const n of ["ds/sheet-c", "ds/sheet-f", "ds/env", "ds/cave", "film-d"]) add("assets/" + n + ".webp"); // 第一眼要用的排前面，先下
// assets/<主题>/ 里的到选烟盒时才下
for (const d of ["assets", "fonts"]) for (const f of fs.readdirSync(path.join(root, d), { recursive: true }).sort()) if (/\.(webp|woff2|wav|bin)$/.test(f)) files[d + "/" + f] || add(d + "/" + f); add("app.css", Buffer.from(css));
// 货架必须整面出现。把原始 WebP 原样带进应用，缺木纹、阴影或任一盒图时直接让构建失败。
const shelf = Object.fromEntries(["shelf", "shade", ...packs].map((name) => {
  const bytes = rd("assets/" + name + ".webp");
  if (bytes.toString("ascii", 0, 4) !== "RIFF" || bytes.toString("ascii", 8, 12) !== "WEBP" || bytes.readUInt32LE(4) + 8 !== bytes.length) throw Error(name + " 货架原图损坏");
  return [name, "data:image/webp;base64," + bytes.toString("base64")];
}));
// 后台线程的代码打成一段字串塞进 app.js，不用多下一个文件
const shared = { bundle: true, minify: true, target: ["safari16"], legalComments: "none", write: false }, inline = { name: "worker", setup(b) { b.onResolve({ filter: /^worker:/ }, (a) => ({ path: path.join(root, "src", a.path.slice(7)), namespace: "worker" })); b.onLoad({ filter: /.*/, namespace: "worker" }, async (a) => ({ contents: (await build({ ...shared, entryPoints: [a.path], format: "iife" })).outputFiles[0].contents, loader: "text" })); } };
const r = await build({ ...shared, plugins: [inline], entryPoints: [path.join(root, "src/main.js")], format: "esm", nodePaths: [path.join(here, "node_modules")], define: { __FILES__: JSON.stringify(files), __SHELF__: JSON.stringify(shelf) }, banner: { js: "/* three.js (MIT) https://threejs.org */" } }), js = Buffer.from(r.outputFiles[0].contents); fs.writeFileSync(path.join(root, "app.js"), js);
fs.writeFileSync(path.join(root, "index.html"), fs.readFileSync(path.join(root, "src/index.html"), "utf8").replace("{{themes}}", JSON.stringify(themes)).replaceAll("{{app.css}}", "app.css?v=" + files["app.css"][0]).replaceAll("{{app.js}}", "app.js?v=" + hash(js)));
const kb = (n) => Math.round(n / 1024) + "KB"; const by = {}; for (const [k, v] of Object.entries(files)) { const p = k.match(/^assets\/([^/]+)\//)?.[1] || "根目录资源"; by[p] = (by[p] || 0) + v[1]; } console.log("app.js", kb(js.length), Object.entries(by).map(([k, v]) => k + " " + kb(v)).join("，"));
