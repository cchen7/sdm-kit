# 同时支持单 TUI 窗口与双窗口交付流程
分支：feature/single-and-dual-window · 创建：2026-12-12

## 目标 Goal
让用户既能在单个 TUI 窗口内闭环完成立项、编码、隔离评审、手动试跑验收与会话切换，也能继续使用双终端窗口跨工具只读评审。

## 范围 Scope
- 新增跨工具只读独立评审子代理定义：
  - `.agents/skills/sdm/agents/sdm-reviewer.md`，由 `setup.sh` / `install.sh` 软链至 `.claude/agents/sdm-reviewer.md`（供 Claude Code 与 GitHub Copilot CLI 直接识别）
  - `.agents/skills/sdm/agents/sdm-reviewer.toml`，由 `setup.sh` / `install.sh` 软链至 `.codex/agents/sdm-reviewer.toml`（供 OpenAI Codex CLI 直接识别），同时保留项目已有的其他自定义 agent
- 更新 `preflight.sh` 与 `verify.sh`：将 `.codex/` 与 `.agents/`、`.claude/` 对齐纳入元数据排除与 referee 监控列表
- 更新 `SKILL.md`、`template/AGENTS.md` 与 `references/verification.md`：
  - 评审支持双通路：双窗口（第二终端只读控制台）直接执行；单窗口（当前开发会话）禁止原地上文自审，必须派发独立上下文的只读子代理 `sdm-reviewer`（Codex 显式传 `agent_type="sdm-reviewer"` 与 `fork_turns="none"` / `fork_context=false` 阻断父会话历史继承），仅传入 `review-target.sh` 解析出的 `BRANCH / SHA / BASE / PLAN` 与交付模式，并原样转达评审结果
  - 手动验收（“怎么试”）补齐单窗口闭环：Web/GUI/服务类项目支持后台拉起预览并在合并前清理进程；CLI/脚本类项目提示单窗口内联试跑方式（Codex / Claude Code / Copilot CLI 均支持 `!<命令>`，Copilot CLI 还支持 `$` 临时 shell）
  - 会话切换话术与长对话中断指引补充 `/clear` 原地清空上下文（单窗口）与新开会话（双窗口）两种方式
- 更新 `references/git-lifecycle.md`：补齐 Codex CLI（`.codex` 沙箱只读、项目信任与 `fork_turns="none"`）与 GitHub Copilot CLI（`/sandbox` 下 `.git/hooks`、`.git/config`、`.git/worktrees` 只读处理及 `/instructions` 去重）的对照说明
- 更新根目录 `AGENTS.md` 与 `README.md`，准确说明三大 CLI 在单窗口全流程与双窗口交叉评审下的用法
- 在 `tests/test_delivery.py` 补充安装/升级对 Claude/Copilot 与 Codex 双端 `sdm-reviewer` 软链、空仓库首次提交完整性（含全局 gitignore 忽略 `.claude`/`.codex` 场景）、已有自定义 agent 保护及 `codex debug prompt-input` 实机角色加载的自动化测试

## 不做 Out of scope
- 不削弱 `guard.sh`、`preflight.sh`、`verify.sh`、`review-target.sh` 的门禁与差异扫描判定逻辑
- 不引入外部依赖，不修改用户全局配置，也不添加会在沙箱中引发锁冲突的仓库级客户端配置文件

## 验收标准 Acceptance
- [x] 全新空目录安装、已有项目安装及 `--update` 升级均正确建立/更新 `.claude/agents/sdm-reviewer.md` 与 `.codex/agents/sdm-reviewer.toml` 软链，空目录首次提交后工作区干净且 `preflight.sh` 仍正确识别无业务代码，同时不覆盖项目原有的自定义 agent
- [x] 本机安装 `codex` 时，`codex debug prompt-input` 无报错识别出项目级 `sdm-reviewer` 角色
- [x] `SKILL.md`、`template/AGENTS.md`、`verification.md`、`git-lifecycle.md` 与 `README.md` 清晰覆盖 Codex、Claude Code、Copilot CLI 在单 TUI 窗口与双窗口下的完整路径
- [x] `make test` 与 `bash .agents/skills/sdm/scripts/verify.sh` 全部检查通过

## 验证 Verification
- 自动：`bash .agents/skills/sdm/scripts/verify.sh`（运行 `make test` 全量 14 项测试套件，含 `codex debug prompt-input` 实机角色发现测试，并完成差异扫描；`.agents/`、`.claude/`、`.codex/`、`AGENTS.md` 的 referee 变更提示属于本工作项对 skill 本身的预期修改）
- 手动：在临时目录实测空目录首次安装、已有项目升级、冲突保护与 `codex debug prompt-input`，并在本仓库实跑 `setup.sh`、`preflight.sh` 与 `review-target.sh`

## 交接 Handoff
- 基线提交（base）：`91bd9b2eb9c71f77b608fe2b994b69c0a4c1454f`（`main`）
- 候选提交（head）：见 `feature/single-and-dual-window` 最新提交
- 证据：`verify.sh` 全量测试通过（含 `test_codex_discovers_installed_reviewer_role`、`test_empty_repo_install_commits_all_links_and_protects_existing_reviewer` 与 `test_install_and_upgrade_preserve_consumer_settings`）
- 缺口：无
- 下一位负责人：PM 验收（可直接在本窗口输入 `评审`，或在第二终端输入 `评审`），确认后回复“合并”

## 变更记录 Changes
- 2026-12-12 立项：在保留双窗口跨工具评审的基础上，补齐单 TUI 窗口全生命周期支持。
- 2026-12-12 补充范围：对齐补齐 Codex CLI 原生 `.codex/agents/sdm-reviewer.toml` 角色软链、`fork_turns="none"` 历史隔离指令及实机验证测试。
