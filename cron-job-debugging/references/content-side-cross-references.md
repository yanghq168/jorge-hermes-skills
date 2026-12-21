# 内容侧（content-platforms）交叉参考索引

> 本文件收录 `cron-job-debugging` 正文里指向 `content-platforms` 的**内容侧**参考文件说明。
> 职责边界：**本技能负责「投递/调度」侧，`content-platforms` 负责「内容产物」侧。**
> 需要内容侧的缺陷族实录时，直接去 `content-platforms/references/` 查。

## 交叉参考清单

- `productivity/content-platforms/references/topic-pool-rotation-and-length-engineering.md` — **content-quality failures that stay green**: pool sizing, LRU rotation, length assertions, `str.format()` silent-drop check (companion to the delivery-side references above)
- `productivity/content-platforms/references/orphan-extensions-and-hand-arithmetic-audit.md` — **孤儿扩写 + 人工算账审计**：扩写段落整个换成另一个故事；自动化审计全绿但手工通读抓到 9 处硬伤。含 ORPHAN 检测规则的三次踩坑、通读要盯的 6 条链、批次替换原子性陷阱
- `productivity/content-platforms/references/audit-tool-death-and-prompt-language.md` — **审计工具自己死了**（linter 连坏 2 晚，退出码被管道吞掉 →「全绿」是假的；「写了函数 ≠ 规则生效」）+ 配图提示词混中文 + 周期频次 vs 年度汇总。**跑审计工具必须单独看退出码**
- `productivity/content-platforms/references/hook-promise-and-title-payoff-audit.md` — **钩子承诺不兑现（标题党翻车）**：钩子/标题承诺的画面、引语、数字正文一个字都没写 → 读者点进来想看的东西看不到。2026-11-06 实测 10/10 长文命中且全程绿灯。内容侧的「单字段自洽、跨字段失配查不到」盲区。**2026-11-07 已落地 `HOOK_PROMISE` 规则**（实测会 fire），并记录了规则自身「装配口径只认 story_* → 微头条池整池假阳性」的坑
- `productivity/content-platforms/references/character-lifecycle-and-timeline-chain-audit.md` — **缺陷十一「人物生死状态链断裂」+ 缺陷十二「时间线链打架」**：已故角色仍在对话里说话（死人复活）、同一事件两个时点（丧事当天 vs 三个月后）。2026-11-10 实测，audit/lint/脚本全绿 + 飞书已送达仍靠通读抓到 10 处硬伤。含**通读清单 8 条链 → 10 条链**（新增⑨角色生死状态链、⑩时间线链）、⚠️ **`lint --pool` 必须指向生成器脚本本身，指向池数据文件会 exit 2（参数用错 ≠ 内容有问题）**、按事件关键词全池回扫
- `productivity/content-platforms/references/golden-echo-and-label-provenance-audit.md` — **金句复读 + 金句标签对不上实际出处（第九类跨字段失配）**：同一句金句在 viewpoint/action/结局里被整句复读 → 读者在同一篇里看到同一段话连说两遍；且模板把 `golden1/2/3` 标成【故事A结尾】/【故事B结尾】/【文章结尾】，但金句是按**池槽位**写的、不是按**实际出处**写的 —— 14 条长文实测 0 条真落在标注位置。2026-11-08 实测命中 27 处，全程绿灯。**2026-11-08 已落地 `GOLDEN_ECHO` 规则**（实测会 fire）。通用教训：「摘要卡 + 正文」型结构天然产生复读缺陷，规则要按「跨字段重复」查而不是按「字段内自洽」查
- `productivity/content-platforms/references/cross-field-defect-detection.md` — **缺陷十三/十四/十五「跨字段·跨夜失配」**：跨夜同故事碰撞（`SHADOW_MAP` 只挡当晚，挡不住「前一晚的长文 == 今晚的微头条」，60 天模拟 20%）、钩子整句在正文里逐字复读（`HOOK_PROMISE` 只查「有没有兑现」）、金句出处标注对不上实际出处（9/20 不符）。含**守卫夜数调参表**（3/3 碰撞 0/60 且两池覆盖 10/10；5/5 会把微头条覆盖压到 4/10）、**检测与修复代码**、以及「必须调用真实生产函数而不是在测试脚本里复刻逻辑」的踩坑
- `productivity/content-platforms/scripts/check_pool_type_false_positives.py` — **跨池型假阳性检测器**：给 linter 加完新规则后跑它，逐池把「命中项 + 该池正文字段」并排打出来供人工核对。退出码 2 = 装配不出正文 = 该池字段结构不匹配 = 假阳性来源。⚠️ 不要只看汇总数
- **🔴 2026-12-05 实测：`--extensions` 默认「关」⇒ 不传 = 扩写段完全不参与扫描 = 漏检一半正文。**
  `check_pool_type_false_positives.py` / `scan_pool_defects.py` / `lint_content_consistency.py`
  三支都接受 `--extensions`，但它是**可选参数，默认不加载扩写段落**
  ⇒ 不传时，扩写段（`toutiao_story_extensions.py`）里的缺陷**一律逃逸**，
  而扩写段恰恰是「孤儿人物 / 前提链打架 / 称谓漂移 / 金句复读」的高发区。
  **2026-12-05 那晚抓到 3 处硬伤，其中 2 处都在扩写段里** —— 不带 `--extensions`
  跑的扫描器全部放行。**判别口诀：报出的缺陷在主池搜不到兑现点，先 grep 扩写文件
  确认它是不是「装配口径漏了文件」**（与 §「兑现点定位」同源，但方向相反：
  漏传 `--extensions` 这次造成的是**漏报**而不是假阳性）。
  **复制粘贴版命令（别手敲 flag）**：
  ```bash
  POOL=~/.hermes/cron/scripts/toutiao-article-daily.py
  EXT=~/.hermes/cron/scripts/toutiao_story_extensions.py
  L=~/.hermes/skills/productivity/content-platforms/scripts
  python3 $L/lint_content_consistency.py          --pool $POOL --extensions $EXT
  python3 $L/check_pool_type_false_positives.py   --pool $POOL --extensions $EXT
  python3 $L/scan_pool_defects.py                 --pool $POOL --extensions $EXT
  python3 $L/verify_cross_night_collisions.py     --pool $POOL      # ⚠️ 这支不接受 --extensions，给了 exit 2
  ```
