// Copies the Pyodide runtime (Python compiled to WebAssembly) into public/pyodide so the app serves it
// from its own origin: no third-party CDN, works offline once cached, and fits the strict CSP.
import { cpSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const src = join(root, "node_modules/pyodide");
const dst = join(root, "public/pyodide");
const files = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];
const version = JSON.parse(readFileSync(join(src, "package.json"), "utf8")).version;
const stamp = join(dst, `.version-${version}`);
if (existsSync(stamp)) process.exit(0);
mkdirSync(dst, { recursive: true });
for (const f of files) cpSync(join(src, f), join(dst, f));
cpSync(join(src, "package.json"), stamp);
console.log(`[pyodide] copied ${version} to public/pyodide`);
