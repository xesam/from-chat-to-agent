import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const websiteDir = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const repoDir = resolve(websiteDir, '..')
const siteDir = resolve(websiteDir, '.site')

await rm(siteDir, { recursive: true, force: true })
await mkdir(resolve(siteDir, '.vitepress'), { recursive: true })

await cp(resolve(repoDir, 'docs', 'zh-CN'), resolve(siteDir, 'zh-CN'), { recursive: true })
await cp(resolve(repoDir, 'docs', 'en'), resolve(siteDir, 'en'), { recursive: true })

const replacements = new Map([
  ['zh-CN/00-overview.md', [
    ['[README.md](../../README.md)', '[项目首页](/zh-CN/)']
  ]],
  ['en/00-overview.md', [
    ['[English README](../../README.en.md)', '[project home](/en/)']
  ]],
  ['zh-CN/09-coding-agent.md', [
    ['[附录](../../README.md#扩展阅读)', '[附录](appendix/claude-agents-md.md)']
  ]],
  ['en/09-coding-agent.md', [
    ['[appendices](../../README.en.md#further-reading)', '[appendices](appendix/claude-agents-md.md)']
  ]]
])

for (const [relativePath, pairs] of replacements) {
  const path = resolve(siteDir, relativePath)
  let content = await readFile(path, 'utf8')
  for (const [from, to] of pairs) content = content.replace(from, to)
  await writeFile(path, content)
}

await cp(resolve(websiteDir, 'pages'), siteDir, { recursive: true })
await cp(resolve(websiteDir, 'public'), resolve(siteDir, 'public'), { recursive: true })
await cp(resolve(websiteDir, '.vitepress', 'theme'), resolve(siteDir, '.vitepress', 'theme'), { recursive: true })
await cp(resolve(websiteDir, '.vitepress', 'config.mts'), resolve(siteDir, '.vitepress', 'config.mts'))

const asset = await readFile(resolve(repoDir, 'assets', 'agent-learning-path.svg'))
await writeFile(resolve(siteDir, 'public', 'agent-learning-path.svg'), asset)
