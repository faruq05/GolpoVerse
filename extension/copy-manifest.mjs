// Chrome loads the unpacked folder dist/, so the manifest goes there too.
import { copyFileSync } from "node:fs";

copyFileSync("manifest.json", "dist/manifest.json");
