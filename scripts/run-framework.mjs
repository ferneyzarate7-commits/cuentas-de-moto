import { copyFile, mkdir } from "node:fs/promises";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { readExecutionProfile } from "./execution-profile.mjs";

const [command, ...args] = process.argv.slice(2);
if (!["dev", "build"].includes(command)) throw new Error("Expected dev or build.");
await import("./portable-html.mjs");
if (command === "build" && process.env.VERCEL === "1") {
  const {bundleMotoCss}=await import("./bundle-moto-css.mjs");
  await bundleMotoCss();
}
await Promise.all(["pdf.min.mjs", "pdf.worker.min.mjs"].map(name =>
  copyFile(new URL("../node_modules/pdfjs-dist/build/" + name, import.meta.url),
    new URL("../public/" + name, import.meta.url))
));
const ocrDir = new URL("../public/ocr/", import.meta.url);
await mkdir(ocrDir, { recursive:true });
const ocrAssets = {
  "tesseract.min.js":"tesseract.js/dist/tesseract.min.js",
  "worker.min.js":"tesseract.js/dist/worker.min.js",
  "tesseract-core-lstm.wasm.js":"tesseract.js-core/tesseract-core-lstm.wasm.js",
  "spa.traineddata.gz":"@tesseract.js-data/spa/4.0.0_best_int/spa.traineddata.gz",
};
await Promise.all(Object.entries(ocrAssets).map(([name,source]) =>
  copyFile(new URL("../node_modules/" + source, import.meta.url), new URL(name, ocrDir))
));
const managedLinux = readExecutionProfile() === "managed-linux";

if (managedLinux && command === "build") {
  const result = spawnSync("bash", [
    fileURLToPath(new URL("./build-verified.sh", import.meta.url)), ...args,
  ], { stdio: "inherit" });
  if (result.error) throw result.error;
  process.exit(result.status ?? 1);
}

// Import in this process so the preview owner retains its PID and signals.
const cli = new URL(managedLinux
  ? "../node_modules/vite/bin/vite.js"
  : "../node_modules/vinext/dist/cli.js", import.meta.url);
process.argv = [process.execPath, fileURLToPath(cli), command,
  ...(!managedLinux && command === "dev" ? ["--port", "5173"] : []), ...args];
await import(cli.href);
