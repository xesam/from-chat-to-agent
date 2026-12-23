import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'

const repo = 'https://github.com/xesam/from-chat-to-agent'
const siteUrl = 'https://xesam.github.io/from-chat-to-agent/'
const base = '/from-chat-to-agent/'

const zhSidebar = [
  {
    text: '开始',
    items: [
      { text: '项目首页', link: '/zh-CN/' },
      { text: '项目总览', link: '/zh-CN/00-overview' }
    ]
  },
  {
    text: '从 Chat 到 Agent',
    items: [
      { text: '第一章 · 对话 API 基础', link: '/zh-CN/01-api-basics' },
      { text: '第二章 · Function Calling', link: '/zh-CN/02-function-calling' },
      { text: '第三章 · Agent 循环', link: '/zh-CN/03-agent-loop' },
      { text: '第四章 · 网页总结工具', link: '/zh-CN/04-web-summarizer' },
      { text: '第五章 · MCP 协议集成', link: '/zh-CN/05-mcp-integration' },
      { text: '第六章 · Skill 机制', link: '/zh-CN/06-skills' },
      { text: '第七章 · 上下文管理', link: '/zh-CN/07-context-management' },
      { text: '第八章 · Sub-agent', link: '/zh-CN/08-sub-agent' },
      { text: '第九章 · 最小编码 Agent', link: '/zh-CN/09-coding-agent' }
    ]
  },
  {
    text: '附录',
    items: [
      { text: 'CLAUDE.md / AGENTS.md', link: '/zh-CN/appendix/claude-agents-md' },
      { text: 'Prompt Caching', link: '/zh-CN/appendix/prompt-caching' },
      { text: '常见问题', link: '/zh-CN/appendix/faq' }
    ]
  }
]

const enSidebar = [
  {
    text: 'Start',
    items: [
      { text: 'Project Home', link: '/en/' },
      { text: 'Project Overview', link: '/en/00-overview' }
    ]
  },
  {
    text: 'From Chat to Agent',
    items: [
      { text: 'Chapter 1 · Chat API Basics', link: '/en/01-api-basics' },
      { text: 'Chapter 2 · Function Calling', link: '/en/02-function-calling' },
      { text: 'Chapter 3 · Agent Loop', link: '/en/03-agent-loop' },
      { text: 'Chapter 4 · Web Summarizer', link: '/en/04-web-summarizer' },
      { text: 'Chapter 5 · MCP Integration', link: '/en/05-mcp-integration' },
      { text: 'Chapter 6 · Skills', link: '/en/06-skills' },
      { text: 'Chapter 7 · Context Management', link: '/en/07-context-management' },
      { text: 'Chapter 8 · Sub-agents', link: '/en/08-sub-agent' },
      { text: 'Chapter 9 · Coding Agent', link: '/en/09-coding-agent' }
    ]
  },
  {
    text: 'Appendices',
    items: [
      { text: 'CLAUDE.md / AGENTS.md', link: '/en/appendix/claude-agents-md' },
      { text: 'Prompt Caching', link: '/en/appendix/prompt-caching' },
      { text: 'FAQ', link: '/en/appendix/faq' }
    ]
  }
]

function pageUrl(relativePath: string) {
  const path = relativePath.replace(/(?:index)?\.md$/, '').replace(/\.md$/, '')
  return new URL(path, siteUrl).href
}

export default withMermaid(defineConfig({
  title: 'From Chat to Agent',
  description: 'Build an AI Agent from scratch, step by step.',
  lang: 'zh-CN',
  base,
  cleanUrls: true,
  lastUpdated: true,
  outDir: '../dist',
  vite: {
    optimizeDeps: {
      include: ['mermaid', 'fastdom']
    }
  },
  sitemap: { hostname: siteUrl },
  head: [
    ['meta', { name: 'theme-color', content: '#0f766e' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:site_name', content: 'From Chat to Agent' }],
    ['meta', { name: 'twitter:card', content: 'summary_large_image' }],
    ['link', { rel: 'icon', type: 'image/svg+xml', href: `${base}agent-learning-path.svg` }]
  ],
  themeConfig: {
    logo: '/agent-learning-path.svg',
    siteTitle: 'From Chat to Agent',
    socialLinks: [{ icon: 'github', link: repo }],
    search: { provider: 'local' },
    outline: { level: [2, 3] }
  },
  locales: {
    root: {
      label: '简体中文',
      lang: 'zh-CN',
      link: '/zh-CN/',
      themeConfig: {
        nav: [
          { text: '教程', link: '/zh-CN/00-overview' },
          { text: '学习路线', link: '/zh-CN/01-api-basics' },
          { text: 'GitHub', link: repo }
        ],
        sidebar: { '/zh-CN/': zhSidebar },
        editLink: { pattern: `${repo}/edit/main/docs/:path`, text: '在 GitHub 上编辑此页' },
        lastUpdated: { text: '最后更新于' },
        docFooter: { prev: '上一页', next: '下一页' },
        outline: { label: '页面导航' }
      }
    },
    en: {
      label: 'English',
      lang: 'en-US',
      link: '/en/',
      title: 'From Chat to Agent',
      description: 'Build an AI Agent from scratch, step by step.',
      themeConfig: {
        nav: [
          { text: 'Guide', link: '/en/00-overview' },
          { text: 'Learning Path', link: '/en/01-api-basics' },
          { text: 'GitHub', link: repo }
        ],
        sidebar: { '/en/': enSidebar },
        editLink: { pattern: `${repo}/edit/main/docs/:path`, text: 'Edit this page on GitHub' },
        lastUpdated: { text: 'Last updated' },
        docFooter: { prev: 'Previous', next: 'Next' },
        outline: { label: 'On this page' }
      }
    }
  },
  transformHead({ pageData }) {
    const relativePath = pageData.relativePath
    const canonical = pageUrl(relativePath)
    const isZh = relativePath.startsWith('zh-CN/')
    const isEn = relativePath.startsWith('en/')
    const counterpart = isZh
      ? relativePath.replace(/^zh-CN\//, 'en/')
      : isEn
        ? relativePath.replace(/^en\//, 'zh-CN/')
        : null

    const head = [
      ['link', { rel: 'canonical', href: canonical }],
      ['meta', { property: 'og:url', content: canonical }],
      ['meta', { property: 'og:title', content: pageData.title || 'From Chat to Agent' }]
    ] as [string, Record<string, string>][]

    if (counterpart) {
      head.push(
        ['link', { rel: 'alternate', hreflang: isZh ? 'zh-CN' : 'en', href: canonical }],
        ['link', { rel: 'alternate', hreflang: isZh ? 'en' : 'zh-CN', href: pageUrl(counterpart) }],
        ['link', { rel: 'alternate', hreflang: 'x-default', href: siteUrl }]
      )
    }

    return head
  }
}))
