# 同时支持单 TUI 窗口与双窗口交付流程
分支：feature/single-and-dual-window · 创建：2026-12-12

## 目标 Goal
让用户既能在单个 TUI 窗口内闭环完成立项、编码、隔离评审、手动试跑验收与会话切换，也能继续使用双终端窗口跨工具只读评审。

## 范围 Scope
- 新增只读独立评审子代理定义 `.agents/skills/sdm/agents/sdm-reviewer.md`，并通过 `setup.sh` 与 `install.sh` 软链至 `.claude/agents/sdm-reviewer.md`（供 Claude Code 与 GitHub Copilot CLI 直接识别发现，且保留项目已有的其他自定义 agent）
- 更新 `SKILL.md`、`template/AGENTS.md` 与 `references/verification.md`：
  - 评审支持双通路：双窗口（第二终端只读控制台）直接执行；单窗口（当前开发会话）禁止原地上文自审，必须派发独立上下文的只读子代理（优先 `sdm-reviewer`），仅传入 `review-target.sh` 解析出的 `BRANCH / SHA / BASE / PLAN` 与交付模式，并原样转达评审结果
  - 手动验收（“怎么试”）补齐单窗口闭环：Web/GUI/服务类项目支持后台拉起预览并在合并前清理进程；CLI/脚本类项目提示单窗口内联试跑方式（`!<命令>` 或 Copilot CLI `$` 临时 shell）
  - 会话切换话术与长对话中断指引补充 `/clear` 原地清空上下文（单窗口）与新开会话（双窗口）两种方式
- 更新 `references/git-lifecycle.md`：补齐 GitHub Copilot CLI 的 `/sandbox` 限制说明（`.git/hooks`、`.git/config`、`.git/worktrees` 只读时的 `setup.sh`、`git push origin HEAD` 与可选 worktree 处理）以及单/双窗口对照说明（含 `/instructions` 去重提示）
- 更新根目录 `AGENTS.md` 与 `README.md`，准确说明单窗口全流程与双窗口交叉评审两种用法及 `/sdm`、`/clear` 等日常操作
- 在 `tests/test_delivery.py` 补充安装/升级对 `sdm-reviewer` 软链、空仓库首次提交完整性及已有自定义 agent 保护的自动化测试

## 不做 Out of scope
- 不改动 `guard.sh`、`preflight.sh`、`verify.sh`、`review-target.sh` 的核心门禁与差异扫描判定逻辑
- 不引入外部依赖，不修改用户全局配置，也不添加会在沙箱中引发锁冲突的仓库级客户端配置文件

## 验收标准 Acceptance
- [x] 全新空目录安装、已有项目安装及 `--update` 升级均正确建立/更新 `.agents/skills/sdm/agents/sdm-reviewer.md` 与 `.claude/agents/sdm-reviewer.md` 软链，空目录首次提交后工作区干净，且不覆盖项目原有的自定义 agent
- [x] `SKILL.md`、`template/AGENTS.md`、`verification.md`、`git-lifecycle.md` 与 `README.md` 清晰覆盖单 TUI 窗口（子代理盲审、后台/内嵌试跑、`/clear` 切换）与双窗口（第二终端只读评审）两套路径及 Copilot CLI 沙箱注意事项
- [x] `make test` 与 `bash .agents/skills/sdm/scripts/verify.sh` 全部检查通过

## 验证 Verification
- 自动：`bash .agents/skills/sdm/scripts/verify.sh`（运行 `make test` 全量 13 项测试套件并完成差异扫描；`.agents/`、`.claude/`、`AGENTS.md` 的 referee 变更提示属于本工作项对 skill 本身的预期修改）
- 手动：在临时目录实测空目录首次安装、已有项目升级与冲突保护，并在本仓库实跑 `setup.sh`、`preflight.sh` 与 `review-target.sh`

## 交接 Handoff
- 基线提交（base）：`91bd9b2eb9c71f77b608fe2b994b69c0a4c1454f`（`main`）
- 候选提交（head）：见 `feature/single-and-dual-window` 最新提交
- 证据：`verify.sh` 全量测试通过（新增 `test_empty_repo_install_commits_all_links_and_protects_existing_reviewer` 并扩展 `test_install_and_upgrade_preserve_consumer_settings`）
- 缺口：无
- 下一位负责人：PM 验收（可直接在本窗口输入 `评审`，或在第二终端输入 `评审`），确认后回复“合并”

## 变更记录 Changes
- 2026-12-12 立项：在保留双窗口跨工具评审的基础上，补齐单 TUI 窗口全生命周期支持。
