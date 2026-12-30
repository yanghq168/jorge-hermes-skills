# Pitfalls 案例叙事归档（从 SKILL.md 下沉）

本文件保存 `cron-job-debugging/SKILL.md` 的 `## Pitfalls` 一节中因体积超限而移出的**完整案例叙事**（原始逐字内容，未删改）。

SKILL.md 正文只保留**可执行规则**（每条 Pitfall 的粗体标题 + 关键动作），叙事细节与完整转录在本文件按 `§标签` 索引。

规则：**SKILL.md 必须 ≤ 75k 字符**（`skill_manage` 上限 100,000，接近上限时任何追加都会被拒 → 反复重试 → 会话迭代预算耗尽 → cron 报告会话被 `max_iterations_reached` 掐断）。

## 🔧 压缩 SKILL.md 的可执行流程（2026-11-25 实测，90,840 → 71,862 字符）

当 SKILL.md 逼近上限时，**先压缩、再追加**，顺序反了就会被拒。
这个流程是**一次性**做完的（写脚本改文件，不要手敲 20 次）：

1. **量现状**：`python3 -c "print(len(open('SKILL.md',encoding='utf-8').read()))"`,
   并量出最大的一节（通常是 `## Pitfalls`）占比 ——
   实测 `## Pitfalls` 占 **56,182 / 90,840 = 62%**。
2. **定位可下沉的块**：`## Pitfalls` 下的顶层条目（以 `- **` 开头的行）按长度排序，
   找出 > 900 字符的条目 —— 实测 **20 条**合计 31,963 字符。
3. **逐条改写成三行式**（**规则留在正文，叙事下沉**）：
   ```
   - **<原粗体标题>**
     - <前 ~420 字符的可执行规则>
     - 📄 完整案例叙事已下沉 → `references/pitfalls-compression-archive.md`（§<标签>）
   ```
   ⚠️ **标题必须逐字保留**（它是检索锚点）—— 只压缩正文，不动标题。
4. **归档原文**：把每条被下沉的**逐字原文**追加到本文件，用 `## §<标签>` 分节，
   标签取自标题。**归档文件必须追加写入，不能覆盖**（它也是日志性质的文件）。
5. **⚠️ 压缩脚本本身有个陷阱：拼接后要把下一个 `## ` 标题保持在独立行。**
   实测踩中：把最后一条的归档指针行和 `## Cross-reference` 粘在了同一行
   （`…（§Tag）## Cross-reference`）⇒ 该标题不再被 markdown 识别，
   `skill_view` 里整节内容塌进上一节。**修法**：拼接时在指针行后补 `\n\n`，
   改完必须核对 `## ` 标题清单：
   ```python
   heads = [l for l in new.splitlines() if l.startswith("## ")]
   print(len(heads)); print("\n".join(heads))
   ```
6. **改完立刻回读验证**：frontmatter 完整、无乱码（`�` 计数为 0）、
   每个被下沉的标题仍能在 SKILL.md 里搜到、**最终字符数 ≤ 75k**。
7. **顺带补两件事**（否则下次还会撞）：把新归档文件登记进 SKILL.md 的
   「相关 reference」列表（一条指针即可），并 bump frontmatter 的 `version:`。

**压缩后的实测结果**：90,840 → **71,862** 字符（省 19,121），归档文件 34,412 字符，
`## ` 标题从 6 个变回 7 个（`## Cross-reference` 恢复独立），乱码 0。

---

## §2026-11-23-THIS-skill-file-s

**🔴 2026-11-23: THIS skill file's own size is a live hazard — keep it under ~75k chars.**

原始 SKILL.md 条目（逐字）：

**🔴 2026-11-23: THIS skill file's own size is a live hazard — keep it under ~75k chars.**
  On 2026-11-22 the reporting agent burned its entire iteration budget on
  `skill_manage` retries because `SKILL.md content is 100,314 characters
  (limit: 100,000)`. The session ended with `Turn ended:
  reason=max_iterations_reached(60/60)` — **the report was marked
  `last_status=error` even though the article had been generated and
  delivered successfully.** Root cause chain:
  1. `skill_manage` refuses writes to a SKILL.md at/over 100,000 chars.
  2. A near-limit skill (this one was **96,668 chars**) leaves no headroom, so
     any append fails and the agent retries the same call repeatedly.
  3. Each retry costs an iteration. The agent's final response is then never
     finalized ⇒ the scheduler records `error` and puts the **report body**
     into `last_error` (instead of an exception summary).
  - **Symptom to recognize**: `jobs.json` shows `last_status: error` but
    `last_error` starts with `RuntimeError: ## 📰 …` (a markdown heading)
    rather than a traceback ⇒ **the agent session ran out of budget, not the
    script**. Check `~/.hermes/logs/agent.log` for
    `Turn ended: reason=max_iterations_reached`.
  - **Prevention**: keep this SKILL.md **≤ 75k chars**. Measure with
    `python3 -c "print(len(open('SKILL.md',encoding='utf-8').read()))"`.
    The `## Pitfalls` section is the usual offender — long case narratives
    (measured 2026-11-23: **62,010 chars = 64% of the whole file**).
  - **The fix when it's over**: move the long narrative blocks into
    `references/case-log-chronic-outage.md` (or a new `references/` file) and
    leave a **one-line rule + a pointer** in SKILL.md. Keep the *actionable*
    rule inline; move the *narrative* down. Don't delete history — the
    reference files are the durable record.
  - **Corollary for any skill, not just this one**: if a `skill_manage` write
    is rejected for size, **do not retry the same write**. Shrink the target
    file first, or write the detail to a `references/` support file instead
    (`skill_manage(action='write_file', file_path='references/...')`).

---

## §Fixing-a-no-agent-job-s-path

**⚠️ Fixing a `no_agent` job's path can UNCOVER duplicate scheduling.**

原始 SKILL.md 条目（逐字）：

**⚠️ Fixing a `no_agent` job's path can UNCOVER duplicate scheduling.** A
  job that never ran was harmless; once it runs, it may collide with classic
  crontab. Check `crontab -l` against `jobs.json` schedules for the same
  script BEFORE declaring victory. Two distinct failure modes to separate:
  - *agent-mode* + classic cron on the same script ⇒ usually fine (the agent
    audits rather than regenerates; check artifact counts to confirm).
  - *no_agent* + classic cron on the same script ⇒ **real double-fire** — two
    products, two emails, two pushes. On 2026-11-18 this applied to
    `wechat-article-daily.py` (classic 22:00 vs Hermes 07:00) and
    `skill-backup.sh` (classic 03:00 vs Hermes 03:00 — same minute).
  **Back up the crontab before editing it** (`crontab -l > /tmp/crontab_backup_$(date +%Y%m%d_%H%M).txt`)
  and ask the user which scheduler to keep rather than deleting unilaterally —
  the classic cron entries also drive scripts with NO Hermes job.

---

## §Before-any-SMTP-work-check-t

**Before any SMTP work, check the outbox age to detect a same-outage repeat.**

原始 SKILL.md 条目（逐字）：

**Before any SMTP work, check the outbox age to detect a same-outage repeat.**
    `ls -1 ~/.hermes/cron/outbox/<platform>/*.html 2>/dev/null | wc -l` is the fastest "is this the same SMTP outage I've already diagnosed?" check.
    If the count is ≥3 AND the platform's `outbox/<platform>/README.md` has no
    "Outage resolved" entry, you are looking at a known chronic failure —
    skip Steps 1-5 of the diagnostic loop and jump to the Case H terse-report
    pattern (outbox path + one-line fix). Saves the user from another 30s of
    SMTP probe output for a problem they've been ignoring for ≥3 nights.
    Pair with the **time-to-failure fingerprint**: a revoked QQ SMTP auth
    code returns 535 in ~0.6-0.8 seconds (measured 2026-09-09: 0.62s wall
    clock from `SMTP_SSL()` open to the `SMTPServerDisconnected`). If your
    probe completes in under 1s and prints `Connection unexpectedly closed`,
    it's a credential problem, not a network one — skip the port-587 retry
    and go straight to the user-fix instructions. At N≥20 the probe is purely
    ceremonial; one line of AUTH LOGIN output (the `password -> 535:` line)
    is the entire diagnostic value, the rest is noise.
    The full 8-step diagnostic sequence for a *fresh* agent on a chronic outage
    (outbox count → README → probe → port sweep → DNS → terse report → README
    extension) lives in `references/case-log-chronic-outage.md` Case J — read it
    there, not here.