- **🔴 2026-12-05 实测：即便 audit/lint/FP/scan/跨夜碰撞 全部 exit 0 + 备用通道已回查送达，
  人工通读仍抓到 3 处读者可见硬伤** —— 再次证明「工具全绿 ≠ 内容对」。
  当晚三处：① **同一物件的行为前提链**（主池「年底把本子摊给三个儿子看」vs 扩写「从来不给人看」+
  「翻本子看了看」⇒ 同一本子两套行为）② **同篇称谓不唯一**（正文「大儿媳」×8 vs 扩写「老大媳妇」）
  ③ **金句 9 字近复读**（「来的有回报/不来的没话说」vs「来的人有回报/不来的人没话说」
  ⇒ **恰好 9 字，低于 `GOLDEN_ECHO_MINLEN=10` 而漏网**）。
  ⇒ **通读时金句复读要用 difflib ≥7 字兜底扫，不能只靠 linter 的 10 字阈值。**
  详见 `productivity/content-platforms/references/golden-echo-and-label-provenance-audit.md` §九
  与 `productivity/content-platforms/references/scene-provenance-and-part-name-consistency.md` ㉛。
- **🔴 2026-12-07 实测：金额守恒不只查「加法」，还要查「漏项」—— 缺陷二十二「未量化的周期性给付」是全新缺陷族。**
  - 形态：正文写「从他上高中开始，**就每个月给他打钱**」（**未给单价**），后文写「3万 + 5万 + 12万，**加起来正好20万**」——
    分项求和确实等于 20，但**高中三年的月供根本不在那 20 万里** ⇒ 读者一算就发现账对不上。
  - **二阶冲突更隐蔽**：扩写段写「把那**20万的流水**全打了出来」⇒ 账本是**全部**流水 ⇒ 与「另外还每月给钱」直接打架。
  - **根因**：现有规则族（`check_sum_vs_total` / `check_inherited_total` / `check_split_vs_sum` / `check_period_total`）
    全部只查**已量化的分项求和**，**没有任何一条查「未量化的周期性给付 + 文中总额」** ⇒ 自动化必然全绿。
  - **修法**：把周期项**量化并并入总额**（「每月500块×三年＝1万8」＋「3万＋3万2＋12万」⇒ 一共20万），
    并保持**标题/扩写段/结局三处对同一个总额自洽**（20万 ⇒ 三处仍成立）。
  - **判别口诀**：正文出现「每个月/每周给他打钱」这类**周期性给付却没给单价**，同时文中有**总额**（"一共X万"/"加起来X万"）
    ⇒ 必查「周期项是否被计入总额」。**金额守恒 = 加法对 + 无漏项。**
  - **配套扫描**：用「周期性给付(量化?) + 文中总额」联合正则扫全池，可一次性找出同类漏项（本例 20 条仅 1 处真命中）。
  - **同源教训**：`check_sum_vs_total` 这类规则**只认已写出的数字**——凡是没有数字的支出，**任何求和规则都看不见**。
    ⇒ 人工通读时凡遇「每个月/每年都……」句式，一律回头核总额。
