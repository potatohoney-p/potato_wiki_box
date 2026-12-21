import { execFileSync } from "node:child_process"
import { readFile, stat } from "node:fs/promises"
import path from "node:path"
import process from "node:process"
import { unified } from "unified"
import remarkParse from "remark-parse"
import { visit } from "unist-util-visit"

const root = process.cwd()
const output = execFileSync(
  "git",
  ["ls-files", "--cached", "--others", "--exclude-standard", "--", "*.md"],
  { cwd: root, encoding: "utf8" },
)
const markdownFiles = output.split(/\r?\n/).filter(Boolean)
const failures = []
let checkedLinks = 0

for (const relativeFile of markdownFiles) {
  const absoluteFile = path.resolve(root, relativeFile)
  const source = await readFile(absoluteFile, "utf8").catch((error) => {
    if (error?.code === "ENOENT") return null
    throw error
  })
  if (source === null) continue
  const tree = unified().use(remarkParse).parse(source)

  const targets = []
  visit(tree, (node) => {
    const line = node.position?.start.line ?? 1
    if (node.type === "html" && typeof node.value === "string") {
      targets.push(...htmlTargets(node.value, line))
      return
    }
    if (["link", "image", "definition"].includes(node.type) && typeof node.url === "string") {
      targets.push({ url: node.url, line })
    }
  })

  const pending = []
  for (const { url, line } of targets) {
    const rawTarget = url.trim()
    if (!rawTarget || rawTarget.startsWith("#") || /^[a-z][a-z0-9+.-]*:/i.test(rawTarget)) {
      continue
    }

    let decodedTarget
    try {
      decodedTarget = decodeURIComponent(rawTarget.split("#", 1)[0].split("?", 1)[0])
    } catch {
      failures.push(`${relativeFile}:${line} invalid URL encoding: ${rawTarget}`)
      continue
    }
    if (!decodedTarget) continue

    checkedLinks += 1
    const resolved = path.resolve(path.dirname(absoluteFile), decodedTarget)
    const relativeResolved = path.relative(root, resolved)
    if (relativeResolved.startsWith("..") || path.isAbsolute(relativeResolved)) {
      failures.push(`${relativeFile}:${line} escapes repository: ${rawTarget}`)
      continue
    }
    pending.push(
      stat(resolved).catch(() => {
        failures.push(`${relativeFile}:${line} missing local target: ${url}`)
      }),
    )
  }
  await Promise.all(pending)
}

if (failures.length > 0) {
  console.error(failures.join("\n"))
  process.exitCode = 1
} else {
  console.log(`Checked ${checkedLinks} local links across ${markdownFiles.length} Markdown files.`)
}

// Raw HTML in Markdown (for example <img src> and <a href> in the READMEs) is
// an opaque "html" node to remark, so read src and href attributes from its
// tags. Comments are blanked first; newlines are kept so line numbers stay right.
function htmlTargets(html, firstLine) {
  const visible = html.replace(/<!--[\s\S]*?-->/g, (comment) => comment.replace(/[^\n]/g, " "))
  const found = []
  for (const tag of visible.matchAll(/<[a-z][^>]*>/gi)) {
    for (const attribute of tag[0].matchAll(/\s(?:src|href)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))/gi)) {
      const offset = tag.index + attribute.index
      const line = firstLine + (visible.slice(0, offset).match(/\n/g)?.length ?? 0)
      found.push({ url: attribute[1] ?? attribute[2] ?? attribute[3], line })
    }
  }
  return found
}