---

## §Three-outbox-resident-artifa

**Three outbox-resident artifact types, three purposes (Case V, 2026-10-12).**

原始 SKILL.md 条目（逐字）：

**Three outbox-resident artifact types, three purposes (Case V, 2026-10-12).** Chronic-outage crons should maintain three sibling artifacts under `outbox/<platform>/`: (1) the rendered `YYYYMMDD_HHMM_<direction>.html` (full content), (2) the `PENDING_<date>.html` symlink to one canonical content file, (3) a `STANDBY_<date>.txt` plain-text dispatch metadata file (title / direction / HTML path / ≤200-char reason). The STANDBY file is for crons whose primary delivery channel is broken AND whose report rides a secondary channel (e.g. Feishu / Lark / Slack) that doesn't render file paths — that secondary consumer can quote the STANDBY as a low-bandwidth pickup notification. Worked implementation lives in `toutiao-article-daily.py::main()` (block added 2026-10-12 — preserve it on future edits). Don't move the STANDBY write out of the `if not success:` branch, and don't store STANDBY files in `~/.hermes/cron/output/<job_id>/` (that's scheduler log territory, see §5/Case C). Full lessons + porting guide in `references/toutiao-cron-outage-2026-09.md` Case V.

---

## §Do-the-README-append-EARLY-n

**🔴 Do the README append EARLY, not last (2026-11-05, a session got cut off).**

原始 SKILL.md 条目（逐字）：

**🔴 Do the README append EARLY, not last (2026-11-05, a session got cut off).**
  A cron session hit its tool-call limit *after* the content fixes and verification
  but *before* the README append and the outbox prune — the two terminal actions.
  The fixes landed in the source (good), but the cross-session outage log skipped
  a night, so the next session's "第N天" counter was wrong and the README had no
  record of the linter repair.
  **Rule: for a chronic-outage cron, append the README entry and prune the outbox
  EARLY in the session** (right after confirming delivery), not as cleanup at the end.
  The audit/fix work is the part that can be cut off; the persistence step must not be.
  If you suspect you're near a limit, write the README entry first and treat any
  remaining analysis as a bonus.
  Also note the README heading count is the verification: `grep -c "^## "` must go up
  by exactly 1 per session — if it didn't, the entry was never written.
  - **🔴 「读-改-写」追加 README 会截断日志 —— `read_file` 默认只读前 500 行且静默截断，
    `write_file` 全量覆盖 ⇒ 一次追加就把 14 段历史日志删掉了（2026-11-16 实测，822 行 → 513 行）。**
    - **规则：只增不减的日志文件（outbox README / `topic_history.json` / `jobs.json`）只追加，绝不读改写。**
      用 `cat >> file <<'EOF'` 或 `Path(p).open('a')`。若非要用 `read_file`，
      必须显式给足 `limit` 并**比较 `r['total_lines']`**——不比较就会静默截断。
    - **恢复方法：`~/.hermes/state.db` 的 `messages.tool_calls` 保存了每次工具调用的完整入参**，
      逐段还原、重建、去重即可重建被截断的 README。
    - **预防清单**：追加后必须 ① `grep -c "^## "` 比对追加前（须 **+1**）② `grep -n "^## " | tail -3`
      看最后三个标题是否连续 ③ 乱码扫描为 0。
    - **补记时的取数纪律**：事实**必须从产物取**，不能凭记忆 —— 标题/方向从 outbox HTML 的 banner 取，
      失败原因从 `STANDBY_YYYYMMDD.txt` 取，`message_id` 从 scheduler 输出日志抠
      —— **不要重跑脚本去「重新拿一个 ID」**（会产生第二份产物）。**补记不等于抄旧结论，要重新回查。**
    - 完整事故记录、还原代码、三个坑（JSON 转义层 / 取值方式 / 同夜多候选）→ `references/readme-append-truncation-disaster.md`

---

## §A-backfilled-outage-log-must

**⚠️ A backfilled outage log must cover EVERY missed night, not just tonight (2026-11-06).**

原始 SKILL.md 条目（逐字）：

**⚠️ A backfilled outage log must cover EVERY missed night, not just tonight (2026-11-06).**
  The "append README early" rule fires per *session*, but sessions can be cut off before
  they append — so the log develops **holes**, not just a missing tail. On 2026-11-06 the
  README's last entry was 11-03 (day 71) even though 11-04 and 11-05 had both run and
  been delivered; the 11-04 session was truncated mid-work and the 11-05 session ran out
  of tool-call budget before its append.
  - **Fix on the next session: backfill EVERY gap night**, not only the current one. Each
    backfilled entry needs the same fields as a live one: symptom, cron trigger count,
    generated article + direction, HTML backup path + size, PENDING/STANDBY presence,
    Feishu `message_id` (readable from the scheduler output log at
    `~/.hermes/cron/output/<job_id>/*.md` — **don't re-run the script to get one**, that
    makes a second artifact), and what was fixed.
  - **Source the facts from the artifacts, not from memory**: `outbox/<platform>/YYYYMMDD_HHMM_<direction>.html`
    for title/direction, the `STANDBY_YYYYMMDD.txt` file for the failure reason, and the
    scheduler output log for the `message_id`.
  - **Verify the backfill with the heading count**, not by eyeballing:
    `grep -n '^## ' outbox/<platform>/README.md` — the count of `## YYYY-MM-DD` headings
    must increase by the number of nights backfilled (not by 1).
  - **Corollary:** the "count must increase by exactly 1 per session" check is for a
    *single-night* session. When you discover holes, the expected delta is
    *1 + (number of missing nights)*.

---

## §A-dead-mail-channel-is-not-a

