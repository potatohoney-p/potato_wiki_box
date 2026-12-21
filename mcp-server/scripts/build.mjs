import { appendFile, chmod, readdir, readFile } from "node:fs/promises"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { build } from "esbuild"

const root = fileURLToPath(new URL("../", import.meta.url))
const outfile = fileURLToPath(new URL("../dist/index.js", import.meta.url))

const result = await build({
  absWorkingDir: root,
  entryPoints: ["src/index.ts"],
  outfile,
  bundle: true,
  platform: "node",
  format: "esm",
  target: "node20",
  packages: "bundle",
  sourcemap: false,
  legalComments: "eof",
  metafile: true,
})

// dist/index.js is the only file that ships (npm `files`, Tauri resource), and
// the bundled MIT/ISC/BSD dependencies require their copyright and license
// notices to travel with it. None of them carry `@license` comments that
// `legalComments` would keep, so append each package's own license file.
await appendFile(outfile, await thirdPartyNotice(result.metafile))

if (process.platform !== "win32") {
  await chmod(outfile, 0o755)
}

async function thirdPartyNotice(metafile) {
  const packageDirs = new Set()
  for (const input of Object.keys(metafile.inputs)) {
    // Greedy match: the innermost node_modules entry owns the file.
    const match = input.replaceAll("\\", "/").match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)\//)
    if (match) packageDirs.add(match[1])
  }

  const packages = []
  for (const dir of packageDirs) {
    const absoluteDir = path.resolve(root, dir)
    const manifest = JSON.parse(await readFile(path.join(absoluteDir, "package.json"), "utf8"))
    const licenseFile = (await readdir(absoluteDir))
      .filter((name) => /^(licen[cs]e|copying)(\.(md|txt))?$/i.test(name))
      .sort()[0]
    if (!licenseFile) {
      throw new Error(`No license file found for bundled package ${manifest.name} in ${dir}`)
    }
    const text = await readFile(path.join(absoluteDir, licenseFile), "utf8")
    packages.push({ name: manifest.name, version: manifest.version, license: manifest.license, text })
  }
  packages.sort((a, b) => a.name.localeCompare(b.name) || a.version.localeCompare(b.version))

  const lines = [
    "potato box MCP server. Copyright (C) 2026 potato box contributors.",
    "Modified from the LLM Wiki MCP server, Copyright (C) 2024-2026 Yong Su.",
    "Distributed under the GNU General Public License, version 3 only (see LICENSE).",
    "",
    "This file bundles the following third-party packages. Each remains under",
    "its own license; the texts below are copied from the installed packages.",
  ]
  for (const pkg of packages) {
    lines.push("", `---- ${pkg.name} ${pkg.version} (${pkg.license}) ----`, "")
    lines.push(...pkg.text.replace(/\r\n?/g, "\n").trimEnd().split("\n"))
  }
  const body = lines
    .map((line) => (line ? ` * ${line.replaceAll("*/", "* /")}` : " *"))
    .join("\n")
  return `\n/*!\n${body}\n */\n`
}
