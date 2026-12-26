# Optional handoff formats

## Bootstrap

For a new product, confirm the first user action and practical constraints. Choose an appropriate stack unless specified. Use `chore/bootstrap` to add the skeleton, meaningful checks, CI setup and short Project instructions. Reuse [existing checks](verification.md) in established projects.

## 需求回执

State the goal, boundaries, observable result and any decision that affects the outcome. Wait for “开工” only when a proposal needs approval. For 进度 give stage, completed work, next step and pending decisions.

## Small change

    fix: show 登录 on the sign-in button

    Only the label changes. Clicking it still signs the user in.

Keep the brief in Git. Report observed results separately, e.g. “按钮已改成‘登录’，试用账号登录成功，未测移动端。”

## Short plan

    # <目标>
    范围与边界　<包含与不包含的行为>
    验收　<用户动作或输入、预期结果与验证方法>
    风险和回退（高风险必填）　<影响、确认事项、如何恢复>

## 验收包

Lead with what changed and how to try it. For each criterion give the actual outcome, evidence and gaps. Include consequential assumptions, warnings and any explicitly accepted exception. Attach the plan or commit brief, base/head and redacted verification evidence for handoff. Keep private data out of commits and PRs.
