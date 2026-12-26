# Bootstrap and handoff templates

Adapt the wording and length to the user and task. Keep decisions and evidence easy to find.

## Bootstrap

For a new project without code or tests, start with `chore/bootstrap`. Confirm the first user action and constraints that affect the design (device, local or shared use, accounts, stored data). Choose a mainstream stack the project can verify unless the user specified one. Mention it in the receipt. Create the skeleton and test, lint and build entries, add required setup to the project CI workflow, and fill in the Project section of AGENTS.md. For existing projects reuse documented checks via [verification](verification.md).

## 需求回执

> **目标**　用户要完成什么
>
> **范围与边界**　本次包含什么，哪些保持原样
>
> **验收**　用什么输入或操作，能观察到什么结果
>
> **待决定**　仅列影响结果的选项、代价与建议

If the user asked for a proposal first, invite them to say “开工”. Otherwise proceed within the granted scope.

## docs/work/<id>/plan.md

    # <标题>
    分支 <type>/<id> · 创建 YYYY-MM-DD

    ## 目标与范围
    <目标、包含项、排除项和重要约束>

    ## 验收与验证
    - [ ] <用户动作或输入> → <预期结果> · <自动或实际操作的验证方法>
    - 首次演示（如需产品取舍） <代表性输入和最早可试的路径>
    - 自动检查 verify.sh 和项目要求的其他检查

    ## 决定与交接（按需）
    - <日期> <已确认的变更或取舍>
    - <里程碑> <已验证的结果、缺口、下一步及负责人>

Use the containing commit to identify a local handoff. Keep secrets, private links and raw user data out of durable records.

## 验收包

    ## <标题和用户可见的结果>
    **怎么试**　<可直接执行的操作和预期结果>
    **验收结果**
    - <标准> — <通过 / 失败 / 受阻 / 未测> · <实测方式和结果>
    **风险与缺口**　<警告、跳过项、未验证部分及影响>
    **本版接受的缺口**　<谁、哪个版本、何时补验>
    **假设与顺带发现**　<可调整的选择、未处理的范围外发现>

    <details>
    <summary>验证证据与版本</summary>

    - 计划 `docs/work/<id>/plan.md`，分支 `<branch>`
    - 比较起点 `<BASE>`，目标分支提交 `<BASE_TIP>`，候选 `<SHA>`
    - <verify.sh EVIDENCE，标注删去的敏感信息，另列 CI 实际测试的提交>

    </details>

For a CLI, offer a sample run or a command usable in the current terminal. For a web app, start a local preview when feasible and authorized, check it and share its URL. Track only processes you started. Keep evidence in chat unless publication is authorized.
