import { readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { bundle } from "@remotion/bundler";
import { openBrowser, renderMedia, selectComposition } from "@remotion/renderer";

const [propsFile, outputLocation, browserExecutable] = process.argv.slice(2);
const inputProps = JSON.parse(await readFile(propsFile, "utf8"));
const serveUrl = await bundle({
  entryPoint: fileURLToPath(new URL("./index.jsx", import.meta.url)),
  outDir: join(dirname(outputLocation), "bundle"),
  enableCaching: false,
});
const browser = await openBrowser("chrome", { browserExecutable });
try {
  const composition = await selectComposition({
    serveUrl,
    id: "Spec001Vertical",
    inputProps,
    puppeteerInstance: browser,
  });
  await renderMedia({
    serveUrl,
    composition,
    inputProps,
    outputLocation,
    puppeteerInstance: browser,
    codec: "h264",
    pixelFormat: "yuv420p",
    muted: true,
    concurrency: 3,
    x264Preset: "veryfast",
  });
} finally {
  await browser.close({ silent: true });
}
