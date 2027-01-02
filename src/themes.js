// 货架从左到右、从上到下排列，素材位于 assets/<id>/。
import * as snake from "./themes/snake.js";
import * as ryu from "./themes/ryu.js";
import * as ds from "./themes/ds.js";
import * as va from "./themes/va.js";
import * as lucy from "./themes/lucy.js";
import * as village from "./themes/village.js";

export const THEMES = {
  snake: { id: "snake", ...snake },
  ryu: { id: "ryu", ...ryu },
  ds: { id: "ds", ...ds },
  va: { id: "va", ...va },
  lucy: { id: "lucy", ...lucy },
  village: { id: "village", ...village },
};
export const opening = (save) => Object.hasOwn(THEMES, save?.theme) ? save.theme : "ds";