- **⚠️ 2026-12-08 实测：连续 106 天后，「读者手上的那份仍是修复前版本」必须写进交付报告。**
  - 当晚在**已投递之后**才发现 2 处读者可见内容硬伤并修好了源码（时区链 + 故事内核碰撞，
    共改 9 处、19/19 双向断言通过、工具链全绿），但**投递无法回退** ⇒ 用户读到的仍是旧稿。
  - ⇒ 报告里必须显式写：**「今晚送达的那份仍是修复前版本（缺陷①、②）；修复从<方向>下次被 LRU 抽到时生效（长文池 10 条 ÷ 1 条/晚 ⇒ 约 N 夜后，即 <日期> 前后）」**。
    不写这句，用户会以为今晚读到的就是修好的版本 —— 这是**内容侧修复 + 交付侧已发送**叠加出来的独有缺口。
  - 通用化：**任何「投递后才发现缺陷」的修复，都要在报告里给出「生效时间点」而不是只说「已修复」**。
    交付不可回退 ⇒ 「已修好」和「用户读到了修好的」是两件事。
- **⚠️ 2026-12-08 实测：连续 106 天的慢性故障夜，「不重复探针」这条纪律依然正确，但要主动把探针结论继承下来。**
  - 当晚**没有**重跑 `probe_smtp.py`（凭据是二元的，第 100 次探针与第 1 次探针信息量相同）⇒ 直接进「runbook dispatch」模式。
  - 但要把两处凭据源的**一致性**结论写进报告（`config.yaml` 的 `mail.smtp_pass` 与 `~/.hermes/.env` 的
    `QQ_EMAIL_AUTH_CODE` 是**同一串死码** ⇒ 只更新一处无用，必须两处一起改），
    并给出**一次轮换可恢复多少脚本**的爆炸半径（10 个共用该授权码的脚本）。
  - ⇒ 慢性故障夜的报告价值不在「今天又失败了」，而在**「这条修复动作用户一分钟就能永久解决 106 个夜晚的问题」**。
    报告写成 runbook 条目，不写成被动错误消息。
- **⚠️ 2026-12-08 实测：README 追加要放在「内容审计之前」，且追加后必须核验标题数只 +1。**
  - 当晚顺序：① 一条命令取齐四个信号（syslog 当日行数=1 + outbox 产物 + 脚本日志尾部含 message_id + 飞书回查）
    → 确认 classic cron 恰好触发 1 次 ⇒ **本会话 0 次执行许可**（Case R）
    ② **立刻追加 README**（`## YYYY-MM-DD（持续中 — 第N天）` + 当天 `### ` 子段落写内容修复）
    → 核验 `grep -c "^## "` 从 62 → 63，**同一天不新增第二个 `## ` 标题**
    ③ 才跑 audit/lint/FP/scan/跨夜碰撞 与人工通读
    ④ 改源码（不重跑生产）→ 隔离 harness 双向断言 → 核验生产状态零污染
    ⑤ 剪 outbox（14 天保留；⚠️ **普通产物日期在索引 0（`${f%.html}:0:8`）、PENDING/STANDBY 在索引 8（`${f:8:8}`）—— 两个口径不能混用**）
  - 理由：内容审计最耗工具调用额度，**持久化日志是唯一不可再生的产物**。当晚会话最后一步撞上
    「maximum number of tool-calling iterations」⇒ README 与 outbox 修剪必须提前到内容审计之前。
