# liuxzzz / skills

从日常开发和写作中整理的 7 个 Agent Skills。每个都能单独安装，无需复制个人配置。

## 目录

| Skill | 适用场景 |
| --- | --- |
| [oss-issue-to-pr](skills/oss-issue-to-pr/SKILL.md) | 筛选开源 Issue、排查重复贡献、本地复现与验证，按上游规范提交和跟进 PR。 |
| [git-push](skills/git-push/SKILL.md) | 按业务模块拆分提交，区分本地提交和推送，核对远端分支。 |
| [feature-verification](skills/feature-verification/SKILL.md) | 从真实入口重验修复，检查数据回读、任务终态、发布版本、静态资源和媒体交付。 |
| [anthropic-diagrams](skills/anthropic-diagrams/SKILL.md) | 用简洁的形状、颜色和箭头解释技术机制，附两份可编辑的 SVG 模板。 |
| [technical-blog](skills/technical-blog/SKILL.md) | 把讨论、源码和实验整理成文章，制作插图并检查站点预览。 |
| [industry-daily](skills/industry-daily/SKILL.md) | 按时间窗口查证行业动态，合并重复报道，生成附原始来源的日报。 |
| [project-feature-map](skills/project-feature-map/SKILL.md) | 从用户症状追到入口、源码和测试，检查功能地图中的文件路径是否仍有效。 |

## 安装

使用 [Skills CLI](https://github.com/vercel-labs/skills) 查看可用项目，再按需安装到 Codex。

```sh
npx skills add liuxzzz/skills --list
npx skills add liuxzzz/skills --skill oss-issue-to-pr -a codex -g
```

将 `--skill` 后的名称替换为目录中的任意一项。手动安装时，复制完整的 `skills/<name>/` 到 `~/.codex/skills/<name>/`，保留子目录，开启新会话。若已有同名的本地定制版，请先比较差异，避免覆盖。

## 工具与权限

- 功能地图与验收脚本使用 Python 3.9+。仓库检查需要 Git，媒体检查另需 FFmpeg 和 ffprobe。验收脚本附带的 JSON 是自测数据，真实验收需另行采集证据。
- 博客插图导出可选用 Python Playwright 与 Chromium。写文章和编辑 SVG 无需安装浏览器依赖。
- 日报采写需要可核查的当期来源。安装不会启动定时任务、授予写入权限或自动发布。
- 开源贡献默认在修复和提交前分别确认。预授权只在明确指定的范围内生效，不自动合并 PR。

[贡献审批与交付](skills/oss-issue-to-pr/references/delivery.md) · [连续运行与恢复](skills/oss-issue-to-pr/references/runs.md) · [验收检查项](skills/feature-verification/references/checks.md) · [功能定位路径](skills/project-feature-map/references/routes.md)