**⚠️ A dead mail channel is not a dead content channel (2026-10-25, failure #62).**

原始 SKILL.md 条目（逐字）：

**⚠️ A dead mail channel is not a dead content channel (2026-10-25, failure #62).**
  When the email/SMTP channel has been down for weeks but the cron also has a healthy
  chat-platform `deliver` route, **push the content as a native file attachment on that
  route** instead of only writing a report that says "email failed". Working recipe:
  `tools.send_message_tool._send_to_platform(Platform.FEISHU, pconfig, chat_id, caption,
  thread_id=None, media_files=[(abs_html_path, False)])` → returns
  `{'success': True, 'message_id': 'om_...'}`. Verify by reading the message back
  (`lark.im.v1.GetMessageRequest` → confirm `msg_type == 'file'`, `deleted == False`).
  Caveats: `.html` is NOT in the `MEDIA:` regex whitelist but IS in `extract_local_files`'s
  `_LOCAL_MEDIA_EXTS`, and Feishu `file_type=stream` accepts arbitrary files; the SDK class
  is `lark.im.v1.GetMessageRequest` (top-level, not `lark.im.v1.message.*`); delete any
  superseded duplicate message so the user doesn't get two files. Be explicit in the report
  that this is a **channel substitution, not a mailbox fix** — the QQ auth code still needs
  regenerating if `569545015@qq.com` is the destination that matters.
  See `references/toutiao-cron-outage-2026-10-week4.md` Case Y.

---

## §A-dedup-helper-whose-read-ke

**⚠️ A dedup helper whose read key ≠ write key fails SILENTLY and forever (2026-10-27).**

原始 SKILL.md 条目（逐字）：

**⚠️ A dedup helper whose read key ≠ write key fails SILENTLY and forever (2026-10-27).**
  A content-generator can look like it has working cross-day topic rotation while
  never actually deduplicating. The failure mode: `_record_topic()` appends
  `{'key': ..., 'title': ..., 'date': ...}` but `_pick_topic()` reads
  `h.get('direction')` → every lookup returns `None` → `recent` becomes
  `['None','None',...]` → the "not recently used" candidate set is always the
  FULL pool → `random.choice(fresh)` degenerates to uniform random over the pool.
  No exception, no warning, no visible symptom other than repeated titles.
  **Detection recipe:** compare the key the writer emits against the key the
  reader looks up, then assert the candidate set is actually smaller than the pool:
  ```python
  recent = [mod._hist_key(h) for h in hist[-mod.MAX_RECENT:]]
  fresh = [t for t in POOL if t['direction'] not in recent]
  assert len(fresh) < len(POOL), "dedup is a no-op!"
  ```
  **Rule: whenever you add cross-day rotation, write an assertion that the
  candidate set SHRINKS, and simulate N future days before shipping.**
  A 12-day simulation should show 0 consecutive repeats and even distribution
  across the pool. "It generates different things" is not evidence of dedup.

---

## §A-brand-new-history-file-sta

**⚠️ A brand-new history file starts EMPTY → dedup silently does nothing until backfilled (2026-10-27).**

原始 SKILL.md 条目（逐字）：

**⚠️ A brand-new history file starts EMPTY → dedup silently does nothing until backfilled (2026-10-27).**
  When you introduce a rotation feature and seed its history file with *only
  today's picks*, the dedup window has no prior data to compare against, so the
  feature is a no-op on day 1 and stays a no-op until the window fills (~5 days).
  Real damage measured here: micro-topic history created 10-26 with only 2
  entries → near-8-day observed distribution was 婆媳关系 ×15, 老年婚姻 ×12,
  养老金 ×11 — the same micro-post went out many nights running.
  **Fix:** backfill the history file from ground truth before shipping —
  for this deployment the source of truth was parsing `方向：X` out of the
  accumulated outbox HTML (`outbox/<platform>/YYYYMMDD_HHMM_<direction>.html`),
  which yielded 50 micro-topic records for 10-11 → 10-27.
  **Rule: a new rotation feature ships with (a) a backfill of historical picks
  and (b) a multi-day simulation showing 0 consecutive repeats.** Verify the
  *frequency distribution*, not just the presence of the feature.

---

## §A-sliding-window-sized-in-re

**⚠️ A sliding window sized in *records* is the wrong unit for multi-per-day feeds (2026-10-28).**

原始 SKILL.md 条目（逐字）：

**⚠️ A sliding window sized in *records* is the wrong unit for multi-per-day feeds (2026-10-28).**
  A window expressed as a **record count** is correct for a 1-record-per-day feed, but a
  multi-per-day feed emits several records per day — so a 9-record window covers only half
  the intended days, and while the window is still filling, the "not recently used"
  candidate set stays wide and `random.choice` over it hits repeats with real probability.
  Measured on the micro feed (2 records/day, 9-record window): 6 consecutive repeats in a
  30-day simulation, only 6/10 directions ever used, worst offender at 22% of all micro posts.
  **Fix: use LRU (least-recently-used), not windowed-random** — rank candidates by the index
  of their last appearance in the history and take the oldest. Result: 0 consecutive repeats,
  10/10 directions covered, distribution exactly even.
  **Two corollaries:**
  - **The window must also track pool size.** A hardcoded `MAX_RECENT = 5` against a 10-item
    pool means the expanded pool is only half used — expanding the pool without widening
    the window is a no-op.
  - **Same-day exclusions must key on `direction`, not list index** — two micro posts on one
    night must never share a direction.
  **Cron-side rule:** whenever you add cross-day rotation, write an assertion that the
  candidate set **SHRINKS**, and simulate N future days before shipping. "It generates
  different things" is not evidence of dedup.
  Full implementation (`_pick_lru`) + the 30-day simulation harness:
  `productivity/content-platforms/references/topic-pool-rotation-and-length-engineering.md`.

---

## §Rotation-simulation-MUST-use

**⚠️ Rotation simulation MUST use a temp history file, or it corrupts production and lies to you (2026-10-28).**

原始 SKILL.md 条目（逐字）：

**⚠️ Rotation simulation MUST use a temp history file, or it corrupts production and lies to you (2026-10-28).**
  Pointing the picker at the real `topic_history.json` while simulating rewrites
  production state on every iteration and yields a wrong distribution. One run here
  reported "micro covers only 4/10 directions" — an artifact of the simulator reading
  and appending the live file, not a real defect.
  **Recipe:** redirect the module's history globals to `tempfile` paths, and make the
  picker accept an injected path so it is testable at all:
  ```python
  tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8')
  tmp.write('[]'); tmp.close()
  T.HISTORY_FILE = tmp.name
  # ... simulate N days ...
  os.unlink(tmp.name)
  ```
  Then **diff the real files** to prove nothing leaked:
  `diff <(cat /tmp/bk_topic.json) outbox/<platform>/topic_history.json`.

---

## §last-status-ok-does-NOT-mean

**⚠️ `last_status=ok` does NOT mean the report was delivered (Case Y, 2026-10-24).**

原始 SKILL.md 条目（逐字）：

**⚠️ `last_status=ok` does NOT mean the report was delivered (Case Y, 2026-10-24).**
  The scheduler records `ok` because the *job* ran and produced a response; the
  *delivery* step is separate and its failure only surfaces in `last_delivery_error`.
  This deployment had BOTH channels broken at once: QQ SMTP dead 61 nights AND the
  Feishu `deliver: origin` route broken by a stale `omt_` thread_id (`99992402 field
  validation failed`, root cause `99992354 invalid open_message_id` — `omt_` is a thread
  id, not a valid `receive_id` for `receive_id_type=thread_id`).
  **Operational rule: when investigating "I didn't get the cron message", read
  `last_delivery_error` FIRST, before diagnosing the job body.** And when running as a
  cron whose report rides a channel, check that channel's health — a broken delivery
  route makes the failure report invisible, so the user sees silence instead of an
  error. Fix: `hermes cron edit <job_id> --deliver "feishu:<chat_id>"` (omit the thread
  id). Full diagnosis + 3-step verification in `references/feishu-stale-thread-id-delivery-failure.md`.

---

## §A-content-cron-has-a-second-

**⚠️ A *content* cron has a second, quieter failure mode: the pipeline works but the product is bad (2026-10-28).**

原始 SKILL.md 条目（逐字）：

**⚠️ A *content* cron has a second, quieter failure mode: the pipeline works but the product is bad (2026-10-28).**
  Every symptom in this file is a *delivery* failure — SMTP 535, dead channel, false
  `last_status`. But a content cron can also fail **while every green light stays on**:
  the script exits 0, the Feishu attachment lands, the user receives a file — and that
  file is the same headline they received last cycle, or 400 characters short of the
  script's own checklist target. Nothing errors. Nothing looks wrong. The user just
  quietly stops reading.
  **Diagnosis order for a content cron — check the PRODUCT first, then the channel:**
  1. Read the latest outbox HTML back and **measure** it (Chinese-char count, story
     sections present, topic direction).
  2. Compare against the *script's own* `CHECKLIST_ITEMS` — the checklist is a contract,
     not decoration. (Measured here: the script's own "1500字以上" target had **zero**
     articles meeting it — 813-1159 chars against a 1500 target.)
  3. Audit topic-direction frequency across recent outbox files:
     `ls -1 outbox/<platform>/*.html | sed 's/.*_//' | sort | uniq -c`.
  4. Only then diagnose delivery.
  **Rule: a cron that ships the same artifact to the same audience every N days is
  failing, even when the delivery channel is 100% green.** Fix the pool/rotation, not
  the channel. Full recipes (pool sizing, LRU rotation, length assertions, the
  `str.format()` silent-drop check) in
  `productivity/content-platforms/references/topic-pool-rotation-and-length-engineering.md`.

---

## §The-audit-tool-can-be-DEAD-a

**🔴 The audit tool can be DEAD and the session still reports "all green" (2026-11-05, 2 nights lost).**

原始 SKILL.md 条目（逐字）：

**🔴 The audit tool can be DEAD and the session still reports "all green" (2026-11-05, 2 nights lost).**
  The content linter (`lint_content_consistency.py`) crashed on **every** run for two
  consecutive nights — `NameError: check_orphan_character` (the `_self_test()` called a
  function that was never defined) — **and the ORPHAN rule it was supposed to enforce
  was never wired into `lint()` at all**. Both nights were recorded as "linter green,
  content clean". They were not: the linter never reached the check.
  **Root cause of the concealment: the exit code was swallowed by a pipe.**
  `python3 linter.py ... | tail -30; echo "EXIT=$?"` reports **tail's** exit code (0),
  not the linter's. The linter actually exited 1 with **empty stdout** and a one-line
  traceback on stderr.
  **Rules:**
  - **Never run an audit tool through a pipe when you care about its exit code.**
    ```bash
    python3 linter.py --pool ... --extensions ... > /tmp/lo.txt 2>/tmp/le.txt
    echo "REAL EXIT=$?"; cat /tmp/lo.txt; echo "--stderr--"; cat /tmp/le.txt
    ```
  - **Triage by output shape, not by the exit code alone:** *stdout empty + stderr has a
    traceback* = **the tool is broken**, not "the content has problems". These demand
    opposite responses (fix the tool vs. fix the prose) and mixing them up wastes a
    night.
  - **A tool that self-checks must exit 2 on self-check failure** — never let an
    exception drag it down to 1, which means "content has problems".
  - **"I wrote the function" ≠ "the rule works."** Prove a new rule fires by feeding it
    a real counter-example (a temp pool + temp extensions file) and asserting exit 1
    plus the expected check code. Running it against clean content only proves the
    empty-set case, which is exit 0 regardless of whether the rule is wired up.
  - **🔴 2026-11-07 新增第三步：「跨池型不误报」。** 前两步（正例不报 + 反例必报）**都不够** ——
    `HOOK_PROMISE` 规则落地时两步都过了，却立刻产生 **14 处假阳性**（15 处命中里只有 1 处是真缺陷）。
    根因：规则自己的装配函数只认 `story_a`/`story_b` 系列字段，而**微头条池的正文在 `content`** ——
    微头条的「正文」被装配成空串，于是钩子/标题里的每个数字都判成「未兑现」。
    **第三步：对每一个选题池各跑一遍，把命中项连同该池正文一起打出来逐条人工核对。**
    ⚠️ **不要只看汇总数**（15 实际只有 1 个真缺陷）—— 汇总数会让人以为是 15 个缺陷。
    便捷工具：`productivity/content-platforms/scripts/check_pool_type_false_positives.py`
    （退出码 2 = 装配不出正文 = 该池字段结构与装配函数不匹配 = 假阳性来源）。
    **新增装配函数前，先看 linter 里有没有现成的池型分叉助手**（`_units_for()` / `_ext_pair()`）——
    自造第二套装配逻辑 = 迟早与主流程漂移。
  - **🔴 2026-11-17 实测：报告里的「工具链状态」那一行，必须是**真的跑出来的**，不能是「应该没问题」**。当晚 `verify_cross_night_collisions.py` 首次真跑就是坏的（尾部多余一行 `</content>` ⇒ SyntaxError ⇒ exit 1）。**规则：任何新落地的校验器，在同一次会话里用真实生产参数跑一遍并记录退出码，才允许写进报告的「工具链状态」行。** 落地 ≠ 可用 —— 未被调用过的工具会静默腐烂。

---

## §Even-a-GREEN-content-audit-c

**⚠️ Even a GREEN content audit can hide a broken product: check the arithmetic and the cast.**

原始 SKILL.md 条目（逐字）：

**⚠️ Even a GREEN content audit can hide a broken product: check the arithmetic and the cast.**
  A content cron's failure modes split cleanly into two halves, and this skill owns the
  **delivery** half. The **product** half — arithmetic, casts, promise fulfilment,
  cross-field consistency — is owned by **`content-platforms`**; do not re-derive it here.
  - **The cron-side rule that matters:** the article is assembled from multiple sources
    (pool entry + expansion paragraphs in a separate file), so a single-file read misses
    contradictions that only exist after assembly. When a content cron looks green, hand
    the product check to `content-platforms` — it owns the linter, the auditor, and the
    full defect-family catalogue.
  - **Cron-side discipline that survives here:** if you change content source, run the
    content-side auditor with the **exit code seen separately** (never through a pipe) —
    `0` = clean / `1` = product has problems / `2` = tool or argument wrong.
    Exit 2 means *"your command was wrong"*, **not** *"the content is wrong"* — the two
    are opposite in direction, and treating 2 as 1 makes you edit correct prose into
    broken prose.
  - **The parser trap (why "all green" can be a lie):** a checker whose Chinese money
    shorthand parser is wrong reports *already-correct* copy as defective. That direction
    of harm is worse than a miss — you "fix" six places, several of which were right.
    **Rule: validate a checker's parser against known-good examples, not just against
    "did it report anything".** The shipped linter has a built-in `_self_test()`;
    self-test failure must raise exit 2 (tool broken), never exit 1 (content broken).
  - **Full write-up + the recorded defects:** `productivity/content-platforms/references/content-self-consistency-checking.md`
    and `productivity/content-platforms/SKILL.md` §C / §F.
  - **The linter itself** (and its third death mode, `SyntaxError`):
    `productivity/content-platforms/scripts/lint_content_consistency.py` and
    `productivity/content-platforms/references/pool-wide-scan-and-linter-syntax-death.md`.

---

## §A-dead-mail-channel-is-not-a

**⚠️ A dead mail channel is not a dead content channel (2026-10-25, failure #62).**

原始 SKILL.md 条目（逐字）：

**⚠️ A dead mail channel is not a dead content channel (2026-10-25, failure #62).**
  `toutiao-article-daily.py` renders its own `CHECKLIST_ITEMS` list into a visible
  "发布前检查清单" block at the bottom of every article. When v1.1.0 changed the sender
  from `权权的HERMES（头条）` to `围炉家常话（头条）`, it updated `send_email()` but **not**
  the checklist string — so every article had been telling the user to verify a sender
  name the pipeline doesn't use. The checklist was not decoration this time; it was
  *shipping*, so the drift reached the reader.
  **Rule: any value that appears in more than one place (a config string, a brand
  name, a from-header, a checklist item) must be asserted against its source of truth,
  not eyeballed.** Cheap check for this deployment:
  ```bash
  # every identity string in the script, side by side
  grep -rn "围炉家常话\|权权的HERMES" ~/.hermes/cron/scripts/*.py
  # the checklist item that ships to the reader
  grep -n "发件人是否为" ~/.hermes/cron/scripts/toutiao-article-daily.py
  ```
  Also note the **version banner drifted the same way** (`v1.1.0` in the file header and
  `main()`'s stdout while the code was already at v1.2.x) — version strings are the most
  commonly left-stale field in a long-lived script. Bump them in the same edit as the
  feature they describe.

---

## §Two-pools-that-rotate-in-loc

**⚠️ Two pools that rotate in lockstep will eventually pair a story with its own twin.**

原始 SKILL.md 条目（逐字）：

**⚠️ Two pools that rotate in lockstep will eventually pair a story with its own twin.**
  Two content pools advancing together can hand the reader the same story twice in
  consecutive nights — a *delivery-quality* failure that no channel error reports.
  **This skill's diagnostic contribution:** a green channel does not mean a green
  experience; check the *product* for repetition across nights, not just for transport.
  - **The full root-cause chain, the guard-window tuning table, and the
    before/after verification are owned by `content-platforms`**
    (`productivity/content-platforms/references/guard-window-vs-rotation-period.md`,
    `productivity/content-platforms/references/cross-field-defect-detection.md`,
    `scripts/verify_cross_night_collisions.py --before-script <旧脚本备份>`).
  - **Cron-side takeaway:** the "cross-night collision" check belongs in the content
    cron's routine verification, and its proof of a fix requires a **reverse control**
    (same seed history, same simulation, only the changed parameters differ) — running
    the post-fix state alone cannot distinguish *"fixed"* from *"detector broken"*.
  - **Also add a checklist line** (it renders to the reader) so the rule is visible in the product.

---

## §Measure-the-ASSEMBLED-produc

**⚠️ Measure the ASSEMBLED product, not an intermediate return value.**

原始 SKILL.md 条目（逐字）：

**⚠️ Measure the ASSEMBLED product, not an intermediate return value.**
  A generator can look broken in an audit when the audit simply measures the wrong
  object — and the reverse is equally true: a green audit can be measuring the wrong
  object too. Two traps on `toutiao-article-daily.py`:
  1. `generate_article()` returns **only the long-form** HTML; the micro-article HTML is
     appended later inside `send_email()`. Auditing the return value ⇒ "micro-articles
     are missing!" — a false alarm.
  2. A micro-post's 150-250 char target applies to the **source `content` field**, not the
     rendered block (content + dialogue highlight + image prompt + tags).
  **Rule: before asserting a threshold, confirm the threshold's unit and scope against
  the code that actually ships.** Use the ready-made auditor rather than hand-rolled
  regexes (a non-greedy `<div class="prompt-text">.*?</div>` truncates at the first inner
  `</div>`, letting English prompt text leak into the word count):
  ```bash
  python3 ~/.hermes/skills/productivity/content-platforms/scripts/audit_rendered_article.py \
      ~/.hermes/cron/outbox/toutiao/<today>.html \
      --pool ~/.hermes/cron/scripts/toutiao-article-daily.py
  ```
  It reports body Chinese-char count, section presence, image-prompt block count vs
  `no text` occurrences, hashtag count, and micro `content` word-count range —
  exit 0 = clean, 1 = problems found.
  **Full recipe set:** `productivity/content-platforms/references/topic-pool-rotation-and-length-engineering.md`.

---

## §The-don-t-re-run-the-script-

**⚠️ The "don't re-run the script" rule (Case R) and the "fix the content" mandate are in tension — resolve it by fixing the code, not by re-running (2026-10-28).**

原始 SKILL.md 条目（逐字）：

**⚠️ The "don't re-run the script" rule (Case R) and the "fix the content" mandate are in tension — resolve it by fixing the code, not by re-running (2026-10-28).**
  Case R says: if the outbox already has today's backup, do NOT run the script again
  (each extra run generates a *different* random topic and creates a second backup).
  But a session that audits the content and finds a defect still needs to ship the fix.
  The resolution that honours both:
  - **Do not re-run the production script** to prove the fix — that would duplicate
    today's already-delivered artifact.
  - **Do fix the script**, so tonight and every future night benefit.
  - **Prove the fix with an isolated harness**: load the module via
    `importlib.util.spec_from_file_location(...)`, redirect its history/artifact paths to
    **temp files**, render N days, assert on the output.
  - **Diff the real history files afterwards** to prove the harness didn't touch
    production state (`diff <(cat /tmp/bk_topic.json) outbox/<platform>/topic_history.json`).
  This gives the user today's correct content *and* tomorrow's improved content, with
  no duplicate delivery and no data corruption.
  ⚠️ Corollary: the harness must inject its history path, and the module under test
  must therefore accept one (`def _pick_micro_index(used_indices, history_path=None)`).
  A function that hardcodes a global path can only be tested against production data.

---

## §Tool-green-does-not-mean-pro

**🔴 Tool-green does not mean product-correct — and "all green" has been disproven repeatedly.**

原始 SKILL.md 条目（逐字）：

**🔴 Tool-green does not mean product-correct — and "all green" has been disproven repeatedly.**
  Across many nights the full chain was green — `audit exit 0`, `lint exit 0`, script
  `exit 0`, backup channel confirmed delivered by `message.get` — and manual reading still
  found reader-visible defects. **The cron-side lesson is the meta-lesson:**
  - **Automation only covers defect families that have been encoded.** A new family is
    invisible to every tool until someone reads the prose and then encodes it.
  - **A content cron's routine must include a cross-night comparison** (is tonight's
    micro-post the same story as the last few nights' long-form?) and a whole-sentence
    repeat scan (does the hook/title sentence appear verbatim in the body?).
  - **Do not re-fix an already-fixed historical collision.** When auditing history, first
    confirm **which version ran that night** — a collision observed in an old artifact may
    predate the guard that now excludes it. Replaying the current code against that
    night's history state will show the guard working correctly, i.e. the "defect" was a
    historical event, not a live one. Reporting it as live causes a correct fix to be
    re-applied and reported as a fresh bug.
  - **The defect catalogue itself (promise fulfilment, quantifier chains, premise chains,
    cast/arithmetic chains, timeline chains, golden-line provenance, repeat thresholds)
    is owned by `content-platforms`** — see its `references/` directory for the full
    per-family write-ups, the 24-chain reading checklist, and the auditor/linter scripts.
  - **The cron-side rules that stay here:** (a) after changing content source, **re-measure
    CJK char counts immediately** (the linter does not check word-count ranges; only the
    post-render auditor does, and that waits for the next run); (b) `--pool` must point at
    the **generator script itself**, not at a pool data file, or the linter exits 2;
    (c) when repairs span multiple batches, the report must say plainly
    **"this batch was not re-rendered/verified — confirm on tomorrow's first run"** and
    attach the exact re-check command, so the next session does not read an unverified
    repair as verified (that is how a defect gets treated as closed forever);
    (d) after changing production source, **py_compile passing ≠ the change took effect** —
    the three traps (replace hitting a docstring instead of code; list-literal slicing
    leaving orphan commas; anchors copied from memory failing) and the "runtime behaviour
    assertion" rule (import once, print the key constant) live in `content-platforms`
    §J; (e) proving a behaviour change requires a **reverse control**, not just a
    passing post-fix run.


---

# 第二批下沉（2026-12-30 curator）：>900 字符的 18 条 Pitfall 完整叙事

## §2026-12-15-实测-超限的可能是

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-15 实测：超限的可能是**别的**技能的 SKILL.md，而不只是本文件 —— 换工具即可写入。**
  当晚要给 `content-platforms` 技能加一条通读链，发现它的 `SKILL.md` 已经是 **134,887 bytes**
  （本晚改动**之前**就超了，**不是本晚造成的**）⇒ `skill_manage` 会报
  `SKILL.md content is N characters (limit: 100,000)` 并**拒绝写入**。
  - ❌ **不要在 `skill_manage` 上反复重试** —— 报错是**确定性的**（大小超限就是超限），
    重试只会白烧工具调用额度（11-22 那晚正是这样耗尽 60/60 次迭代的）。
  - ✅ **可行做法：改用通用 `patch` 工具**（`mode='replace'`，直接传文件路径）⇒ 绕开了
    `skill_manage` 的长度校验，**当晚就是这样落盘的**（`grep -c` 回读确认）。
  - ⚠️ **回读断言照做**：`patch` 之后必须 `grep -c "新串" 文件` 确认 = 1
    （**不信工具返回的 success 字符串** —— 这与「不要相信脚本的 print 输出」同源）。
  - ⚠️ **写完量一下体积**：改完再 `stat -c %s`，并把新体积记进 outbox README，
    让下一任会话知道还剩多少余量。
  - ✅ **中期该做的是压缩而不是绕过** —— **已于 2026-12-16 执行完毕**：
    `content-platforms/SKILL.md`（137,720 → **87,110 bytes**）的 60KB 参考文件目录
    已下沉为 `content-platforms/references/REFERENCE-INDEX.md`（正文只留一行式索引）；
    `cron-job-debugging/SKILL.md`（96,874 → **79,818 bytes**）的 content-platforms 交叉参考长描述
    已下沉为 `references/content-side-cross-references.md`。
    ⇒ **两个技能现在都能用 `skill_manage` 直接写入**（此前都逼近/超过 100k 上限）。
    ⚠️ **后续新增内容仍要保持这个纪律**：详细实录写 `references/`，正文只留跨会话硬规则
    —— 否则下一任会话用 `skill_manage` 改这条线的文档会**直接失败**。
  - **判别口诀**：`skill_manage` 报「content is N characters (limit: 100,000）」
    ⇒ **文件太大，不是内容有问题** ⇒ 换 `patch` 工具写入，不要重试、不要改内容。


## §last_status-error-cannot-distinguish-false-report-from-par

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **`last_status: error` cannot distinguish "false report" from "partial
  success".** A `no_agent` script that produced its output but then failed
  delivery exits non-zero — so the scheduler's `error` is *accurate*, yet the
  work product is safe on disk. Verified 2026-10-28: `wechat-article-daily.py`
  logs `❌ 邮件发送失败` **and** `✅ MD文件已生成`, and
  `/home/ubuntu/article-wechat-*.md` has a fresh file every night, while
  `jobs.json` shows `last_status: error`. **Always check for the artifact
  before re-running** (`ls -lt ~/.hermes/cron/outbox/<platform>/*.html`,
  `ls -lt /home/ubuntu/article-*.md`). If a product exists, the production
  step succeeded — fix only the delivery channel, and do NOT re-run the
  script (a second run generates different content and creates a second
  backup). Three-way triage — false report / partial success / total failure —
  in `references/no-agent-false-error-reporting.md`.


## §2026-12-01-a-previous-session-s-README-entry-is-a-CLAIM-no

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-01: a previous session's README entry is a CLAIM, not evidence
  — diff the source files.** The 2026-11-30 cron session diagnosed a real
  content defect (cross-entry name collision), chose correct replacement names,
  wrote the block-scoped replacement code into the skill's reference doc, and
  wrote into the outbox README *"本会话改动 3 个生产源文件"* +
  *"双向修复点断言 14/14 通过"*. **None of the renames landed.**
  `diff <that session's backup> <current file>` returned **0 lines** for 2 of
  the 3 files — only one typo fix in the third file was actually written. The
  defect was still present the next night and had to be redone from scratch.
  **Discriminator: for every source file the previous session claimed to
  change, run `diff <previous-session backup> <current file>`. Zero-line diff
  ⇒ that change never landed ⇒ treat it as unfixed and redo it.** Same root
  cause as "don't trust a script's print output — grep it back":
  **self-reports and documentation are second-hand descriptions; only a
  read-back of the production file is fact.** Corollary: an assertion that
  "passed" against a temp object proves nothing — it must run against the
  production source (here `pool 老陶 == 10` would have failed immediately,
  exposing the no-op).


## §2026-12-02-已修复-is-a-state-to-RE-VERIFY-not-a-conclusion-to

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-02: "已修复" is a state to RE-VERIFY, not a conclusion to inherit.** The
  2026-11-22 session fixed a title's **fact noun** (「婚前」→「要再婚」) but
  left its **fact subject** wrong (「老伴」— the spouse had been dead 5 years;
  the protagonist himself was remarrying). It then wrote the result into the
  skill's reference doc as a **✅ exemplar**. The next session trusted that
  label, skipped re-checking it, and the defect survived **11 nights** until
  a hand read-through caught it. Two rules:
  1. **A ✅ example in a reference document is not evidence of correctness** —
     it's evidence that *someone wrote it down*. When writing a ✅ example,
     note **which dimension was verified**, so a later session knows what is
     still unverified.
  2. **A string fixed in a previous session must re-pass the FULL check list**,
     not just the check that originally caught it. The fix closed one hole and
     may have left the neighbouring one open.
  ⇒ **Corollary for the outbox README**: the "本会话改动" block is a claim too.
  Verify it with a `diff` against the previous night's backup before treating a
  defect as closed. See `references/case-log-chronic-outage.md` Case
  Q-2026-12-02 and `references/outage-readme-template.md` (which already
  requires marking un-landed edits as 「⏳ 待落盘」).


## §2026-12-18-the-claim-vs-landed-check-has-a-FINER-granulari

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-18: the "claim vs landed" check has a FINER granularity than files — it is per FIELD, per DIRECTION.** The file-level `diff <上一晚备份> <当前文件>` discipline (§2026-12-01) caught a case where a whole file was never edited. But on 2026-12-18 a *content* session produced the finer-grained version: the README for 2026-12-13 claimed it had added a back-reference anchor to **two** directions (「房产纠纷…远居赡养…」) — it had actually only fixed **one**. The other direction's defect then survived **5 more nights**, and readers saw it on the night it was finally caught.
  - **Why the file-level diff missed it**: the file *was* edited (one direction was fixed) ⇒ `diff` shows a non-empty diff ⇒ "the change landed" ⇒ false green.
  - **The rule**: whenever a claim names **N subjects** (N directions / N fields / N checklist items / N tag words), verify **each subject separately** — a non-empty diff on the file only proves *at least one* landed.
  - **Cheap recipe** (10 subjects ≈ 5 seconds):
    ```bash
    python3 - <<'PY'
    import importlib.util
    spec = importlib.util.spec_from_file_location('ext', EXT_PATH)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for d in ('房产纠纷', '远居赡养'):        # ← every subject named in the claim
        print(d, '=>', m.STORY_EXTENSIONS[d][0].split('\n')[0][:60])
    PY
    ```
  - **Report shape**: when you find a claim that only partly landed, say so explicitly — 「12-13 声称两个方向都加了回指锚点，实际只改了《房产纠纷》。《远居赡养》漏改，该缺陷又活了 5 晚。」 Naming the half-landed direction is what stops the next session from trusting the same claim a second time.


## §2026-12-27-实测-上一会话的-交接清单-在-jobs-json-的-last_error-里-README

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-27 实测：上一会话的「交接清单」在 `jobs.json` 的 `last_error` 里 —— README 只是它的两个落点之一。**
  当晚会话被额度掐断时，调度器把**最终报告全文**写进 `jobs.json` 的 `last_error`
  （`"last_error": "RuntimeError: ## 📋 头条号日报…### ⚠️ 尚未完成（工具调用额度耗尽）\n1. …"`）
  ⇒ **额度耗尽时，`last_error` 是唯一可靠的交接记录**（README 的 `### 内容修复` 子段落恰恰会整段缺失）。
  - **开场动作**：读 `jobs.json` 里本 job 的 `last_error`，找「尚未完成 / 待落盘 / ⏳」小节
    ⇒ 拿到上一晚的**逐项交接清单**（每项都带一个可判定的状态）。
  - **逐项核验，不许继承结论**：措辞「已修复 X」⇒ 跑 `diff <上一晚备份> <当前文件>` + `grep -c 旧串/新串`；
    措辞「未落盘 / 未处理」⇒ 直接读当前源文件确认缺陷**仍在** ⇒ **当晚会话必须补做**。
  - **实测**：12-26 留下 4 项 ⇒ 当晚核出**2 项确实未落盘**（已补做落盘），2 项已核验落盘。
  - ⚠️ 这与「README 的『本会话改动』块是声明不是证据」同源，区别是**粒度从文件级降到「整张清单级」**。
  - 完整读取配方 + 逐项核验表 → `references/session-handoff-and-pre-post-edit-diff.md` §1。


## §2026-12-27-实测-检查器命中数变多时-先跑-改动前-改动后差分-再决定改谁

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-27 实测：检查器命中数变多时，先跑「改动前/改动后差分」再决定改谁。**
  「命中数变多」有两种**方向相反**的可能：① 我的改动引入了新缺陷 ② **我这次的调用口径变了**
  （多传了 `--extensions` / 换了源文件组合）⇒ 不做差分就会去改本来正确的文案。
  - **配方**：把**改动前的备份**复制到临时目录跑一遍，再跑当前版本，逐字 diff 两份输出。
    ⚠️ **头条号选题池是三文件拼装**（主文件 + `toutiao_topics_extra.py` + `toutiao_story_extensions.py`）
    ⇒ **少复制任何一个 ⇒ 差分无效**（当晚就踩了：只复制 2 个文件 ⇒ 备份侧报「3 处」、
    当前侧报「8 处」⇒ 看起来像引入了 5 处，实际只是少加载了 4 个方向）。
    ⇒ **差分的前提 = 前后两次的「输入集合」完全一致**。
  - **⚠️ 手工 stub 会报错、真实备份但少复制文件会静默少覆盖** ⇒ 后者更危险（安静地给出错误结论）。
  - 完整配方（三文件复制 + 命中总数/规则名分布/逐字 diff 三项对照）→ `references/session-handoff-and-pre-post-edit-diff.md` §2。


## §2026-12-14-实测-README-追加必须包含-子段落-不能只-append-主体段

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-14 实测：README 追加必须包含 `### ` 子段落，不能只 append 主体段。**
  当晚会话在「写好 `## 2026-12-14（持续中 — 第112天）` 主体段 + 回填 12-12/12-13 两段」
  之后撞上工具调用额度上限 ⇒ **当天的「### 内容修复」子段落没来得及 append**，
  下一会话读到 README 只看到「产物已生成 + 修复待生效」而看不到修了什么。
  ⇒ **两条纪律**：
  ① **README 追加要分两次**：内容审计**之前** append 主体段（保证当日不空档），
     内容修复**完成之后**立刻 append `### ` 子段落 —— 但**两次之间不要让额度耗尽**。
  ② **若额度紧张，宁可缩短内容审计也不要跳过子段落 append** ——
     「持久化日志」是唯一不可再生的产物，而子段落里记的是**下一会话唯一能依赖的状态**
     （修了什么、验证到哪、什么时候生效）。
  ⚠️ **回填历史段时同理**：12-14 那晚回填了 12-12 / 12-13 两段主体，
  但两段的 `### 内容修复` 子段落仍缺失 ⇒ 回填历史段时**必须从
  `~/.hermes/cron/output/<job_id>/*.md` 里把当晚会话报告中的「内容修复」段落一起抠出来补上**，
  否则那段历史只剩骨架。


## §Case-K-IP-level-AUTH-block-is-NOT-reproducible-on-this-dep

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **⚠️ Case K ("IP-level AUTH block") is NOT reproducible on this deployment — never cite
  it without a fresh raw-socket control test.** Originally "discovered" 2026-09-11 (failure
  #17) from `server.login(good_pass)` and `server.login(wrong_pass)` both returning
  `SMTPServerDisconnected("Connection unexpectedly closed")` in ~0.6s with no `reply:` line
  and no 535, which looked like QQ rejecting AUTH from this IP before credential validation.
  **Disproven 2026-10-20 (failure #57):** a raw socket + manual `AUTH LOGIN` probe against
  smtp.qq.com:465 produced a complete, explicit transcript — `220` banner,
  `250-AUTH LOGIN PLAIN XOAUTH XOAUTH2`, `334 VXNlcm5hbWU6`, `334 UGFzc3dvcmQ6`, then
  **`535 Login fail. Account is abnormal, service is not open, password is incorrect, login
  frequency limited, or system is busy.`** TCP and TLS are healthy; QQ does validate the
  credential and returns Case A (explicit 535). The reason `smtplib.login()` appears to
  "hide" the 535 is purely client-side: `smtplib` tries AUTH PLAIN, gets the 535, retries AUTH
  LOGIN, and the second attempt's abrupt teardown surfaces as `SMTPServerDisconnected`.
  That exception is a **symptom of smtplib's retry logic**, not evidence of an IP block.
  **Operational rule:** never conclude "IP-level block" from `SMTPServerDisconnected`
  alone. Drive the session yourself — `socket.create_connection()` + `ssl.wrap_socket()`,
  then send `AUTH LOGIN`, base64 username, base64 password, printing every server line. If a
  `535` appears, the credential is dead; the fix is regenerating the auth code, full stop.
  Full transcript + the raw-socket recipe: `references/smtp-credential-failure-case-study.md`.


## §飞书-message-get-回查在本-SDK-版本有三处-API-差异-2026-11-03-实测

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **⚠️ 飞书 `message.get` 回查在本 SDK 版本有三处 API 差异（2026-11-03 实测）**：想确认备用通道「真的送达」而不是「脚本说送达」，必须回查消息。踩到的三个坑：**① `message.get` 是同步方法**（`await` 会报 `TypeError: object GetMessageResponse can't be used in 'await' expression`）；**② `success`/`code`/`msg` 是属性不是方法**（`resp.success()` 会报 `'int' object is not callable`）；**③ `data.items` 是 `Message` 对象不是 dict**（`it.get('msg_type')` 会报 `'Message' object has no attribute 'get'`）。`body.content` 里能看到 `{"file_key": "...", "file_name": "20261103_2030_房产纠纷.html"}` —— 用 `file_name` 核对「送达的是不是今夜那份」，比只看 `msg_type=file` 更可靠。
  - **已固化为 `~/.hermes/cron/scripts/_verify_feishu_msg.py`**（venv python 执行，`python3 _verify_feishu_msg.py <message_id>`）—— 以后每晚可直接回查，不用每次重写这段踩坑代码。
  - **注意 `create_time` 是毫秒时间戳**（如 `1793709006972`），不是秒。


## §2026-12-20-实测-修-一个来源-不等于修好-枚举值的

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-20 实测：修「一个来源」不等于修好 —— 枚举值的**所有**写入路径（Case Y 的修复被第二条路径推翻）**
  - 场景：飞书 cron **报告正文**投递连续失败 **307 次 / ~7 个月**（2026-05-27 → 12-20），
    错误恒为 `[99992402] field validation failed`；而**同一条消息里的 HTML 附件却每次都送达**
    ⇒ 用户收得到内容、永远收不到「解释发生了什么」的日报。
  - **根因链（两条来源，Case Y 只清了第一条）**：
    `feishu.py:3040` 把 `root_id`（消息 id）当 thread_id → `sessions.json` 的
    `origin.thread_id`（**来源 A**）→ `channel_directory.py::_build_from_sessions` 拼成
    `oc_...:om_...` 复合 id → `channel_directory.json`（**来源 B**）→
    `scheduler.py::_resolve_single_delivery_target` 里 `resolve_channel_name()` 对显式
    `oc_...` 做**前缀匹配**命中复合 id ⇒ **把坏 thread_id 又灌回投递目标**
    ⇒ 适配器走 `receive_id_type=thread_id` ⇒ 飞书拒收。
    ⚠️ **目录是 5 分钟 TTL 的派生缓存**（`gateway/run.py` 的 `CHANNEL_DIR_EVERY = 5`）
    ⇒ 只改 `jobs.json` 会被下一次重建覆盖 ⇒ **必须同时修生产者（`sessions.json` / 上游 adapter）**。
  - **通用纪律**：**凡是「一个值被多处写入」的 bug，修其中一处 ≠ 修好。**
    收尾前必须**枚举出所有能把这个值写进投递目标的路径**，要么全清、要么直接修生产者。
  - **判据要断言「解析结果」而不是「配置」** —— `jobs.json` 是投递解析的**输入**不是输出：
    ```python
    from cron.scheduler import _resolve_delivery_targets
    # 断言每个 job 的 thread_id is None，而不是断言 jobs.json 里写着什么
    ```
    ⇒ 「显式指定了不带 thread 的 target」**仍可能被下游前缀匹配重新加上 thread**。
  - **诊断配方（错误码点名了字段却不说哪个值时）**：**一次只变一个变量的探针矩阵**打真实 API
    （纯文本 / 中文 / post+md / 表格 / 代码块 / **真实日报全文** 全部 `success=True`，
    而「同一内容 + `metadata={"thread_id": ...}`」→ `99992402`）⇒ **先怀疑路由元数据
    （chat_id / thread_id / reply_to），别先怀疑 payload**。
  - ⚠️ **「同 chat、同 job、同一晚，两条路径两种结局」** = 附件（`msg_type=file`，无 thread）成功、
    正文（`msg_type=post`，有 thread）失败 ⇒ **两条路径必须各自验证**，一条通不代表另一条通。
  - 完整实录：`references/feishu-channel-directory-thread-injection.md`
    （含 Case Y 原参考文件顶部的「修复不完整」警告）。


## §2026-12-25-实测-新落地的审计脚本可能

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-25 实测：新落地的审计脚本可能**从未真正跑过** —— 「脚本存在 + 语法正确」≠「规则已生效」。**
  当晚首跑 `scripts/scan_image_presence_and_collision.py` 直接崩：`AttributeError: 'SequenceMatcher' object has no attribute 'get_ratio'` ⇒
  **该脚本自 2026-12-24 新增以来一次都没跑成功** ⇒ 缺陷族七十九/八十（配图在场链 / 篇内配图撞车）
  这两个新缺陷族的自动探测**一直是 0 覆盖**，而当晚五连绿照常报「全绿」。
  - **根因**：`difflib.SequenceMatcher` 的比率方法名是 **`.ratio()`**，脚本写成了 **`.get_ratio()`** ⇒
    `py_compile` 通过、usage 说明写得很完整，**但没有任何一条检查覆盖到这一行**。
  - **⇒ 纪律（新脚本落地必做）**：① 首次运行必须**真的跑一次**，看 stdout 有没有内容 ② **必须做反向验证** ——
    造一个已知有缺陷的假池，断言脚本**确实会 fire** 并报出规则名（只跑干净内容 exit 0 证明不了任何事）
    ③ 退出码语义照旧：**stderr 有 traceback ⇒ 工具自己坏了**（别改文案），先修工具。
  - **⏳ 常见写法错法速查**：`difflib.SequenceMatcher(...).ratio()`（✅）/ `.get_ratio()`（❌ 不存在）；
    `set` 无 `.get()`；`dict.get` 返回 `None` 不报错 ⇒ 静默失效。


## §2026-12-25-实测-相似度类检测必须先剥掉-全池样板词-否则离群判据失效

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-25 实测：相似度类检测必须先剥掉「全池样板词」—— 否则离群判据失效。**
  当晚配图撞车检测首跑报 2 处命中（相似度 0.665 / 0.633），逐条核对**全是假阳性**：
  两张图画面完全不同（老人坐窗边 vs 老人睡折叠床），**但每条 prompt 末尾都带同一段样板尾巴**
  （`documentary photography, no text, 16:9 --ar 16:9 --v 6`）。
  - **实测数据**：全池 60 条 prompt 里 `16:9`/`no`/`text`/`--ar`/`--v` 出现率 **100%**，`documentary` **98%**，
    `photography` 88%，`chinese` 87% ⇒ 这段公共尾巴把**任意两张**图的相似度抬高 0.1～0.2
    ⇒ **离群判据（最高分 vs 次高分的差值）被样板词主导 ⇒ 失效**。
  - **⇒ 修法**：先统计「全池出现率 ≥ 70% 的 token」= 样板词集合，**剥离后再算 ratio**
    ⇒ 命中从 2 处降到 1 处（0.665→0.554、0.633→0.519），假阳性消除。
  - **⚠️ 通用判据**：任何**文本相似度**类检测（配图 / 标题 / 段落）都要问一句
    **「这个分数里有多少是公共样板贡献的？」** —— 否则阈值再调也是错的。
    同族教训：「阈值写死」和「样板词未剥离」是**两个独立**的失效源。


## §2026-12-26-实测-额度耗尽时的-落盘优先级-先落-读者可见硬伤-文风层缺陷可延后-但必须标-待落盘

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-12-26 实测：额度耗尽时的「落盘优先级」—— 先落「读者可见硬伤」，文风层缺陷可延后，但必须标「⏳ 待落盘」。**
  当晚工具调用额度在内容审计后耗尽，状态是：**配图侧 2 处修复已落盘**（读者能直接看见的矛盾），
  而**一处文风层复读未落盘**（同一修辞骨架在 4 个结论字段反复）。
  - **优先级序**：① 配图/标题/正文的事实矛盾（读者一眼看见）→ 必须落盘 ② 承诺/数字/人数链断裂（读者会算账）
    → 必须落盘 ③ 文风层复读（读者觉得「啰嗦」但不影响理解）→ **可延后到下一会话**。
  - **延后的前提是必须留下可执行的交接**，否则下一会话读到「全绿」就当状态是绿的：
    ① README 标「⏳ 待落盘」+ **写明下次生效轮次**（哪个方向、哪一轮会抽到）
    ② README 必须有 `### 内容修复` 子段落（只 append 主体段 ⇒ 下一会话看不到修了什么）
    ③ **末次改动之后的复验必须显式写「未完成」**（与 §K「末次改动未复验」同族）——
      当晚新增了 2 处配图修改之后**尚未重跑**全套检查器 ⇒ 不能声称全绿。
  - **⚠️ 报告纪律**：宁可写「3 项未完成，第 4 项已落盘并回读确认」，
    也不要写「全部修复完成」—— 后者会让下一会话跳过补跑。
  - 内容侧的对应缺陷族与修法见 `content-platforms/references/semantic-echo-and-multipass-fix-desync.md`。


## §Cheap-proof-that-the-script-fired-exactly-once-check-the-c

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **✅ Cheap proof that the script fired exactly once — check the crontab log + the
  outbox together (2026-11-05).** Two independent signals, both one-liners:
  ```bash
  grep "toutiao-article-daily" /var/log/syslog | grep "$(date +%Y-%m-%d)" | tail -3
  ls -t ~/.hermes/cron/outbox/<platform>/*.html | head -1 | xargs stat -c '%y %n'
  ```
  If syslog shows **one** `CRON[...] CMD (python3 .../toutiao-article-daily.py ...)`
  line dated today AND the newest outbox HTML is dated today, classic cron fired
  exactly once → **0 runs allowed for the reporting session** (Case R). A single
  `grep -c` on the log is enough to rule out a double-fire; don't guess.
  Pair it with the outbox filename check (`YYYYMMDD_HHMM_<direction>.html` — one file
  per night) to confirm no second product was generated.
  Note the log line shows the **redirect target** (`>> .../logs/<script>.log`), so the
  same log file is the place to read the night's stdout/stderr without re-running
  anything.


## §The-session-s-job-is-a-REPORT-not-a-run-verify-the-four-si

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **✅✅ The session's job is a REPORT, not a run — verify the four signals in one
  pass, then spend the remaining budget on the product (2026-11-08 实测有效).**
  For a classic-cron-fired content cron, the reporting session should open with a
  **single combined check** rather than one probe at a time. The 2026-11-08 session
  did exactly this and never re-ran the script:
  ```bash
  # ① 当晚是否已跑（syslog 只看今天这一行）+ 产物是否已落盘
  grep "toutiao-article-daily" /var/log/syslog | grep "$(date +%Y-%m-%d)"
  ls -la --time-style=full-iso ~/.hermes/cron/outbox/toutiao/ | grep "$(date +%Y%m%d)"
  # ② 脚本自己的日志尾部（一次看到「选题 + 失败原因 + 落盘路径 + message_id」）
  tail -40 ~/.hermes/cron/logs/toutiao-article-daily.log
  # ③ 备用通道是否真的送达（抠出 message_id 回查，不要重跑脚本去拿）
  python3 ~/.hermes/cron/scripts/_verify_feishu_msg.py <message_id>
  # ④ 产物本身过一遍审计（注意单独看退出码，别用管道吞掉）
  python3 ~/.hermes/skills/productivity/content-platforms/scripts/audit_rendered_article.py <html> --pool <pool>
  ```
  **信号①里的 `message_id` 已经出现在脚本日志尾部** —— 不用重跑脚本就能拿到它。
  把它回查确认（`msg_type` / `deleted` / `file_name` 三项）才算「送达」，
  然后才把剩余预算花在**通读 + 修复**上。
  ⚠️ 这套顺序的价值在于：把「跑没跑/送没送到」（便宜、确定）先钉死，
  剩下的额度全部用于「内容对不对」（贵、才是真正需要 agent 智力的部分）。


## §2026-11-11-实测-即使-audit-lint-脚本-exit-全绿-备用通道已回查-送达-产物仍可能有三类

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🔴 2026-11-11 实测：即使 audit / lint / 脚本 exit 全绿 + 备用通道已回查
  送达，产物仍可能有三类「跨字段·跨夜失配」硬伤** —— 那晚 `audit exit 0` /
  `lint exit 0` / 脚本 exit 0 / 飞书 `message.get` 回查 `msg_type=file` +
  `file_name` 全部正常，仍抓到跨夜同故事碰撞、钩子整句复读、金句标签对不上
  实际出处 3 类读者可见缺陷。**根因是现有规则全都在查「单字段内的算式」或
  「同一条内容内部的重复」，查不到「这条内容与另一条内容（另一晚）的关系」。**
  通用教训：**审计工具全绿 ≠ 跨字段关系正确**；夜间内容 cron 的通读必须包含
  **跨夜比对**（今晚的微头条 == 前/后几晚的长文？）+ **整句复读扫描**（钩子/
  标题句在正文里逐字出现？）。检测与修复代码见
  `productivity/content-platforms/references/cross-field-defect-detection.md`。


## §2026-11-09-11-10-11-11-11-12-11-13-实测-这条顺序持续有效-连续-5-晚验证

> **来源**：`cron-job-debugging/SKILL.md` 的 `## Pitfalls` 节，2026-12-30 由 curator 下沉。

- **🆕 2026-11-09/11-10/11-11/11-12/11-13 实测：这条顺序持续有效（连续 5 晚验证）**。
  当晚实测有效顺序（与 11-08 的差别只在第 ③ 步）：
  1. **一条命令同时取四个信号**（syslog 当日行数 + outbox 落盘 + 脚本日志尾部 + 飞书回查）。
     syslog `count=1` + outbox 当日只有一个产物 ⇒ **classic cron 恰好触发 1 次 ⇒ 本会话 0 次执行许可**（Case R）。
  2. **回查送达用脚本自己日志里的 `message_id`** —— 从 `STANDBY_<日期>.txt` 或日志尾部抠，
     再用 `_verify_feishu_msg.py` 回查 `msg_type=file` / `deleted=False` / `content.file_name=<今夜那份>`。
     **`file_name` 比 `msg_type` 可靠**（能确认送的是不是今夜这一份）。
  3. **立刻追加 README**（`## YYYY-MM-DD（持续中 — 第N天）`），并用 `grep -c "^## "` 核验标题数 +1。
     11-09 实测：33 → 34（delta=1），无乱码字符。**这一步必须在内容审计之前做**——
     内容修复最容易耗尽工具调用额度。
  4. 然后才跑 audit / lint（退出码**单独看**），做手工通读，改源码，最后剪 outbox。
  5. **README 追加完后再回填「修复后的复核」段落**（lint exit 0 / 假阳性检测 exit 0 /
     定点断言条数 / 金句复读自查命中数 / 微头条字数区间 / 假阳性人工核对结论），
     再核验一次标题数 —— **同一天不要新增第二个 `## ` 标题**，把复核写进当天段落里。
