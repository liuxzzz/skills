# liuxzzz / skills

我在实际项目中使用的 Agent Skills。每个 Skill 都能单独安装，包含执行步骤、判断依据和必要的模板。

## 目录

| Skill | 适用场景 |
| --- | --- |
| [oss-issue-to-pr](skills/oss-issue-to-pr/SKILL.md) | 在开源仓库寻找 Bug，排查重复贡献，本地复现和验证修复，再按上游规范提交 PR。 |

## 安装单个 Skill

使用 [Skills CLI](https://github.com/vercel-labs/skills) 安装到 Codex。

```sh
npx skills add liuxzzz/skills --skill oss-issue-to-pr -a codex -g
```

也可以下载本仓库，将 `skills/oss-issue-to-pr` 整个目录复制到 `~/.codex/skills/`。确认安装后的入口文件为 `~/.codex/skills/oss-issue-to-pr/SKILL.md`，然后开启新的 Codex 会话。

## 运行与权限

安装不会启动定时任务，也不会授予任何 GitHub 写入权限。周期运行需要宿主支持调度。默认在修复和提交前分别确认，明确预授权仅在指定范围内生效。不会自动合并 PR。

[审批与交付模板](skills/oss-issue-to-pr/references/delivery.md) · [连续运行与恢复](skills/oss-issue-to-pr/references/runs.md)