- **⚠️ 2026-12-10 实测：慢性故障夜跑到第 100+ 天时，报告要写成「一分钟永久解决 N 个夜晚」而不是「第 N 天又失败」。**
  - 当晚是**连续第 108 天**同一形态（EHLO 成功 250 / AUTH 返回 **535 Login fail**）。
    `probe_smtp.py` 仍然跑了（因为要给出「当前状态确认」而非「猜测」），
    但**报告的价值不在「今天又失败了」，而在「这条修复动作用户一分钟就能永久解决 108 个夜晚的问题」**。
  - **🔴 两处凭据源是同一串死码 ⇒ 换一处无用**：`config.yaml` 的 `mail.smtp_pass` 与
    `~/.hermes/.env` 的 `QQ_EMAIL_AUTH_CODE` **是同一个授权码** ⇒ 一次吊销两处同时死。
    报告里必须写明「**同步更新两处**」，否则用户只改 YAML 后发现没用，会以为脚本坏了。
    **爆炸半径也要给**：**10 个脚本共用该授权码** ⇒ 一次轮换恢复 10 条内容线。
  - **⚠️ 投递不可回退 ⇒ 「已修好」≠「用户读到了修好的」**：当晚在**已投递之后**才发现 6 处读者可见
    内容硬伤并修好了源码，但那份稿子已经发出去了 ⇒ 报告必须显式写
    **「今晚送达的那份仍是修复前版本；修复从<方向>下次被 LRU 抽到时生效（长文池 10 条 ÷ 1 条/晚 ⇒ 约 N 夜后，即 <日期> 前后）」**，
    并且**不补发**（补发 = 重复投递第二份内容）。
    ⇒ 慢性故障夜尤其要注意这条：故障夜往往「反正邮件没发出去」，
    **但备用通道（飞书附件）是通的** ⇒ 读者**照样读到了**那篇有硬伤的稿子。
  - **✅ 验证「本会话 0 次执行许可」要三个信号一起看**（当晚实测全部成立）：
    当日产物数 = 1 + 两个 history 文件 mtime 均停在 `20:30:01` + syslog 当日触发数 = 1
    ⇒ 确认 classic cron 恰好触发 1 次、本会话未重跑（Case R 合规）。
- **⚠️ Case W 修剪配方里普通产物与链接类文件的**日期偏移不是同一个口径**（踩坑自检）。**
  - `20261117_2030_亲戚恩怨.html` 的日期在**索引 0** ⇒ `${f%.html}:0:8`；
    `PENDING_20261207.html` / `STANDBY_20261207.txt` 的日期在**索引 8** ⇒ `${f:8:8}`（两个前缀都是 7 字符）。
  - **若对普通 HTML 误用 `${f:8:8}`**，切出来是 `_2030_亲` —— 字典序小于任何 `2026…` ⇒ **每份都会被误删**。
  - 旧配方只给了「`${f:8:8}`」一个口径，是**普通 HTML 的日期在索引 0**，而 PENDING/STANDBY 在索引 8。
  - **执行前必做切片自检**：`echo "${f:8:8}"` 必须打印**裸 8 位日期**（如 `20261207`）；若打印出 `_2030_亲` 之类，说明口径错了。
    普通 HTML 用：`n="${f%.html}"; echo "${n:0:8}"`。
  - 修剪后必查：`HTML/PENDING/STANDBY` 三个计数 + `find -xtype l` 断链清理 + 今日 `PENDING_$(date +%Y%m%d).html`/`STANDBY_$(date +%Y%m%d).txt` 完好。
