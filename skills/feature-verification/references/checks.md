# 本地检查

命令从 Skill 目录运行，数据文件使用绝对路径。成功退出 0，失败返回非零。工具不修改业务数据。

- `python3 scripts/verify.py media SOURCE AUDIO --copy --srt EN.srt ZH.srt` 使用 FFmpeg 比较第一音轨时长、编码、声道、采样率与压缩包内容哈希。重编码时省略 --copy。SRT 检序号、非空、时间顺序、上界和首尾，默认首尾余量 3 秒，超过 10 秒的内部间隔需检查。片头片尾有静音时按录音事实提前设 --edge 秒数。检查不证明听写正确，另抽首中尾、专名和疑似间隔。
- `python3 scripts/verify.py asset js HEADERS BODY` 或 css。用同一次 GET 的最终响应头和解码后的正文，检查 200、类型和 HTML 回退。对首页真实引用的资源执行，检查控制台和交互另做。原始头可能含 Cookie，临时保存时去敏。
- `python3 scripts/verify.py remote REPO origin BRANCH COMMIT` 只读查询远端，检查相等或包含。远端前进且对象本地缺失时，按授权同步后重试，不能把缺对象解释成已丢提交。该命令不证明构建或部署。
- `python3 scripts/verify.py evidence PLAN.json OBSERVED.json` 校验两份脱敏数据的一致性。见 plan.json、observed.json，都是人为构造的测试夹具。先在计划选必要项，观测文件由测试或真实记录生成。相同 run、target、version 用于防混用。每次复测换 run，保持业务预期。保留独立原始证据，不允许据此 JSON 单独证明真实执行。

|检查|数据要求|
|---|---|
|ui|目标是变化后的值。记录 browser、动作、前后值及本次新增相关 errors。仅适合预期有变化的操作|
|write|目标是业务字段子集。记录 live、临时对象 id、独立读取 read_id、写前 before、刷新 readback 和清理后 restored，投影相同字段。无记录用 null，缺失字段不得当 null|
|job|计划写 terminal、outcome、source。记录创建 ID 与结果 ID、提交次数、状态序列、终态后轮询数和实际产物检查结果。正常和取消分别建例，重复提交场景另写领域断言|
|release|计划 version 为完整提交哈希，checks.release 为环境名。观测对应项含 environment、artifact_revision、smoke。版本取部署产物，smoke 取真实业务操作。发布系统使用其他标识时先核对构建映射|
|facts|计划列必须覆盖的事实 ID，实测给 ID 到原始凭据位置的映射。检查缺项与空引用，逐条另查原文是否支持结论|
