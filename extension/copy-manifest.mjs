// Chrome loads the unpacked folder dist/, so the manifest goes there too.
import { copyFileSync, mkdirSync } from "node:fs";

copyFileSync("manifest.json", "dist/manifest.json");
mkdirSync("dist/icons", { recursive: true });
for (const size of [16, 48, 128]) copyFileSync(`icons/icon${size}.png`, `dist/icons/icon${size}.png`);