- `productivity/content-platforms/references/hook-attribution-and-scene-binding-chains.md` — **缺陷族六十七~七十「署名链 / 空间绑定链 / 修法自身引入的三类回归」**（2026-12-21 实测，五连 exit 0 + 跨夜碰撞 0/60 + 飞书附件已 API 回查送达，仍靠人工通读 + 字段级扫描抓到 **6 处读者可见硬伤** + **3 处自查发现的修法回归**）：① **署名链**（hook 写「读者@钱阿姨投稿」但正文从没出现过「钱阿姨」⇒ 读者读完找不到这个人；**三重覆盖为零**：`HOOK_PROMISE` 只认引号词+阿拉伯数字 / `ORPHAN_CHARACTER` 只查扩写段 / 人名正则要求「姓+称谓」）② **空间绑定链**（story_b 首句「同小区的顾大爷」⇒ 读者把 story_a 的邻居当成同一人 ⇒ **双故事论证法前提塌掉**；**根因 = 现有撞名规则查「人物」不查「两个故事是否被写进同一空间」**）③ **🔴 修法自身引入的三类回归**（**字符损坏**（新句混入 U+FFFD ⇒ 所有检查器都不报 ⇒ 落盘前断言 `'\ufffd' not in txt`）、**跨条目撞名**（新配角撞另一方向主角 ⇒ 新引入的名字是检测器盲区 ⇒ 起名用「职业+身份」）、**新句复读**）⇒ **通用教训：修完之后必须再核一遍「你刚引入的东西」**
- `scripts/send_email_with_outbox.py` — **可直接 import 的发送封装**（`send_email_with_outbox`）：给裸 `smtplib.SMTP_SSL().login().sendmail()` 补上「瞬时故障重试一次（3s backoff）+ 最终失败落盘 outbox 并把绝对路径写进错误串」两段逻辑。cron 脚本里 `from send_email_with_outbox import send_email_with_outbox as send_email` 即可，行为与本技能 §6 的模板一致（2026-08-25 第三次 QQ 授权码失效后写的）
- `scripts/resend_outbox_html.py` — 授权码修复后补发 outbox 里的历史 HTML
- `scripts/probe_smtp.py` — SMTP 凭据探针（465-SSL + 587-STARTTLS，判别 535 / silent-reject / connect 失败三种形态）
- `productivity/content-platforms/scripts/verify_cross_night_collisions.py` — **跨夜同故事碰撞验证器**：检测内容 cron 的「长文 ↔ 微头条」两池跨夜撞同一故事。**支持 `--before-script` 反向对照**（用旧脚本备份跑「修复前」配置，证明改动真的带来了行为变化，而不只跑「现在 0 次」）。全程只读生产 history，零污染
- `references/pitfalls-compression-archive.md` — **Pitfalls 完整案例叙事归档**：SKILL.md 里被压缩下沉的 20 条长案例的逐字原文（按 `§标签` 索引）。SKILL.md 正文只留可执行规则 —— 两者配合读
- `references/smtp-credential-failure-case-study.md` — full SMTP transcripts
- `references/case-m-last-status-masking.md` — `last_status=ok` masking
- `references/feishu-stale-thread-id-delivery-failure.md` — stale `omt_` thread_id
- `references/outage-readme-template.md` — README entry template. **🔴 2026-11-30 实测补充：「本会话改动」段只写已落盘的，未落盘的必须标「⏳ 待落盘」** —— 写「已改动」会让下一夜以为缺陷已修而静默复发；写盘后必须 grep 回读计数确认，**不要相信脚本的 print 输出**
- `references/readme-append-truncation-disaster.md` — **2026-11-16 事故：「读-改-写」追加 README 把 822 行截成 513 行、14 段历史消失**。含 `read_file` 500 行静默截断的机制、`cat >>` / `open('a')` 的正确写法、**从 `~/.hermes/state.db` 的 `messages.tool_calls` 逐段还原**的完整代码（三个坑：JSON 转义层 / 按工具类型取值 / 同夜多候选去重）、以及三道追加后核验。⚠️ 只增不减的日志文件（outbox README / `topic_history.json` / `jobs.json`）**只追加，绝不读改写**
- `references/qq-smtp-rate-limit-pitfall.md` — rate-limit variant
- `references/script-not-found-case-study.md` — **path-resolution case study（2026-11-18 修订：原「绝对路径」修法已失效，软链接会被 resolve() 守卫拦截且会分裂状态文件；唯一可行解是 wrapper 文件）**
- `scripts/verify_cron_scripts.py` — **一键验证 no_agent job 的脚本真的能跑**：驱动调度器自己的 `_run_job_script()`（复刻 resolve → 目录守卫 → 存在性 → 解释器 → cwd → env 全链路），并把「SMTP/凭据等下游失败」与「路径本身失败」分开判定（前者记为 `PASS_PATH`）。**`ls` 只能证明文件在，不能证明调度器跑得动 —— 验证必须用它**。用法：`python3 verify_cron_scripts.py [--json]`
- `templates/cron_wrapper_python.py.tmpl` / `templates/cron_wrapper_shell.sh.tmpl` — **wrapper 模板**：复制到 `~/.hermes/scripts/<rel_dir>/<name>.py|.sh` 并替换 `__NAME__` / `__REAL_PATH__` 占位符。改脚本路径时直接复制模板，不要手敲
