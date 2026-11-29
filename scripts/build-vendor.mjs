import { build } from "esbuild"
import { cpSync, mkdirSync, readFileSync } from "node:fs"
import { resolve } from "node:path"

const root = process.cwd()
const vendorDir = resolve(root, "waggylabs/static/waggylabs/vendor")
const easymdeOut = resolve(vendorDir, "easymde")
const codemirrorOut = resolve(vendorDir, "codemirror")

const easymdePkg = JSON.parse(readFileSync(resolve(root, "node_modules/easymde/package.json"), "utf8"))
const codemirrorPkg = JSON.parse(readFileSync(resolve(root, "node_modules/codemirror/package.json"), "utf8"))

mkdirSync(easymdeOut, { recursive: true })
mkdirSync(codemirrorOut, { recursive: true })

// 1. Bundle custom EasyMDE with CodeMirror show-hint and stex mode
await build({
  entryPoints: [resolve(root, "frontend/vendor/easymde.js")],
  bundle: true,
  minify: true,
  format: "iife",
  outfile: resolve(easymdeOut, "easymde.min.js"),
  banner: {
    js: `/*! Custom EasyMDE v${easymdePkg.version} + CodeMirror v${codemirrorPkg.version} (with show-hint & stex) */`,
  },
})

// 2. Copy EasyMDE CSS
cpSync(
  resolve(root, "node_modules/easymde/dist/easymde.min.css"),
  resolve(easymdeOut, "easymde.min.css")
)

// 3. Build minified CodeMirror core JS & CSS
await build({
  entryPoints: [resolve(root, "node_modules/codemirror/lib/codemirror.js")],
  bundle: false,
  minify: true,
  outfile: resolve(codemirrorOut, "codemirror.min.js"),
})

await build({
  entryPoints: [resolve(root, "node_modules/codemirror/lib/codemirror.css")],
  bundle: false,
  minify: true,
  outfile: resolve(codemirrorOut, "codemirror.min.css"),
})

// 4. Sync CodeMirror addon, mode, theme, and lib directories
for (const dir of ["addon", "mode", "theme", "lib"]) {
  cpSync(
    resolve(root, "node_modules/codemirror", dir),
    resolve(codemirrorOut, dir),
    { recursive: true }
  )
}

console.log(`Built EasyMDE v${easymdePkg.version} and CodeMirror v${codemirrorPkg.version} into ${vendorDir}`)
