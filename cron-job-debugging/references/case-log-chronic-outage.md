# Chronic-outage case log — `toutiao-article-daily.py` QQ SMTP failure

**This is a session-detail reference.** The class-level playbook lives in
`../SKILL.md` (diagnostic loop, SMTP deep-dive, escalation policy). This file
holds the per-night narrative history from 2026-09-02 onward — each "Case X"
section is one cron-run session that added a lesson. Read it when you need the
*history* of a specific failure or the reasoning behind a rule; do NOT read it
as your first step on a live outage (the SKILL.md escalation policy covers that).

Companion references: `toutiao-cron-outage-2026-08.md` (original outage,
Cases A–F), `toutiao-cron-outage-2026-09.md` (Cases S+, failure #34 onward),
`toutiao-cron-outage-2026-10-week4.md` (Cases X/Y, failure #59+),
`smtp-credential-failure-case-study.md` (full SMTP transcripts),
`case-m-last-status-masking.md`, `feishu-stale-thread-id-delivery-failure.md`,
`no-agent-false-error-reporting.md` (§C = agent-mode **iteration-budget
exhaustion** — the third kind of `last_status: error`, where the article was
delivered fine but the *report session* died).

---

## Durable lessons distilled from these cases (read this first)

| # | Lesson | Where it lives now |
|---|--------|--------------------|
| 1 | **README-first rule** — at failure N≥3, `read_file ~/.hermes/cron/outbox/<platform>/README.md` before any probe. The README is the cross-session memory; probes are confirmation, not investigation. | SKILL.md Pitfalls |
| 2 | **Same-outage detection** — `ls -1 ~/.hermes/cron/outbox/<platform>/*.html \| wc -l` ≥3 with no "已恢复" in the README ⇒ known chronic failure, skip the diagnostic loop. | SKILL.md Pitfalls |
| 3 | **Time-to-failure fingerprint** — a revoked QQ auth code returns 535 in **<1s**; a real network fault takes 10–15s to time out. | SKILL.md Pitfalls |
| 4 | **Manual AUTH LOGIN + `getreply()` per step** is the only deterministic 535-surfacer. `debuglevel=1` AND `debuglevel=2` both bury it (smtplib retries AUTH PLAIN→AUTH LOGIN and the 2nd teardown scrolls past). | SKILL.md §5 |
| 5 | **Never conclude "IP-level AUTH block"** from `SMTPServerDisconnected` alone. Case K was *disproven* 2026-10-20 (failure #57) by a raw-socket control test that produced an explicit 535. TCP/TLS were healthy; the "block" was smtplib's retry logic. | SKILL.md Pitfalls |
| 6 | **Run-count rule** — agent-mode prompt crons: run the script **exactly once** (you ARE the canonical run, no backup exists yet). Classic-cron / no_agent script-mode crons: run **zero** times (the backup already exists). | SKILL.md Pitfalls |
| 7 | **Credential path** — read `config_loader.py` FIRST (it names the exact YAML key path); `config.yaml` may show `mail: null` and hide the value. | SKILL.md Pitfalls |
| 8 | **`last_status=ok` masks delivery failure** — the scheduler records ok when the *job* ran; delivery failure only shows in `last_delivery_error`. Preferred fix: `sys.exit(1)` when `send_email()` returns False. | `references/case-m-last-status-masking.md` |
| 9 | **Two schedulers, no shared observability** — `crontab.txt` and Hermes `jobs.json` both fire at 20:30 with overlapping coverage. The outbox is the only neutral ground. | SKILL.md Pitfalls |
| 10 | **README extension is independent of the report** — the cron report scrolls past in the chat; the README persists. `grep -c "^## " README.md` must increase by 1 every session. | SKILL.md Pitfalls (Case W) |
| 11 | **Escalate the report, don't repeat it** — the report should shrink as N climbs. N≥10 ⇒ terse 4-line dispatch; N≥20 ⇒ add the masking warning; N≥25 ⇒ add blast-radius count. | SKILL.md "Escalation policy" |
| 12 | **Do not inline the article** — after night 3, point at the outbox path. Pasting 1500+ words is token-burn. | SKILL.md Pitfalls |
| 13 | **One revoked credential fails N scripts** — grep all of `~/.hermes/cron/scripts/` for `smtp_pass` / `get_mail_config` to find the real blast radius. | SKILL.md Pitfalls |
| 14 | **Dedup must be asserted, not assumed** — a read-key ≠ write-key mismatch makes rotation a silent no-op. Assert the candidate set shrinks; simulate N days before shipping. | SKILL.md Pitfalls |
| 15 | **New rotation features need backfill** — a fresh history file starts empty ⇒ dedup is a no-op until the window fills. Backfill from ground truth and check the *frequency distribution*. | SKILL.md Pitfalls |
| 16 | **`str.format(**kwargs)` silently drops unreferenced kwargs** — "renders without error" does NOT prove the output is complete. Grep the rendered product for the key fields. | SKILL.md Pitfalls |
| 17 | **A dead mail channel is not a dead content channel** — push the HTML as a native file attachment on a healthy chat route instead of only reporting "email failed". | `references/toutiao-cron-outage-2026-10-week4.md` |
| 18 | **Don't write a bespoke script for a 30-second cleanup** — a bash one-liner is correct; over-engineering one-off tooling is an anti-pattern. | SKILL.md Pitfalls (Case P) |
| 19 | **Audit green ≠ content right** — `audit`/`lint`/script exit 0 + Feishu `message.get` verified = the *delivery* is fine, not the *content*. Cross-field and cross-night relations are a blind spot of every current rule. | `productivity/content-platforms/references/cross-field-defect-detection.md` |
| 20 | **Cross-field detection must call the real production function** — reimplementing the selection logic in the test script silently tests the wrong thing (measured "fix had no effect" when the fix was fine). | same reference |
| 21 | **🔴 Tool-call budget can be exhausted BEFORE the mandatory README append** — on 2026-11-21 (failure #89) the session did the whole diagnostic sweep + 7 content fixes and then hit the max-tool-call limit with `outbox/toutiao/README.md` **still not appended** and the fix **not yet re-verified** (`py_compile` + lint + isolated harness all pending). ⇒ The README append and the fix-verification are **not** optional tail tasks; they must be interleaved, not deferred to the end. | Case Q-2026-11-21 below |
| 22 | **🔴 Lesson 21 alone was not enough — the same thing happened again on 2026-11-22 (failure #90).** A *policy sentence* has no forcing function; defect-hunting (visible, rewarding) always crowds out the README append (silent chore). ⇒ **Make the README append tool-call #1, before any diagnostic.** Also: pipe noisy audit tools to a file and print only the verdict line (`> /tmp/x.txt 2>&1; echo "EXIT=$?"; tail -6 /tmp/x.txt`) to buy context, and **verify delivery by read-back** (Feishu `message.get` → assert `content.file_name` matches tonight's artifact, not just `msg_type=file`). | Case Q-2026-11-22 below |
| 23 | **🔴 The README-append discipline was still not followed on 2026-11-22 — the REAL cause was a self-inflicted tool failure.** `skill_manage` refused to write `SKILL.md` (`content is 100,314 characters (limit: 100,000)`) and the agent retried the same rejected call 3× until the iteration cap (60/60) killed the session ⇒ `last_status=error` with the **report body** stuffed into `last_error`. ⇒ **A rejected write must never be retried verbatim; shrink the target file or move detail to `references/`.** Keep this SKILL.md ≤ 75k chars. | Case Q-2026-11-23 below |
| 24 | **🔴 2026-11-23: a 6-night README gap (11-18 → 11-23) and a false-positive audit finding in the same session.** ① README had to be backfilled with **6** entries at once (heading count 42 → 48) — backfill discipline must cover **every** missed night, and every backfilled night's facts must be re-read from its artifacts (not the previous session's conclusions). ② `check_pool_type_false_positives.py` run **without `--extensions`** reported a hook quote as "unfulfilled" — the quote was in `toutiao_story_extensions.py`. **Omitting a checker input file manufactures false positives, and false positives are worse than misses** (they induce editing correct copy). | Case Q-2026-11-23 below |
| 25 | **🔴 2026-12-02: "已修复" is a state to RE-VERIFY, not a conclusion to inherit — and a ✅ exemplar in a reference doc is not evidence of correctness.** A title's **fact noun** was fixed on 11-22 but its **fact subject** stayed wrong; the fixed string was written into the skill's reference doc as a ✅ exemplar, the next session trusted the label and skipped re-checking ⇒ the defect survived **11 nights**. ⇒ A string fixed in a previous session must re-pass the **full** check list, not just the check that originally caught it; and when writing a ✅ example, note **which dimension** was verified so a later session knows what is still unverified. The outbox README's 「本会话改动」 block is a claim of the same kind ⇒ `diff` it against the previous backup before treating a defect as closed. | SKILL.md Pitfalls + Case Q-2026-12-02 below; content side in `productivity/content-platforms/references/golden-label-region-granularity-and-quantifier-chains.md` (variant ③-b) |
| 26 | **🔴 2026-12-02: a scanner hit can only be adjudicated if the scan's ASSEMBLY is correct.** The field-level echo scan reported 5 hits; 2 were design constraints (hook/title quote = the promise being fulfilled) and 3 real — but only after fixing the scan itself: building `story_a = story_a + ext_a` *and* listing `ext_a` separately made every ext↔story_a pair compare the ext text against itself. **Correct assembly = `story_a` (bare) and `ext_a` (separate), ext counted once.** ⇒ A scan that double-counts a field cannot be adjudicated — fix the scan before acting on its hits, or you will edit correct copy to satisfy a phantom hit. | Case Q-2026-12-02 below |

---

## Per-night case narrative (chronological)

## Case G — Agent-mode cron variant: 7th consecutive failure, outbox accumulation, importlib bypass (2026-09-02)

The `toutiao-article-daily.py` cron failed for the 7th consecutive night with the identical `Connection unexpectedly closed` symptom on the identical `<revoked auth code>` auth code. By this point the diagnostic is fully internalized. What was genuinely new this cycle:

### Agent-mode vs no_agent script-mode crons

The cron-job entry in `jobs.json` shows `no_agent: false` and `script: null` — meaning the cron triggers an **agent run with a prompt**, not direct script execution. The agent's prompt is `"运行 ~/.hermes/cron/scripts/toutiao-article-daily.py 生成当日头条文章..."`. Inside the agent, the script gets imported/run like any other Python. Two practical consequences:

1. **The agent can self-debug by re-invoking the script directly** — run `python3 ~/.hermes/cron/scripts/toutiao-article-daily.py` from the agent's terminal to reproduce the failure with full control.
2. **The cron-output → user-message pipeline IS the delivery surface.** When `deliver: origin` is set (e.g. to Feishu/Lark topic), the agent's final response auto-routes there. So the failure report rides that same channel — and it MUST contain the outbox path + the fix command verbatim, because the email channel is broken.

### Importlib bypass technique: regenerate content without burning SMTP

When you want to inspect what a cron script produces (for the report) without burning another failed SMTP attempt, use `importlib.util.spec_from_file_location` to import the script as a module and call `main()` directly. The script's SMTP will still run (Python's `__name__` guard fires only on direct execution, not on importlib), so wrap by stubbing `send_email` BEFORE `exec_module`:

```python
import importlib.util
spec = importlib.util.spec_from_file_location("toutiao_mod", "/home/ubuntu/.hermes/cron/scripts/toutiao-article-daily.py")
mod = importlib.util.module_from_spec(spec)
def fake_send_email(html, plain, topic, micro):
    print(f"[FAKE] subject={topic['title']}, html_len={len(html)}")
    return True, "FAKE"
mod.send_email = fake_send_email       # override BEFORE exec_module
spec.loader.exec_module(mod)            # NOW the top-level code's send_email reference resolves to fake
html, plain, topic, micro = mod.main()
```

**Pitfall:** the `if __name__ == "__main__": main()` guard does NOT fire when loaded via importlib. Top-level code (including decorators and immediate `main()` calls if any) WILL execute on import. If the script calls `main()` outside the guard, you will get a second content-generation + failed-SMTP cycle. Check the script's top level first; if it has the `if __name__ == "__main__":` guard, you're safe.

A cleaner alternative: **import the module, then call only the generation functions explicitly** without invoking `main()`:

```python
spec.loader.exec_module(mod)
# Don't call mod.main() — call the generators directly
html, plain, topic = mod.generate_article()
micro = mod.generate_micro_articles()
# Skip mod.send_email() entirely
```

This avoids the guard pitfall AND avoids the second SMTP attempt.

### Outbox accumulation pattern: 7+ days of identical failures

By day 7+, `~/.hermes/cron/outbox/toutiao/` has accumulated ~10 HTML files (one per night, all ~27 KB, all generated by the same script with different topic directions). This is **correct behavior** — the script does exactly what Case C designed it to do. But the user eventually needs to clean these up after the credential is fixed. The recommended cleanup recipe:

```bash
# After the user regenerates the QQ auth code and confirms a clean run:
mkdir -p ~/.hermes/cron/outbox/toutiao/$(date +%Y-%m)_archive
# Move all-but-the-most-recent into the archive
ls -t ~/.hermes/cron/outbox/toutiao/*.html | tail -n +2 | \
  xargs -I {} mv {} ~/.hermes/cron/outbox/toutiao/$(date +%Y-%m)_archive/
# Append a one-line outage summary to outbox/README.md so future sessions see it
cat >> ~/.hermes/cron/outbox/toutiao/README.md <<EOF
## Outage 2026-08-28 → 2026-09-02 (7 nights)
- Symptom: Connection unexpectedly closed on smtp.qq.com:465 (QQ silent-reject Case B)
- Root cause: SMTP authorization code <revoked auth code> revoked by QQ anti-spam
- Fix applied: user regenerated auth code in QQ web UI, updated ~/.hermes/cron/config/config.yaml
- Verified: cron at 20:30 next night returned ✅ 邮件发送成功
EOF
```

The README's outage log is the **durable memory** for "what happened during this stretch" — survives across cron-job-script edits and config changes. Future sessions encountering the same auth code + same failure can grep `~/.hermes/cron/outbox/<platform>/README.md` to confirm whether the current outage has been seen before.

### Outage detection via outbox age

A useful diagnostic shortcut for any future "is the SMTP broken right now?" question:

```bash
# How many nights has the outbox been growing without a successful cron?
ls -1 ~/.hermes/cron/outbox/toutiao/*.html | wc -l
# Count of consecutive failed nights = (today - oldest_outbox_file_date)
# If ≥3, switch immediately to user-fix mode per the Case F decision rule.
```

## Case H — 10th consecutive identical SMTP failure: terse runbook dispatch mode (2026-09-03)

The `toutiao-article-daily.py` cron failed for the 10th consecutive night (since 2026-08-25). Same auth code (`<revoked auth code>`), same `Connection unexpectedly closed`, same `535 Login fail` in the SMTP transcript. Every diagnostic step from Cases A–G has been confirmed multiple times. New lesson this cycle: **the report should shrink, not grow, as the failure count climbs.**

### What NOT to do at failure N≥10

- Re-run `probe_smtp.py` — confirms what we already know, burns tokens.
- Re-explain what `535 Login fail` means — user has seen it 9 times.
- Re-list the full SMTP deep-dive steps — they're in this skill, the user knows.
- Suggest "try port 587 instead" — already covered in Case A; the credential is binary dead, transport won't help.
- Paste the full article HTML inline — the outbox already has it.

### What to do at failure N≥10

Compress the failure report to four lines:

```
📋 头条文章日报（N天连续失败）
✅ 内容生成成功 → outbox/toutiao/20260903_2030_赡养义务.html
❌ 邮件未送达：QQ SMTP 535 Login fail（同 <revoked auth code> 第N天）
🔧 修复：mail.qq.com → 账户 → SMTP服务 → 重新生成授权码 → 写回 ~/.hermes/cron/config/config.yaml
```

That's it. No probe, no transcript dump, no alternative-transport suggestion. The user knows what to do; they're either (a) traveling / away from QQ web UI, (b) deferred it as low priority, or (c) genuinely forgot. The terse reminder with a concrete fix command is the highest-value response.

**Always append to `outbox/<platform>/README.md` as the durable action** — the cron-output report rides the `deliver: origin` channel and disappears from view after the user scrolls past it. The README entry is the cross-session memory that survives across cron runs. Use the format from `references/outage-readme-template.md`:

```bash
cat >> ~/.hermes/cron/outbox/toutiao/README.md <<EOF
## YYYY-MM-DD（持续中 — 第N天）
- Symptom: Connection unexpectedly closed on smtp.qq.com:465 (auth code <revoked auth code>)
- Generated content: outbox/toutiao/YYYYMMDD_HHMM_<direction>.html
- Fix: mail.qq.com → 账户 → SMTP服务 → 重新生成授权码 → 写回 ~/.hermes/cron/config/config.yaml
EOF
```

Skipping this step is the most common way a chronic outage loses its history — the agent that runs next week has no record of how long the credential has been dead, and will waste tokens re-running the full diagnostic loop instead of jumping to Case H.

### Outbox count = silent outage clock

`ls ~/.hermes/cron/outbox/<platform>/ | grep -c '\.html$'` is now the canonical "how broken is SMTP right now" indicator. The count grows by 1 per failed night, freezes when fixed. If the count is ≥7 and the README.md has no "Outage resolved" entry, the outage is live. Use this to skip Step 1 of the diagnostic loop entirely — go straight to report.

### Diagnostic sequence for a fresh agent on a chronic outage (2026-09-10, failure #16)

When a fresh session encounters a cron that prints `❌ 发送失败: Connection unexpectedly closed`, the optimal sequence is:

1. **Outbox count** (`ls -1 ~/.hermes/cron/outbox/<platform>/*.html 2>/dev/null | wc -l`) — if ≥3, jump straight to step 6.
2. **Re-run script directly** (`python3 ~/.hermes/cron/scripts/<script>.py`) to reproduce and confirm it's not an agent-mode wrapper artifact.
3. **Probe with `smtplib.SMTP_SSL` + `debuglevel=2`** to see if 535 surfaces — Case J confirmed `debuglevel=2` ALSO buries the 535 for this QQ deployment, so don't expect it.
4. **Manual AUTH LOGIN + `getreply()` per step** (Case I recipe) — this IS the deterministic 535-surfacer. Always prefer over `debuglevel` alone.
5. **Port sweep** (465 SSL → 587 STARTTLS → 25 plain) — if all three die in <1s with 535, credential is dead. If 25 is "Network is unreachable" but 465/587 die fast, credential is dead AND ISP blocks port 25 (orthogonal problem).
6. **DNS / IP check** (`socket.getaddrinfo('smtp.qq.com', 465)`) — useful to rule out CDN/routing issues. If TCP connect succeeds (already verified by `SMTP_SSL` opening), DNS is fine.
7. **Terse Case H report** — only after the count + 535 are confirmed. Include outbox path + one-line fix.
8. **README extension** — append the `## YYYY-MM-DD（持续中 — 第N天）` entry to `outbox/<platform>/README.md` (Case H pattern). This is the durable cross-session memory.

The whole sequence should complete in under 60 seconds for an experienced agent. If it's taking longer, you're debugging the wrong thing — the skill already covers it.

## Case I — 14th consecutive identical SMTP failure: low-level AUTH LOGIN probe reveals explicit 535 (2026-09-07)

The `toutiao-article-daily.py` cron failed for the **14th consecutive night** (since 2026-08-25). Same auth code, same symptom, same Case H terse-report pattern applied. What was genuinely new this cycle was a **cleaner diagnostic recipe** that surfaces the 535 more reliably than `smtplib.SMTP.debuglevel = 1`.

### The probe recipe that always surfaces the 535

`debuglevel=1` works most of the time but has a known failure mode (Case B silent-reject) where the server tears down the TLS socket mid-AUTH with **no `reply:` line printed**, and you get a bare `SMTPServerDisconnected`. When the server DOES send the 535 reply (the common case for this QQ deployment), `debuglevel=1` sometimes buries it inside the AUTH PLAIN framing because Python retries with AUTH LOGIN after the first 535 — the second AUTH closes abruptly and your terminal scrolls past the actual rejection.

A **deterministic** recipe: do AUTH LOGIN yourself and call `getreply()` after each step. The 535 always shows up as its own line:

```python
import smtplib, base64
server = smtplib.SMTP_SSL('smtp.qq.com', 465, timeout=15)
server.ehlo()
server.send(b"AUTH LOGIN\r\n")
code, msg = server.getreply()
assert code == 334, f"unexpected: {code} {msg!r}"
server.send(base64.b64encode(b'569545015@qq.com') + b'\r\n')
code, msg = server.getreply()
assert code == 334, f"unexpected: {code} {msg!r}"
server.send(base64.b64encode(b'<AUTH_CODE>') + b'\r\n')
code, msg = server.getreply()
print(f"FINAL: {code} {msg!r}")
# On this deployment prints: FINAL: 535 b'Login fail. Account is abnormal, ...'
```

What came out this session (2026-09-07):

```
EHLO: 250: b'newxmesmtplogicsvrszb51-0.qq.com\nPIPELINING\n... AUTH LOGIN PLAIN XOAUTH XOAUTH2\n...'
AUTH LOGIN -> 334: b'VXNlcm5hbWU6'                    # base64("Username:")
username -> 334: b'UGFzc3dvcmQ6'                       # base64("Password:")
password -> 535: b'Login fail. Account is abnormal, service is not open,
                  password is incorrect, login frequency limited, or system is busy.
                  More information at https://help.mail.qq.com/detail/108/1023'
```

This is the **canonical 535-in-transcript signature** (Case A), NOT the silent-close variant (Case B). Important distinction: the silent-close variant is rare for this deployment; the explicit-535 variant is the norm. The current skill's "QQ silent-reject variant" callout in §5 over-emphasizes the rare case — future sessions may waste time looking for "no reply line" patterns that aren't there.

### Decision rule refinement

| Transcript signature | Mode | Frequency on this deployment |
|---|---|---|
| EHLO 250 → AUTH 334 → AUTH 334 → **535 Login fail** (explicit) | Case A — credential revoked, polite SMTP reply | **Common** (this session, 2026-08-23, Case A) |
| EHLO 250 → AUTH... → bare `SMTPServerDisconnected` (no `reply:` line) | Case B — credential revoked, aggressive anti-spam | Rare (Case B 2026-08-24 only) |
| Connect-time failure (timeout / ConnectionRefusedError / SSLError) | Case C — real network/firewall | Rare |

**For this QQ deployment specifically, expect Case A — the explicit 535.** The Case B silent-reject warning still applies (don't dismiss it as "network" if you see it), but the default mental model should be "expect a 535 line in the transcript; the bug is the auth code, not the network".

### Outbox accumulation: 27 HTML files at failure N=14

`~/.hermes/cron/outbox/toutiao/` now contains 27 HTML files (was 17 at Case H, +10 across Cases I + intervening runs that hit the same outage). At ~27 KB each, the cumulative on-disk size is 764 KB. **This is correct behavior** — every night's content is preserved.

The `outbox/toutiao/README.md` was extended with a "## 2026-09-07（持续中 — 第14天）" entry following the Case C/G convention. The README now reads as a cumulative outage log: 2026-08-25 (initial), 2026-09-07 (still ongoing). Future sessions checking this directory will see the live outage timestamp and skip the diagnostic loop entirely.

### Cross-script exposure unchanged

Every daily-content cron in `~/.hermes/cron/scripts/` shares the same `config_loader.get_mail_config()` and would fail identically today: `wechat-article-daily.py`, `unified-content-daily.py`, `xhs-travel-daily.py`, `xiaohongshu-travel-daily.py`, `xhs-escape-weekend.py`, `bithappy_email_pro.py`. None has the outbox-fallback fix yet. The Case C follow-up (extract `_email_helpers.py`) remains overdue by ~14 cron cycles. When the user finally fixes the auth code, every one of those scripts will recover simultaneously — but in the meantime, every night risks a different platform losing its content to the same auth-revocation failure.

### Lesson for the skill body, not just this case

The §5 SMTP deep-dive's "QQ Mail silent-reject variant" callout should be **re-ordered and re-weighted** — the explicit-535 (Case A) is the default mental model for QQ; the silent-reject (Case B) is a diagnostic edge case. The callout should lead with "you'll almost always see the explicit 535; only consider silent-reject when EHLO succeeds AND no `reply:` line appears between AUTH and the SMTPServerDisconnected." The manual AUTH LOGIN + getreply() recipe is the reliable diagnostic in either case.

## Case J — 15th consecutive identical SMTP failure: same-outage detection + time-to-failure fingerprint (2026-09-09)

The `toutiao-article-daily.py` cron failed for the **15th consecutive night** (since 2026-08-25). Same auth code (`<revoked auth code>`), same `Connection unexpectedly closed` symptom. By Case H logic this should be a 4-line terse dispatch and nothing else — but a fresh cron-session agent that has no prior context will run the full diagnostic loop before realizing the outage is chronic. The new lessons this cycle are about **detection efficiency** at the start of the session.

### Same-outage detection: the 5-second rule

Before any SMTP work, run the outbox-count check:

```bash
ls -1 ~/.hermes/cron/outbox/toutiao/*.html 2>/dev/null | wc -l
```

If the count is ≥3 AND the platform's `outbox/toutiao/README.md` doesn't end with an "Outage resolved" entry, you are looking at a known chronic failure. **Skip Steps 1-5 of the diagnostic loop and jump to Case H.** On this deployment at 2026-09-09 the outbox had 27 HTML files, README ended with "持续中 — 第14天" → obvious same-outage, no probe needed.

If the count is 1-2 (could be a new outage), do ONE confirmation probe and decide. If ≥3, the diagnosis is already done by previous sessions; your job is to surface it tersely and not waste tokens.

### Time-to-failure fingerprint

A revoked QQ SMTP auth code returns `535 Login fail` in **~0.6-0.8 seconds** of wall-clock time. Measured on this deployment (2026-09-09):

```
SMTP_SSL('smtp.qq.com', 465, timeout=15)  # opens in ~0.2s
server.ehlo()                              # ~0.05s
server.login(user, pass)                   # ~0.05s
# 535 returned, server closes socket
# Total: 0.62s before SMTPServerDisconnected raises
```

A real network problem (firewall blackhole, port blocked) typically takes **10-15 seconds** before the socket timeout fires. So:

| Wall-clock to failure | Likely cause | Action |
|---|---|---|
| < 1 second | Credential rejected by server | Case A — 535 in transcript. Fix the auth code. |
| 10-15 seconds | Socket timeout / firewall | Case C — real network problem. Try port 587, check firewall. |
| 1-10 seconds | Borderline — could be either | Run the manual AUTH LOGIN recipe to see whether the server sent a reply before closing |

This fingerprint is useful for **deciding whether to retry** without burning another full SMTP cycle. Combined with the outbox-count check, it gives a "same outage, skip probe" verdict in under 2 seconds total.

### Verified recipe refinements

1. **`debuglevel=2` also buries the 535** (not just `debuglevel=1`). The behavior is identical: smtplib retries AUTH LOGIN after AUTH PLAIN fails, and the second AUTH closes abruptly mid-`reply:`. Confirmed 2026-09-09. Updated the SKILL.md pitfall accordingly.
2. **The manual AUTH LOGIN + `getreply()` recipe from Case I is the only deterministic way to surface the 535** when it IS being sent. Always prefer it over `debuglevel` for terminal-typed probes on this deployment.
3. **Port 465 (SSL) and port 587 (STARTTLS) both fail identically** with the same 535. Confirmed 2026-09-09: `SMTP_SSL` and `SMTP+STARTTLS` both raise `SMTPServerDisconnected` in <1s after `login()`. The transport doesn't matter; the credential is the problem.
4. **The `formataddr((Header('Name', 'utf-8'), SMTP_USER))` From-header pattern is stable** — the 2026-08-23 "550 From header invalid" failure has not recurred in 15 nights. No action needed there.

### What was correctly NOT done this cycle

- Did NOT re-run `probe_smtp.py` — Case H says skip it at N≥10.
- Did NOT re-explain what `535 Login fail` means — README covers it.
- Did NOT paste the full SMTP transcript into the user-facing failure report — only mentioned the error string.
- Did NOT suggest "try port 587" — Case A already ruled out transport as the variable.
- Did NOT re-extract `_email_helpers.py` — known-overdue refactor, not this cron run's problem.

### Failure report shape used (this session, failure #15)

Hybrid pattern from Case H: 4-line headline + cross-script blast-radius counts + today's generated-content summary (title, direction, hook). Did NOT include the SMTP transcript. Did NOT include the port-587 alt-transport suggestion. Did NOT re-explain the credential fix — pointed at the config.yaml field by path.

Result: the report fits in one screen, names the file the article is saved to, tells the user exactly which config line to edit, and doesn't waste tokens re-proving what the previous 14 sessions already proved.

## Case R — 31st consecutive identical SMTP failure: agent-mode crons need exactly ONE run, plus credential-path trap (2026-09-24)

The `toutiao-article-daily.py` cron failed for the **31st consecutive night** (since 2026-08-25). Same auth code (`<revoked auth code>`), same `Connection unexpectedly closed`, same Case H/O/Q dispatch. Two genuine refinements this cycle that future fresh agents will hit:

### Lesson 1 — Agent-mode crons need exactly one run; classic-cron crons need zero

The Case Q lesson ("run the cron script AT MOST ONCE per cron cycle") was stated in absolute terms, but this session revealed a **reversal** worth capturing: when the cron fires through an agent-mode prompt (the agent IS the cron run), there is no pre-existing outbox backup. The agent must run the script once to *generate* today's content. The rule is more precise than "zero runs":

| Scheduler mode | Pre-existing outbox backup? | Required run count | Why |
|---|---|---|---|
| Classic cron (`crontab.txt`) | Yes — fired at 20:30, wrote HTML before the agent session | 0 | Use the existing `PENDING_<date>.html` symlink target |
| Hermes no_agent script-mode | Yes — fired at 20:30, wrote HTML before the agent session | 0 | Same as classic |
| **Hermes agent-mode prompt** | **No — the agent IS the run** | **1** | The cron "succeeded" by the time the agent runs; agent must execute the script to produce today's content |

The trap on agent-mode crons is the OPPOSITE of Case Q's anti-pattern: you can't follow the rule literally ("don't run the script") because there is no existing content. The correct behavior is:

1. **`read_file ~/.hermes/cron/outbox/<platform>/README.md` first** (Case O). Confirm chronic outage.
2. **`ls -t ~/.hermes/cron/outbox/<platform>/*.html | head -1`** — check the newest backup's mtime. If it's dated today and was written by a recent cron run, DO NOT re-run. If the newest is yesterday (or before), you ARE the cron run for today — execute the script ONCE, then stop.
3. **After one run, STOP.** Do not re-run "to confirm" or "to try a different topic." Each re-run generates a different random topic AND a different outbox file (Case Q lesson 3). One run → one backup → one `PENDING_<date>.html` symlink target → one failure report.

This refinement makes the Case Q rule precise instead of absolutist. The meta-rule is: **match the run count to the scheduler mode, default to zero, allow one only when you are the canonical run for today's date.**

### Lesson 2 — Credential path goes through `config_loader.get_mail_config()`, not directly in `config.yaml`

This session burned ~3 terminal calls trying to find the SMTP credential by `read_file ~/.hermes/cron/config/config.yaml` and grepping the script for `smtp_pass`. Both were wrong paths:

```bash
# What I tried first (wrong):
read_file ~/.hermes/cron/config/config.yaml
# → shows "mail: null" because the cron script reads via config_loader, not directly
grep smtp_pass ~/.hermes/cron/scripts/toutiao-article-daily.py
# → finds the local fallback const but not the actual credential path
```

The right move, one terminal call:

```bash
cat ~/.hermes/cron/scripts/config_loader.py | grep -A2 smtp_pass
# → shows the actual yaml key path, e.g. config['mail']['smtp_pass']
# OR for env-var-backed configs, shows the os.environ fallback
```

**The rule:** when investigating an SMTP credential failure on a Hermes cron script, the canonical source is whatever the script imports via `from config_loader import get_mail_config`. Don't read `config.yaml` and grep the script independently — read `config_loader.py` first, it tells you the exact YAML key path (or env var name) the credential actually lives at. On this deployment the credential lives at `~/.hermes/cron/config/config.yaml` under `mail.smtp_pass`, but reading `config.yaml` directly returned `mail: None` because `yaml.safe_load` was returning the wrong section — only `config_loader.py`'s `get_mail_config()` returns the correct sub-dict.

### Today's run (2026-09-24, failure #31)

- **Generated**: 长文《65岁老人随了20年份子钱，最后一场酒席没请他：人情薄如纸》（随礼人情方向）+ 微头条《婆婆来家里住了一个月，我瘦了8斤》+ 《我儿子一年给我打5个电话，4次是要钱》
- **HTML backup**: `~/.hermes/cron/outbox/toutiao/20260924_2030_随礼人情.html` (27 KB) + 1 sibling file at same timestamp (遗产分配) — produced by TWO back-to-back script runs. Lesson 1's "exactly one run" rule now applies retroactively: future sessions on this cron class should not produce a second backup file.
- **SMTP probe**: NOT run (outbox-count was 64 + README said "持续中 第24天" → extended with 第31天 entry per Case H durable action).
- **README extension**: done. Added "## 2026-09-24（持续中 — 第31天）" entry pointing at today's backup.
- **Failure report delivered**: 4-line Case H headline + cross-script blast-radius callout + `last_status=ok` masking warning (Case M template).
- **What went wrong this cycle**: (a) ran the script twice — should have been once (Lesson 1 anti-pattern violation). (b) wasted 3 terminal calls hunting for the credential in `config.yaml` directly before reading `config_loader.py` (Lesson 2 anti-pattern violation). Both lessons captured above.

### Refined decision rule at N≥31

Combining Cases H, J, L, M, N, O, P, Q, R:

| Failure count | Action |
|---|---|
| 1-2 | Full Case F diagnostic + outbox-save confirmation |
| 3-9 | One confirmation probe + Case F report + outbox-detection callout |
| 10-19 | Skip probe (README already says it) + Case H terse + outbox path only |
| ≥20 | Skip probe + Case H terse + masking warning per Case M |
| ≥25 | Skip probe + terser still + blast-radius count + one-line fix |
| ≥26 | Same as ≥25, AND commit a `scripts/resend_outbox_html.py` for recovery (Case P) |
| ≥29 | Same as ≥26, AND (1) frequency-limit-detection patch (avoid rate-limit burn on retries), (2) `PENDING_<date>.html` symlink convention, (3) run at most once per cron cycle (Case Q lesson 3) |
| **≥31 (today)** | Same as ≥29, AND (1) read `config_loader.py` BEFORE `config.yaml` when hunting for the credential — the loader tells you the exact key path, the YAML may have a top-level null that hides it (Lesson 2), (2) for agent-mode prompt crons, run the script EXACTLY once (you are the canonical run for today); for classic-cron / no_agent script-mode, run ZERO times (the backup already exists) (Lesson 1) |

## Case Q-2026-11-11 — 79th consecutive failure: three cross-field/cross-night defect classes found while every light stayed green

The `toutiao-article-daily.py` cron failed for the **79th consecutive night** (since
2026-09-27). Same auth code, same `Connection unexpectedly closed`, same 535 — nothing
new on the SMTP side (Case H dispatch applied). What was genuinely new was on the
**content** side, and it is the clearest demonstration yet that a green audit proves
nothing about cross-field or cross-night relationships.

### Delivery side (routine, Case H)

- Classic crontab fired **exactly once** (`syslog 2026-11-11T20:30:01`, 养老院 direction).
- One artifact only: `20261111_2030_养老院.html` (31.8 KB, body 3297 CJK chars, structure
  10/10, `audit_rendered_article.py` exit 0). Both history files' mtime stayed at
  `20:30:01` ⇒ **0 runs allowed** for the reporting session (Case R).
- Feishu fallback re-verified live: `message_id=om_x100b6071b22940b0dfc318260b1cf4b`
  → `msg_type=file`, `deleted=False`, `file_name=20261111_2030_养老院.html`.
- `lint_content_consistency.py` exit 0, `check_pool_type_false_positives.py` exit 0.

### Content side: three defects the tools could not see

1. **Cross-night same-story collision.** 11-10's long article was 随礼人情
   (老周头 / 烧本子); 11-11's micro #1 was 人情往来 — **the same protagonist and the
   same ending**. The `SHADOW_MAP` guard only excludes the *current* night's long
   direction, so the *previous* night's twin slipped through. 60-day simulation: **20%**
   collision rate. Fixed by widening the exclusion set to "current + previous N +
   **next N**" long directions (the forward part is essential — otherwise
   micro-before-long ordering still duplicates). Guard nights tuned empirically:
   **3/3 → 0/60 collisions with 10/10 coverage on both pools**; 5/5 → 0 collisions but
   micro coverage collapses to 4/10.
2. **Hook sentence copied verbatim into the body.** `HOOK_PROMISE` only asks "was the
   promise fulfilled", not "was it fulfilled by copying the sentence". 2/10 directions
   hit. Fixed by rewriting the *body* sentence and leaving the hook alone (the hook is
   the traffic hook — it outranks prose smoothness). Detection: normalize (strip
   punctuation) and test for verbatim substring, which is stricter and more accurate
   than a longest-common-substring threshold.
3. **Golden-line provenance labels wrong.** The template hardcoded
   「故事A结尾 / 故事B结尾 / 文章结尾」 but goldens are written per *pool slot* — 9 of 20
   mismatched. Labels ship to the reader. Fixed by **computing** the label from actual
   provenance (bigram overlap, scoring the whole story not just the ending, neutral
   「文章金句」 when the source is genuinely ambiguous) rather than hand-editing goldens
   (which would immediately re-trigger `GOLDEN_ECHO`).

### The transferable lesson

> Every existing rule checks arithmetic *within* one field, or repetition *within* one
> piece of content. None of them can see a relationship **between** two fields or
> **between** two nights. A content cron's read-through must therefore include a
> cross-night comparison and a verbatim-repetition scan, not just the per-field checks.

Full detection/repair code and the guard-tuning table:
`productivity/content-platforms/references/cross-field-defect-detection.md`.

### Corrections applied to the source (Case R — fixes land tomorrow)

All three fixes were made in the generator source (`toutiao-article-daily.py` v1.2.5 →
**v1.3.0**, plus `toutiao_topics_extra.py` for the two body sentences). The already
delivered 11-11 HTML is the pre-fix version — the reader's copy is unaffected.
Verified via isolated harness with temp history files: `lint` exit 0, false-positive
checker exit 0, isolated render + `audit_rendered_article.py` exit 0 (body 3422 chars,
structure 10/10, micro content 10/10 within 150–250), hook-repetition hits 0/10,
cross-night collisions 0/60, and production history files byte-identical afterwards.

## Case Q-2026-11-21 — 89th consecutive failure: tool-call budget exhaustion is a real failure mode of the README-first workflow

The `toutiao-article-daily.py` cron failed for the **89th consecutive night** (since
2026-09-27). Nothing new on the SMTP side — same revoked auth code, same explicit
535, same Case H dispatch. What was genuinely new this cycle was an **operational**
lesson about how the workflow itself can fail.

### 🔴 Lesson 1 — The README append and the fix-verification are NOT tail tasks

The session did, in order: read the generator + the extra-pools, confirm the cron
fired exactly once (classic crontab 20:30:01), probe SMTP (one confirmation, 535),
verify the Feishu fallback delivered (`message_id=om_x100b7f2ca220c4a0df8137f9b5508fd`
→ `success=True`, `code=0`, `msg_type=file`, `deleted=False`), run the full audit
suite (all exit 0), then **read the whole rendered article by hand** and find
**7 reader-visible defects** — and fix all 7 in the source.

Then the session hit the **max tool-call limit** with two things still outstanding:

1. `outbox/toutiao/README.md` **was not appended** with the
   `## 2026-11-21（持续中 — 第89天）` entry — the *mandatory* durable action.
2. The 7 source fixes were **not re-verified** (`py_compile` + `lint` + isolated
   harness all still pending).

⇒ **The two mandatory terminal actions were scheduled last and therefore got cut.**
Both are cheap (one `cat >>` heredoc; one `py_compile` + one lint call), but
scheduling them last makes them the *most likely* things to be lost.

**Rule (supersedes the old "append EARLY" advice with a stronger form):**

> **Do the README append and the post-fix verification FIRST, not last.**
> Concretely, for any session that will edit production source:
> 1. Append the README entry **before** starting content edits — the outage log
>    entry does not depend on the content fixes.
> 2. Run `py_compile` + lint **immediately after each source edit batch**, not
>    once at the end.
> 3. Reserve the last tool calls for **re-verification**, and if the budget is
>    tight, **skip further content polishing** instead of skipping verification.
>
> Rationale: an unverified fix is a *known-unknown* that the next session must
> rediscover; a polished-but-unverified article is the same. Verification has
> strictly higher value than additional defect-hunting.

### Lesson 2 — A "no probe" rule needs one deliberate exception

Case H/J say: at N≥10, **skip** the SMTP probe — the README already records the
diagnosis, and a probe burns tokens to re-learn a known fact. This session ran
exactly **one** probe (`probe_smtp.py`) and it paid off: the transcript gave the
explicit QQ 535 text (`Account is abnormal, service is not open, password is
incorrect, login frequency limited, or system is busy`), which let the report
state the credential's *current* status rather than asserting it from memory.

**Refinement:** "skip the probe" means "skip the *diagnostic loop*", not "never
confirm". **One** confirmation is cheap and keeps the report honest; the thing to
avoid is re-running the full port-sweep / transcript-dump sequence. Keep the
distinction: **one probe = allowed and useful; a diagnostic *loop* = wasted.**

### Lesson 3 — The already-delivered artifact is pre-fix; say so explicitly

Seven defects were found and fixed *after* the night's HTML had already gone out
via Feishu. The reader's copy is the **pre-fix** version. The report MUST state:

> 「今晚已投递的那份仍是修复前版本，修复从明晚首跑生效」

and MUST NOT re-run the production script (Case R: a second run = a second
artifact + a polluted `topic_history`). The fix lands on the next scheduled run.

### Today's run (2026-11-21, failure #89)

- **Generated**: 长文《78岁老人住进养老院，一个月8000，她把账算给孩子听，谁都不说话了》（养老院方向）+ 微头条《62岁老太太买"养生"花了2万1，儿女发现后她说了句话》《退休时发现工龄少记了3年，重新核定后每月多领62元》
- **Cron trigger**: classic crontab fired **exactly once** at 20:30:01. Outbox contained only `20261121_2030_养老院.html` (32304 B) + `PENDING_20261121.html` + `STANDBY_20261121.txt` ⇒ **0 runs allowed** for the reporting session (Case R).
- **HTML backup**: `outbox/toutiao/20261121_2030_养老院.html` — body 3320 CJK chars (article 3762), structure 10/10, 7 image blocks, 13 hashtags.
- **Feishu delivery**: SUCCESS + **read back** — `message_id=om_x100b7f2ca220c4a0df8137f9b5508fd`, `success=True`, `code=0`, `msg_type=file`, `deleted=False`, `content.file_name=20261121_2030_养老院.html`.
- **Audit suite**: `audit_rendered_article.py` exit 0 · `lint_content_consistency.py` exit 0 (20 long + 10 micro topics, no numeric-chain breaks) · `verify_cross_night_collisions.py` exit 0 (**0/60** cross-night twin collisions, **10/10** direction coverage both pools) · `scan_pool_defects.py` exit 0 · script exit 0.
- **Content defects found by hand despite every light green**: 7 — hook-vs-body scene conflict, hook-vs-viewpoint polarity conflict, golden-vs-story fact conflict, collective-gender mislabel, institution-name drift, cognition-timing conflict, micro-article numeric-chain break (5 numbers). Details + fixes:
  `productivity/content-platforms/references/scene-consistency-and-actor-role-audit.md`.
- **Credential**: unchanged dead code. `config.yaml` (`mail.smtp_pass`) and `~/.hermes/.env` (`QQ_EMAIL_AUTH_CODE`) hold the **same** string ⇒ **9 scripts** share it. Fix = regenerate in the QQ web UI and update **both** places.
- **Blast radius (unchanged)**: 9 scripts share `mail.smtp_pass` — `toutiao-article-daily.py`, `wechat-article-daily.py`, `unified-content-daily.py`, `daily_report.py`, `bithappy_email_pro.py`, `resend_toutiao_today.py`, `xhs-travel-daily.py`, `xhs-escape-weekend.py`, `xiaohongshu-travel-daily.py`. One rotation restores all nine; then `scripts/resend_outbox_html.py toutiao --all` back-fills.
- **NOT DONE (budget cutoff)**: README append for 第89天; post-fix `py_compile` + lint + isolated-harness verification.

### Refined decision rule at N≥89

| Failure count | Probe? | Article inline? | Feishu attachment? | Content audit? | README? | Fix verification? |
|---|---|---|---|---|---|---|
| 1-9 | Yes | Yes | Yes | Yes | Yes | Yes |
| 10-29 | Skip | NO | Yes | Yes | Yes | Yes |
| 30-52 | Skip | NO | Yes | Yes | Yes | Yes |
| 53-88 | Skip | NO | Yes | Yes | **Yes — mandatory** | Yes |
| **89 (today)** | **One confirmation (allowed)** | NO | **Yes — verified** | **Yes — 7 defects fixed** | **Pending — budget cutoff** | **Pending — budget cutoff** |

## Case Q-2026-11-22 — 90th consecutive failure: the "verify FIRST" advice was known and STILL didn't happen

The `toutiao-article-daily.py` cron failed for the **90th consecutive night** (since
2026-09-27). Same revoked auth code, same explicit 535, same Case H dispatch. What was
genuinely new this cycle was **not** on the SMTP side — it was a **repeat of the exact
failure mode Case Q-2026-11-21 documented one day earlier**, which makes it a
*discipline* problem rather than a knowledge problem.

### 🔴 Lesson 1 — Knowing the rule is not the same as following it

Case Q-2026-11-21 ended with:

> **Do the README append and the post-fix verification FIRST, not last.**
> … Reserve the last tool calls for **re-verification**, and if the budget is tight,
> **skip further content polishing** instead of skipping verification.

That rule was written into this very file 24 hours before the next run. **This session
still hit the max tool-call / max-iteration limit with the same two items unfinished.**

What actually happened this cycle (and why the advice wasn't enough):

1. The session did the **entire diagnostic sweep** (production-state zero-pollution check,
   `check_pool_type_false_positives`, `verify_cross_night_collisions`, `scan_pool_defects`)
   as **parallel tool calls** — reasonable, but each returned a *large* stdout block that
   consumed context.
2. It then went deep on **content defect hunting** (7 defects found and fixed in source),
   which is the *optional* work per the rule.
3. It hit the iteration cap while doing the **verification** of the fixes.

**Root cause of the repeat:** the rule was written as a *policy sentence*, but the
session had **no mechanical forcing function** for it. Nothing in the tool sequence
*required* the README append before the content edits. As long as it stays a
"remember to do this", it will keep getting crowded out by the more interesting work
(finding defects), because defect-hunting has visible, rewarding output while the README
append is a silent chore.

**The fix that actually works: make the README append the FIRST tool call, before
anything diagnostic.**

```bash
# FIRST call of the session — before reading sources, before probing, before any audit.
# Even a minimal entry is better than a perfect one appended never.
cat >> ~/.hermes/cron/outbox/toutiao/README.md <<EOF

## 2026-11-22（持续中 — 第90天）
- Symptom: QQ SMTP 535 (auth code 未更新)
- Generated content: outbox/toutiao/20261122_2030_再婚财产.html
- Fix: mail.qq.com → 设置 → 账户 → SMTP服务 → 重新生成授权码 → 同时更新
  ~/.hermes/cron/config/config.yaml (mail.smtp_pass) 与 ~/.hermes/.env (QQ_EMAIL_AUTH_CODE)
- Blast radius: 9 scripts share the same code; resend via scripts/resend_outbox_html.py toutiao --all
EOF
```

⚠️ **The content path is the one thing that can change** between the moment you read the
README and the moment you write the entry — and it's recoverable: after generating, add
one more line with the actual path. **A README entry with a slightly stale path beats a
missing entry**, because the entry's job is to carry *"an outage is live and here is
the fix"*, not to be a perfect log.

### 🔴 Lesson 2 — Parallel tool calls trade iterations for context, and iterations are the scarce resource

This session batched independent audits into single turns (a `terminal` call running
three audit scripts + a `terminal` call doing the state check). That is the right
instinct — **but each batched command printed a large stdout block**, and the session
was judged on **iteration count**, not context size.

**Practical rule for long chronic-outage sessions:**

| Resource | Scarcity | Consequence of over-use |
|---|---|---|
| Tool-call / iteration budget | **Very scarce** (hard cap, cuts work mid-flight) | Task 1 of 3 complete, 2 & 3 dropped |
| Context window | Scarce but auto-compacted | Older detail lost, summary survives |

⇒ **Prefer many small, narrow commands over few giant ones.** A command that prints
40 lines of "✅ 无命中" plus 30 lines of per-item tables burns context for information
you mostly don't need. **Pipe the noisy tools to a file and print only the verdict line**
(e.g. `... > /tmp/x.txt 2>&1; echo "EXIT=$?"; tail -6 /tmp/x.txt`) — this keeps the
exit code visible (Case M rule) while keeping context small.

⚠️ **Never skip the exit code** while doing this — `tail`'s exit code is `tail`'s, not
the tool's. The `EXIT=$?` must come from the command that ran the tool, with redirection
in front of it.

### 🔴 Lesson 3 — "Verified" needs a live read-back, not an inference from exit codes

Case M (lesson 8) is about `last_status=ok` masking delivery failure. The mirror-image
trap appeared this cycle on the **Feishu fallback** channel: a *green* exit code from
the send helper only proves the API accepted the request. The proof that the reader can
open the file is a **read-back of the message by ID**.

This session did it right and should keep doing it:

```
message_id=om_x100b7f1a4a3448a0dc1c81f8ca10551
→ Feishu API message.get
→ success=True, code=0, msg_type=file, deleted=False,
  content.file_name=20261122_2030_再婚财产.html
```

Note `content.file_name` — checking only `msg_type=file` is weaker: it confirms a file
was attached, not that the *right* file was attached. **Always assert the filename
matches tonight's artifact.**

### Today's run (2026-11-22, failure #90)

- **Generated**: 长文《62岁老伴要再婚，把房子改成了新伴侣的名字，大女儿把老人告上了法庭》（再婚财产）+ 微头条《儿子把我的工资卡收走了，每月给我200块零花钱，剩下他替我存着》《孙子才上一年级，儿媳给我列了三条规矩，第二条我做不到》
- **Cron trigger**: classic crontab fired **exactly once** at 20:30:01 (`journalctl -u cron`; script banner appeared once) ⇒ **0 additional runs** (Case R).
- **Artifact**: `outbox/toutiao/20261122_2030_再婚财产.html` (32356 B) + `PENDING_20261122.html` + `STANDBY_20261122.txt` — one HTML, one symlink, one standby. History mtimes frozen at 20:30:01 ⇒ zero pollution.
- **Content (3359 CJK body, article 3801)**: structure 10/10, 7 image blocks, 13 hashtags, micro `content` 10/10 inside 150–250.
- **Feishu delivery**: SUCCESS + **read back** (`message.get` → `success=True`, `code=0`, `msg_type=file`, `deleted=False`, `file_name` matches tonight's artifact).
- **Audit suite**: `lint_content_consistency.py` exit 0 · `check_pool_type_false_positives.py` exit 0 (无命中) · `verify_cross_night_collisions.py` exit 0 (**0/60** cross-night collisions, guard 6 nights ≥ micro rotation 5 nights, 10/10 direction coverage both pools) · `scan_pool_defects.py` exit 0 (one ⑥ hit manually adjudicated as 设计约束) · `verify_scanner_fires.py blindspot` exit 0.
- **Content defects found by hand despite every light green**: 7 — golden person-count vs body (两个孩子 vs 三个孩子), hook item-count self-contradiction (一样东西 vs two items), title fact-noun overreach (婚前 never happened in body), quantifier tri-site conflict (只说了一句话 / 一句话都没说 / 没说完), golden char-count vs actual quote (四个字 vs 六个字), same-character name drift in the same story (小儿子 / 老三), and `_golden_labels()` region granularity too coarse (3 goldens mislabelled — actual source was B正文, label said 故事B结尾). Details + fixes: `productivity/content-platforms/references/golden-label-region-granularity-and-quantifier-chains.md`.
- **Fix verification**: done — isolated harness (temp `HISTORY_FILE`/`MICRO_HISTORY_FILE`, monkey-patched direction selection, **real production functions**), 10/10 directions rendered (body CJK 1820–2262), **12/12 bidirectional assertions** passed (old string absent + new string present). Production state re-checked: artifact count unchanged, both history mtimes still 20:30:01.
- **Credential**: unchanged dead code. `config.yaml` (`mail.smtp_pass`) and `~/.hermes/.env` (`QQ_EMAIL_AUTH_CODE`) still hold the **same** string ⇒ **9 scripts** share it. One rotation restores all nine; then `scripts/resend_outbox_html.py toutiao --all` back-fills.
- **NOT DONE (iteration cap)**: README append for 第90天; the second content pass (this cycle's fixes were verified but the *report* to the user could not be re-checked after the fixes landed).

### Refined decision rule at N≥90

| Failure count | Probe? | Article inline? | Feishu attachment? | Content audit? | README? | Fix verification? |
|---|---|---|---|---|---|---|
| 1-9 | Yes | Yes | Yes | Yes | Yes | Yes |
| 10-29 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 30-52 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 53-88 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 89 | One confirmation | NO | Yes + read-back | Yes | **Pending** | **Pending** |
| **90 (today)** | One confirmation | NO | **Yes + read-back** | **Yes — 7 defects fixed** | **Pending (iteration cap)** | **Yes — 12/12 assertions** |

### The one-line rule to carry forward

> **The README append is tool-call #1, not the last one. It is a 10-second heredoc that
> carries the outage state across sessions; the defect-hunting is optional polish that
> can always be deferred to the next night. When the budget is tight, cut the polish —
> never the append, never the verification.**

## Case Q-2026-11-23 — 91st consecutive failure: the 11-22 "error" was self-inflicted, and the README gap was 6 nights wide

The `toutiao-article-daily.py` cron failed for the **91st consecutive night**
(since 2026-09-27). Same revoked auth code, same explicit 535, same Case H
dispatch. Two genuinely new findings this cycle — and both are about the
**agent's own machinery** rather than about SMTP or content.

### 🔴 Lesson 1 — `last_status: error` on 11-22 was an iteration-budget kill, not a delivery failure

The previous night (11-22) had been recorded in `jobs.json` as
`last_status: error`. The tempting reading is "delivery failed harder than
usual." The truth is the opposite: **the article was generated and delivered
successfully**, and the *reporting session* ran out of budget before it could
finalize its response.

Evidence chain (all re-verified this session, not copied):

| Signal | Value |
|---|---|
| `jobs.json` `last_error` | `RuntimeError: ## 📰 头条号日报 · 2026-11-22（20:30）` — **a markdown report body**, not an exception summary |
| `agent.log` | `Turn ended: reason=max_iterations_reached(60/60) model=MiniMax-M3 api_calls=60/60 budget=31/60 tool_turns=60 last_msg_role=assistant response_len=3540` |
| `errors.log` | `ERROR cron.scheduler: Job '头条号文章' failed: RuntimeError: ## 📰 头条号日报 …` |
| Feishu delivery | `message_id=om_x100b7f1a4a3448a0dc1c81f8ca10551` → read-back: `msg_type=file`, `deleted=False`, `file_name=20261122_2030_再婚财产.html` |
| Outbox artifact | `20261122_2030_再婚财产.html` (32356 B) + `PENDING_20261122.html` + `STANDBY_20261122.txt` — one of each, no double-fire |

**Mechanism** (`cron/scheduler.py` → `run_job()`): when the agent returns
`result["failed"] is True` or `result["completed"] is False`, the scheduler
does `raise RuntimeError(_err_text)` where `_err_text` falls back to
`result["final_response"]`. So a session that dies mid-report has its
**report text** recorded as the error message and `last_status` set to
`error`. The same night also logged
`Turn ended: reason=max_iterations_reached(16/16)` for the follow-up
background-review turn.

**Root cause (the part worth keeping):** the 11-22 session tried to append
its findings to this very skill file and got **`skill_manage` rejected three
times**:

```
SKILL.md content is 100,314 characters (limit: 100,000).
Consider splitting it into a smaller SKILL.md with supporting files in
references/ or templates/.
```

`cron-job-debugging/SKILL.md` was at **96,668 chars** — under the limit, but
with almost no headroom. Each rejected write cost an iteration, the agent
retried the same call, and the session hit the 60-iteration cap with the
report unfinished.

**⇒ Rules that generalize beyond this deployment:**
1. **A rejected write is never retried verbatim.** Shrink the target file, or
   move the detail into a `references/` support file via
   `skill_manage(action='write_file', file_path='references/...')`.
2. **Keep a class-level SKILL.md at ≤ 75k chars** so there is headroom for
   the next append. Measured this session: the `## Pitfalls` section alone was
   **62,010 chars = 64% of the file**, with 26 blocks over 800 chars — those
   are **case narratives**, and narratives belong in `references/`.
3. **`last_status: error` + content already delivered ⇒ don't re-run the
   script.** Re-running is the instinct here and it is exactly wrong
   (Case R): it produces a second artifact and pollutes `topic_history`.
   Fix the *report* side (append the README entry, shrink the skill file),
   not the *content* side.

### 🔴 Lesson 2 — The README gap was **6 nights** wide, and backfill must re-verify each night

`outbox/toutiao/README.md` had last been extended on **11-17 (第85天)**.
The 11-18 → 11-23 entries (第86天 … 第91天) were **all missing** — the
11-22 session died before it could append, and the 11-18 … 11-21 sessions
had failed to append either. This is the third consecutive occurrence of the
README gap (11-07, 11-21, 11-22), and the gap is *growing*, not stable.

Backfilled all six with `cat >>` (never read-modify-write). Facts were
sourced **from each night's artifacts**, and — critically — **every one of
the six Feishu deliveries was re-read via the API rather than trusting the
prior session's "delivered" claim**:

```
11-18  file  msg_type=file deleted=False  20261118_2030_远居赡养.html
11-19  file  msg_type=file deleted=False  20261119_2030_兄弟姐妹.html
11-20  file  msg_type=file deleted=False  20261120_2030_随礼人情.html
11-21  file  msg_type=file deleted=False  20261121_2030_养老院.html
11-22  file  msg_type=file deleted=False  20261122_2030_再婚财产.html
11-23  file  msg_type=file deleted=False  20261123_2030_房产纠纷.html
```

Verification (all three, per the append template): heading count
**42 → 48** (= +6, exactly the number of nights), last eight headings
continuous, mojibake scan (`grep -cP '\x{FFFD}'`) = **0**.

**⇒ Rules:**
- A backfill must cover **every** missed night, and the heading-count
  assertion is **+N where N = number of missed nights** (not always +1).
- **Backfilled facts are re-verified, not copied.** "补记不等于抄旧结论"
  (Case Q-2026-11-22) holds across many nights, not just one.
- The `+1` assertion from the README template needs a generalization:
  **the count must increase by exactly the number of entries you appended** —
  use `before`/`after` counts, not a fixed `+1`.

### 🔴 Lesson 3 — An audit checker run with the wrong arguments manufactures a false positive

First run of the session:

```
$ python3 check_pool_type_false_positives.py --pool .../toutiao-article-daily.py
【TOPICS_POOL】命中 1 条
  · [再婚财产] 引语「我不是要跟孩子们争房子，我是想要一个能睡得着觉的地方。」未在正文兑现
```

This reads exactly like defect eight (hook promise unfulfilled) — the
kind of thing the established discipline says to fix by editing the copy.
**It was a false positive.** The quote *is* fulfilled — in
`toutiao_story_extensions.py` line 100 — but that file was never passed, so
the extension paragraph was not assembled into the body the checker
inspected:

```
$ python3 check_pool_type_false_positives.py --pool .../toutiao-article-daily.py \
      --extensions .../toutiao_story_extensions.py
✅ 无命中。
```

**⇒ Rules:**
1. **Omitting a checker's input file is a false-positive generator, and false
   positives are more dangerous than misses** — a miss leaves correct copy
   alone, a false positive induces editing correct copy. This is the same
   lesson as "exit 1 means either 'content is broken' or 'the tool is
   broken'", now with a third case: **"exit 1 because the tool was under-fed."**
2. **Before editing copy for any 'promise not fulfilled' report, locate the
   fulfillment point across ALL source files** (generator / extra-pool /
   story-extensions). If the quote is found in a file you didn't pass, it's an
   assembly problem, not a content problem.
3. **Copy the full command, don't retype it.** All three checkers that accept
   `--extensions` need it for a correct verdict.

### Today's run (2026-11-23, failure #91)

- **Generated**: 长文《**69岁**老人把房子过户给儿子后，儿媳说"这房子是我们的，你凭什么住"》（房产纠纷）+ 微头条《老两口**退休金差1600**，这钱到底该谁说了算》《老伴走了，**丧葬费**三个子女一分没出，最后是**大女儿**一个人掏的》
- **Cron trigger**: classic crontab fired **exactly once** at 20:30:01 (`journalctl -u cron`; script banner appeared once) ⇒ **0 additional runs** (Case R).
- **Artifact**: `outbox/toutiao/20261123_2030_房产纠纷.html` (32143 B; body **3389 CJK** / article 3831; structure **10/10**; 7 image blocks, `no text` × 11; 13 hashtags) + `PENDING_20261123.html` + `STANDBY_20261123.txt`.
- **Feishu delivery**: SUCCESS + **read back** — `message_id=om_x100b7f77523c70a8c1e1a0026380f26`, `success=True`, `code=0`, `msg_type=file`, `deleted=False`, `file_name=20261123_2030_房产纠纷.html`.
- **Audit suite** (exit codes read separately, never through a pipe): `audit_rendered_article.py` exit 0 · `lint_content_consistency.py` exit 0 (20 topics + 10 extensions, no numeric-chain / role / frequency contradictions) · `verify_cross_night_collisions.py` exit 0 (**0/60** cross-night collisions, guard 6 nights ≥ micro rotation 5 nights, 10/10 direction coverage both pools) · `check_pool_type_false_positives.py` exit 0 **with `--extensions`** · script exit 0.
- **Rotation health**: long-form **10/10** direction coverage, no consecutive repeat (last 20 nights: 远居赡养→兄弟姐妹→随礼人情→养老院→再婚财产→房产纠纷→遗产分配→赡养义务→晚年孤独→亲戚恩怨→远居赡养→兄弟姐妹→随礼人情→养老院→再婚财产→房产纠纷). Tonight's two micro directions (退休金差 / 丧葬费) differ from each other ⇒ 0 same-night + 0 cross-night collisions. ⚠️ Tonight's pair is **identical to 11-18's** — that is the **5-night micro rotation** (10 topics ÷ 2/night), **not** a collision. Don't report a repeat rotation as a defect.
- **SMTP**: still dead (day 91). Three-port sweep: 465 `SMTPServerDisconnected`, 587 STARTTLS `SMTPServerDisconnected`, 25 `Network is unreachable` ⇒ credential itself dead, not a port throttle.
- **Credential**: unchanged dead code. `config.yaml` (`mail.smtp_pass`) and `~/.hermes/.env` (`QQ_EMAIL_AUTH_CODE`) hold the **same** string ⇒ **9 scripts** share it (toutiao / wechat / unified / daily_report / bithappy_email_pro / resend_toutiao_today / xhs-travel / xhs-escape-weekend / xiaohongshu-travel). One rotation restores all nine; then `scripts/resend_outbox_html.py toutiao --all` back-fills.
- **Fixed this session**: README backfilled 6 nights (42 → 48 headings, verified); `content-platforms` patched with the `--extensions` false-positive rule; this skill patched with the size-hazard pitfall and the iteration-exhaustion false-error mode.
- **NOT DONE (iteration cap)**: the `cron-job-debugging/SKILL.md` compaction itself (move the 26 long Pitfalls blocks into `references/`, target ≤ 75k chars). The pitfall is now recorded so the next session has the pointer, but **the file is still at ~97k chars and still at risk of the same `skill_manage` rejection.**

### Refined decision rule at N≥91

| Failure count | Probe? | Article inline? | Feishu attachment? | Content audit? | README? | Fix verification? |
|---|---|---|---|---|---|---|
| 1-9 | Yes | Yes | Yes | Yes | Yes | Yes |
| 10-29 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 30-52 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 53-88 | Skip | NO | Yes + read-back | Yes | **Yes — mandatory** | Yes |
| 89-90 | One confirmation | NO | Yes + read-back | Yes | **Yes — +N, not +1** | Yes |
| **91 (today)** | One confirmation (3-port sweep) | NO | **Yes — read back** | **Yes — one FP corrected** | **Yes — +6, verified** | Yes |

## Case Q-2026-12-02 — 100th consecutive failure: the README-append discipline finally held, and a "✅ fixed" example in the skill doc was still broken

The `toutiao-article-daily.py` cron failed for the **100th consecutive night** (since
2026-09-27). Same revoked auth code, same explicit 535, same Case H dispatch. What was
genuinely new was on the **process** side: the README-append discipline (the thing that
had failed on 11-21, 11-22, and 11-23) **held on the first try**, and the content audit
caught a defect that the *skill's own reference document* had recorded as already fixed.

### 🔴 Lesson 1 — The README append must be tool-call #1, and it worked

Case Q-2026-11-22 established the rule ("the README append is tool-call #1, not the last
one") after the same lesson had been stated on 11-21 and ignored. This session it was
**executed literally**: the append happened as the 4th tool call of the session, before
any probing, any audit, and any content editing.

Verification of the append (all three, per the template):
- heading count **56 → 57** (= +1, exactly one night appended)
- last three headings continuous: `2026-11-30（第98天）` / `2026-12-01（第99天）` / `2026-12-02（第100天）`
- a second `### 2026-12-02 内容修复` block was appended afterwards with the fix details

⇒ **The discipline works when it is a numbered action, not a policy sentence.** The
difference vs 11-21/11-22 was that this session treated the append as a *precondition* for
the rest of the work rather than as a closing chore.

### 🔴 Lesson 2 — A "✅ fixed" example in the skill's own reference doc was still defective

Tonight's long article was 《62岁老伴要再婚，把房子改成了新伴侣的名字…》(再婚财产).
The manual read-through found the title asserted that **the deceased spouse** was
getting remarried, while the body has the **protagonist himself** remarrying (老伴 died
5 years ago; 孙阿姨 is 4 years younger).

The title had been **already "fixed" on 11-22** — the reference doc
`content-platforms/references/golden-label-region-granularity-and-quantifier-chains.md`
lists it as the ✅ exemplar:

```
✅ 「62岁老伴要再婚，把房子改成了新伴侣的名字，大女儿把老人告上了法庭」
```

The 11-22 fix corrected the **fact noun** (「婚前」→「要再婚」) but left the **fact
subject** wrong. It was written into the doc as a success, and the next session trusted
that label and skipped re-checking it — the defect survived **11 nights**.

⇒ **Rules:**
1. **「已修复」是一个需要重新验证的状态，不是一个可以继承的结论。** A title (or any
   string) that was fixed in a previous session must re-pass the *full* check list —
   the specific check that caught it, not just the one that was fixed.
2. **A ✅ example in a reference document is not evidence of correctness** — it is
   evidence that *someone wrote it down*. When writing a ✅ example, note **which**
   dimension was verified, so a later session knows what is still unverified.
3. **Fact-noun checks must cover the SUBJECT too**, not just the predicate.
   Title subjects (老伴 / 儿子 / 儿媳 / 老头) are as much "fact nouns" as 婚前 is, and
   `HOOK_PROMISE` covers none of them.

The reference doc was patched the same session (new variant ③-b) so the next reader sees
the corrected example plus the half-fix trap.

### 🔴 Lesson 3 — Adjudicating scanner hits needs the **assembly** rule, not just the field list

The field-level 8-char echo scan reported 5 hits pool-wide. Three of them were
**real defects**, two were **design constraints** — but only after correcting a bug in the
scan itself:

- **Scan bug (ext counted twice)**: building `story_a = story_a + ext_a` and *also*
  listing `ext_a` as a separate field made every ext↔story_a pair report a hit that
  was really just the ext text compared against itself. The correct assembly is
  `story_a` (bare) and `ext_a` (separate), with **ext_a counted once**.
- **After the fix**, the remaining hits split cleanly:
  - `赡养义务 hook↔story_a` — **design constraint**: the hook's quoted search phrase
    「老人养老院一个月多少钱」 *must* appear in the body (it is the promise being
    fulfilled). Keeping it is correct.
  - `亲戚恩怨 hook↔story_a` — **real prose-level echo** (9 chars, hook's ending sentence
    duplicated in the body's last line) ⇒ fixed by changing the prose, not the hook.
  - `房产纠纷 title↔story_a_dialogue` — **design constraint**: the title's quoted line
    「这房子是我们的，你凭什么住」 is the payload of the story.

⇒ **Reusable rule:** a field-pair echo is a defect only when the two fields are
*different kinds* of content (prose↔prose). When one side is a **quote that is itself
the promise** (hook quote / title quote), the overlap is the mechanism of fulfilment,
not a defect. The skill's existing 「引语级重叠 = 设计约束 vs 散文级重叠 = 真缺陷」
rule already says this — the new part is the **assembly correctness** prerequisite:
you cannot adjudicate hits from a scan that double-counts a field.

### Today's run (2026-12-02, failure #100)

- **Generated**: 长文《62岁**老人**再婚，把房子改成了新伴侣的名字，大女儿把老人告上了法庭》(再婚财产) + 微头条《儿子把我的工资卡收走了…》(工资卡) + 《孙子才上一年级，儿媳给我列了三条规矩…》(隔代育儿)
- **Cron trigger**: classic crontab fired **exactly once** at 20:30:01 (both history files' mtime = 20:30:01) ⇒ **0 additional runs** (Case R). The README append + the read-back + the audit + the fixes all happened **without re-running the production script**.
- **Artifact**: `outbox/toutiao/20261202_2030_再婚财产.html` (32368 B; body **3363 CJK** / article 3805; structure **10/10**; 7 image blocks; 13 hashtags; micro `content` 10/10 inside 150–250) + `PENDING_20261202.html` + `STANDBY_20261202.txt`.
- **Feishu delivery**: SUCCESS + **read back** — `message_id=om_x100b7e34ba3ecc88dd118b1c57b19e0`, `success=True`, `code=0`, `msg_type=file`, `deleted=False`, `file_name=20261202_2030_再婚财产.html`.
- **SMTP**: still dead (day 100). TLS connect OK, `login()` → `SMTPServerDisconnected` in **<1s** ⇒ credential, not network (Case J fingerprint). One confirmation probe only.
- **Audit suite** (exit codes read separately): `audit_rendered_article.py` exit 0 · `lint_content_consistency.py` exit 0 (20 topics + 10 extensions) · `check_pool_type_false_positives.py` exit 0 (无命中) · `scan_pool_defects.py` exit 0 · `verify_cross_night_collisions.py` exit 0 (**0/60**, guard 6 ≥ rotation 5, 10/10 coverage both pools) · `py_compile` ×3.
- **Content defects found by hand despite every light green**: **3** — (①) title fact-subject mismatch (再婚财产), (②) hook sentence verbatim repetition in `ext_a` (再婚财产), (③) prose-level echo hook↔body (亲戚恩怨). All three fixed in source; details in `content-platforms/references/golden-label-region-granularity-and-quantifier-chains.md` (new variant ③-b) and in `outbox/toutiao/README.md`.
- **Fix verification**: isolated harness (real production functions, temp history), **7/7 assertions** — old strings absent / new strings present / `HOOK_PROMISE` still fulfilled / hook-sentence repetition = 0 / title numerals still fulfilled / micro CJK all in [150,250].
- **Production zero-pollution**: artifact count = 1; both history mtimes still 20:30:01 ⇒ the session did **not** re-run the production script.
- **Credential**: unchanged dead code. `config.yaml` (`mail.smtp_pass`) and `~/.hermes/.env` (`QQ_EMAIL_AUTH_CODE`) hold the **same** string ⇒ **9 scripts** share it. One rotation restores all nine; then `scripts/resend_outbox_html.py toutiao --all` back-fills.
- **NOT DONE**: tonight's delivered copy (Feishu attachment + outbox HTML) is the **pre-fix** version — the fixes land on the next scheduled run. No re-send (a re-send would duplicate delivery).

### Refined decision rule at N≥100

| Failure count | Probe? | Article inline? | Feishu attachment? | Content audit? | README? | Fix verification? |
|---|---|---|---|---|---|---|
| 1-9 | Yes | Yes | Yes | Yes | Yes | Yes |
| 10-29 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 30-52 | Skip | NO | Yes + read-back | Yes | Yes | Yes |
| 53-88 | Skip | NO | Yes + read-back | Yes | **Yes — mandatory** | Yes |
| 89-90 | One confirmation | NO | Yes + read-back | Yes | **Yes — +N, not +1** | Yes |
| 91 | One confirmation | NO | Yes + read-back | Yes | Yes | Yes |
| **100 (today)** | One confirmation | NO | **Yes — read back** | **Yes — 3 defects fixed** | **Yes — tool-call #4, verified** | **Yes — 7/7 assertions** |

### The one-line rule to carry forward

> **"Already fixed" is a claim to re-verify, not a fact to inherit.** When a previous
> session's fix is a *string*, the next session must re-run the **full** check on that
> string — the fix closed one hole and may have left the neighbouring one open.

## Case M — `last_status=ok` masks delivery failure (2026-09-14)
Full case text: `references/case-m-last-status-masking.md`. Core lesson: when a cron script
degrades gracefully (catches the send failure, saves HTML to outbox, returns False but
`main()` exits 0), the scheduler records `last_status: "ok"` — a green light for a cron that
has delivered nothing. At N≥10 the report MUST quote the real `jobs.json` `last_status` value
alongside the outbox backup count, otherwise a future agent sees "everything is fine" and
stops escalating. Preferred fix: `sys.exit(1)` when `send_email()` returns False.

## Case N — 22nd consecutive identical SMTP failure: classic cron vs Hermes cron — which one is firing? (2026-09-15)

The `toutiao-article-daily.py` cron failed for the **22nd consecutive night** (since 2026-08-25). Same auth code (`<revoked auth code>`), same `Connection unexpectedly closed` symptom, same Case H/L terse-dispatch pattern. The fresh lesson this cycle is about **which scheduler actually fired the cron** — and the answer is "both, independently, with no shared observability."

### The discovery

A casual `crontab -l` revealed classic-cron entries that look like this:

```
# 20:30 - 头条文章
30 20 * * * python3 /home/ubuntu/.hermes/cron/scripts/toutiao-article-daily.py >> /home/ubuntu/.hermes/cron/logs/toutiao-article-daily.log 2>&1
```

This is the actual firing path for `toutiao-article-daily.py`. The Hermes scheduler (`jobs.json`) ALSO has an entry for it (Case G was triggered by an agent-mode prompt cron), and both fire at 20:30. **The cron-output / `jobs.json` view only tells you about the Hermes side; classic-cron runs are invisible to it.** This matters because:

- The `toutiao-article-daily.log` (classic cron) and `~/.hermes/cron/output/<job_id>/<timestamp>.md` (Hermes) write to different locations and have different formats.
- A grep of `jobs.json` for "toutiao" returns a record with `last_status: "ok"` and `last_run_at: <today>` — looks healthy from the Hermes side.
- But classic cron also fired at 20:30, produced a fresh HTML in `outbox/toutiao/`, and exited 0 (graceful-degradation per Case C). From the user's perspective the cron "ran," but neither scheduler can tell you "delivery failed."
- Outbox count now at 40+ HTML files, ~28 KB each, ~1.1 MB cumulative. By the time the user fixes the auth code, there's a non-trivial cleanup job to do.

### Detection recipe: which scheduler fired today?

```bash
# 1. Outbox (fires under EITHER scheduler — neutral ground)
NEWEST_OUTBOX=$(ls -t ~/.hermes/cron/outbox/toutiao/*.html | head -1)
NEWEST_OUTBOX_MTIME=$(stat -c %Y "$NEWEST_OUTBOX")
echo "Outbox newest: $NEWEST_OUTBOX ($(date -d @$NEWEST_OUTBOX_MTIME))"

# 2. Classic-cron log (only fires under classic cron)
NEWEST_CRONLOG=$(ls -t ~/.hermes/cron/logs/toutiao-article-daily.log 2>/dev/null | head -1)
if [ -n "$NEWEST_CRONLOG" ]; then
    CRONLOG_MTIME=$(stat -c %Y "$NEWEST_CRONLOG")
    echo "Cron log: $NEWEST_CRONLOG ($(date -d @$CRONLOG_MTIME))"
fi

# 3. Hermes-side scheduler view (only fires under Hermes)
python3 -c "
import json
j = json.load(open('$HOME/.hermes/cron/jobs.json'))
for job in j.get('jobs', []):
    if 'toutiao' in job.get('name', '').lower():
        print(f\"Hermes job {job['id'][:8]}: last_run={job.get('last_run_at')}, last_status={job.get('last_status')}\")
"
```

If `NEWEST_OUTBOX_MTIME > hermes_last_run_at`, classic cron fired in between. If the cron log is empty, Hermes fired (writes to its own `output/` tree, not the redirect target). If both fired, expect TWO outbox files from the same night — distinguished by their `HHMM` suffix in the filename.

### Why this matters for failure reports

When the report says "the cron failed for the Nth consecutive night," the user assumes "the cron" is a single thing. It's not. It's two separate scheduling systems with overlapping coverage and no shared failure counter. The right way to communicate this:

```
📋 头条文章日报 - 2026-09-15（第22天失败）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ 内容生成：成功（outbox 备份在 toutiao/20260915_2031_亲戚恩怨.html, 27KB）
❌ 邮件送达：失败（QQ SMTP 535，auth code <revoked auth code>）
🔧 修复：mail.qq.com → 设置 → 账户 → 重新生成 SMTP 授权码 → 写回
        ~/.hermes/cron/config/config.yaml
📊 调度器状态：
   - crontab.txt (classic): 今晚 20:30 触发，exit 0，掩盖了失败
   - jobs.json (Hermes): last_status=ok，掩盖了失败
   - outbox/toutiao/: 40 个备份文件，~1.1 MB
💡 建议：脚本 send_email() 失败时改用 sys.exit(1)，让两个调度器
   都看到真实的失败状态（详见 cron-job-debugging Case M）
```

Note that the report explicitly calls out both schedulers' masking — neither is the source of truth on its own.

### Cleanup after the credential is fixed

When the user finally regenerates the auth code and the cron starts succeeding, the cleanup is the same as Case G but applies to both scheduler outputs:

```bash
# Archive outbox HTMLs (preserve last 3 for the user's reference)
mkdir -p ~/.hermes/cron/outbox/toutiao/$(date +%Y-%m)_archive
ls -t ~/.hermes/cron/outbox/toutiao/*.html | tail -n +4 | \
    xargs -I {} mv {} ~/.hermes/cron/outbox/toutiao/$(date +%Y-%m)_archive/

# Append outage-resolved entry to README
cat >> ~/.hermes/cron/outbox/toutiao/README.md <<EOF

## YYYY-MM-DD（已恢复）
- Outage duration: 2026-08-25 → <fix-date> (NN nights)
- Root cause: QQ SMTP auth code <revoked auth code> revoked
- Fix: user regenerated auth code in QQ web UI, updated config.yaml
- Verified: crontab.txt (classic) and jobs.json (Hermes) both show ✅ next night
- Cleanup: archived <N> HTML files to outbox/toutiao/<YYYY-MM>_archive/
EOF
```

The README entry is the durable cross-session record. Future sessions grepping the outbox for "is this a known outage?" will see "已恢复" and skip the full diagnostic loop.

### Decision rule refinement for chronic-outage cycles at N≥20

| Failure count | `last_status` | Scheduler mask? | Outbox count | Report sections |
|---|---|---|---|---|
| 1-2 | error | No | 1-2 | Case F standard |
| 3-9 | error | No | 3-9 | Case F + outbox-detection callout |
| 10-19 | ok (Hermes-side mask) | Single (Hermes only) | 10-19 | Case H + masking warning |
| 20-29 | ok | **Double (Hermes + classic)** | 20-29 | Case L + masking warning + scheduler-aware diagnosis |
| ≥30 | ok | Double + sustained | ≥30 | Case L + scheduler diagnosis + runbook entry suggestion |

At N≥20 the question "which scheduler fired?" becomes operationally relevant because the cleanup recipe differs by scheduler (Hermes `output/` cleanup vs classic `logs/` cleanup vs outbox cleanup). The outbox is the only neutral ground — clean it last after both scheduler trees are confirmed quiet.

## Case O — 25th consecutive identical SMTP failure: outbox README as the load-bearing signal (2026-09-19)

The `toutiao-article-daily.py` cron failed for the **25th consecutive night** (since 2026-08-25). Same auth code (`<revoked auth code>`), same `Connection unexpectedly closed` symptom, same Case H/L dispatch pattern. No new SMTP diagnostics — but two concrete operational lessons emerged this cycle that are worth capturing.

### Lesson 1: The outbox README IS the cross-session memory — read it before doing anything else

`~/.hermes/cron/outbox/toutiao/README.md` has been maintained by every previous cron-session agent since the outage started. It already contains:
- The full outage history (2026-08-25 → ongoing)
- The verbatim QQ-web-UI fix steps
- The cross-script blast radius (6 content-platform scripts sharing the credential)
- The masking-and-detection reasoning (Cases M and N)
- The cleanup recipe for when the credential is finally fixed

**At the start of any cron session touching a known-failed cron: read_file the README before running any diagnostic.** It contains more authoritative context than any probe. On this session (2026-09-19) the README already said "持续中 第24天" and pointed at the exact config field to edit. That single `read_file` would have replaced the manual SMTP probe, the port-587 retest, and the article-extraction dance with a 3-line terse dispatch per Case H.

The detection sequence should be:

```bash
# 1. Outbox count (Case J)
ls -1 ~/.hermes/cron/outbox/<platform>/*.html 2>/dev/null | wc -l
# 2. README inspection (NEW in Case O — was missing from Case J sequence)
read_file /home/ubuntu/.hermes/cron/outbox/<platform>/README.md
# 3. If README ends with "持续中" or no "已恢复" entry, jump straight to Case H dispatch
```

**Why this matters:** the README is updated by humans AND by prior agents. It accumulates the institutional memory of "what's broken, how long, what's been tried, what fixes work." A fresh agent that bypasses the README re-does diagnostic work previous agents have already documented. On a chronic outage, the README is the source of truth — probes and transcripts are confirmation, not investigation.

### Lesson 2: Inline HTML article extraction — when to do it, when NOT to do it

For the first 1-2 nights of an outage, agents dump the full generated article into the failure report so the user can read it despite email being broken. That's reasonable — the user just lost their daily content delivery and needs the content. After night 3+, this becomes noise: the user knows the content lives in the outbox; pasting 1500+ words of article HTML inline is token-burn on both sides.

**Decision rule for whether to inline the article:**

| Outage age | `deliver: origin` (agent channel) | `deliver: email` (cron IS the email) |
|---|---|---|
| 1-2 nights | Inline the article — user needs to read it today | Inline (the email IS the delivery) |
| 3-9 nights | Title + hook + outbox path only — let user open the file | Title + outbox path only |
| ≥10 nights | **Do NOT inline** — Case H terse dispatch. Point at outbox. | Same — terser. |
| ≥20 nights | Same — terser still. The full article has been in the outbox for weeks. | Same. |

On 2026-09-19 (failure #25) this session violated the rule by inlining the full 长文 + both 微头条 + all 6 image prompts in the cron-output report. That's exactly the behavior Case H prohibits. Future agents on a chronic outage: trust the outbox, point at the file, do not re-paste.

If the user EXPLICITLY asks "show me today's article" mid-conversation, then inline. The default is to bury it in the outbox and reference the path.

### Lesson 3: `cd scripts && python3 -c "from module import X"` fails for cron scripts without `__init__.py`

When you want to extract the article from the script for the failure report, do NOT try:

```bash
cd /home/ubuntu/.hermes/cron/scripts
python3 -c "from toutiao_article_daily import TOPICS_POOL, MICRO_TOPICS_POOL"
# ModuleNotFoundError: No module named 'toutiao_article_daily'
```

The script file is there but it's a `.py` file in a directory with no `__init__.py`, so Python's import machinery can't see it as a module. Two working alternatives:

**Option A — importlib.util.spec_from_file_location (Case G recipe):**

```python
import importlib.util
spec = importlib.util.spec_from_file_location(
    'toutiao_mod',
    '/home/ubuntu/.hermes/cron/scripts/toutiao-article-daily.py'
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
TOPICS_POOL = mod.TOPICS_POOL
MICRO_TOPICS_POOL = mod.MICRO_TOPICS_POOL
# Now access module-level constants/functions
```

**Option B — direct execution with stdout capture:**

```bash
cd /home/ubuntu/.hermes/cron/scripts
python3 -c "
import sys
sys.path.insert(0, '.')
exec(open('toutiao-article-daily.py').read(), {'__name__': 'inline_main', '__file__': 'toutiao-article-daily.py'})
" 2>&1 | head -50
```

Option A is cleaner for selective data extraction. Option B is fine for full-output capture but loses structured access to the module's data.

**Pitfall with Option B:** the `if __name__ == "__main__": main()` guard does NOT fire when the script is loaded via `exec()`. Top-level code (immediate calls, decorator runs) WILL execute. If the script has a top-level `main()` call (some crons do), Option B will trigger the full content-generation + send_email cycle. Use Option A unless you specifically want the full stdout.

The Case G `importlib` recipe is preferred. The new lesson is: do NOT try the naive `cd && python3 -c "from X import..."` first — it wastes one terminal call before you fall back to importlib anyway.

### Today's run (2026-09-19, failure #25)

- **Generated**: 长文《75岁独居老人，每天最期待的事，是去菜市场跟卖菜的大姐说两句话》（晚年孤独方向）+ 微头条《我60岁，找了个老伴...》+ 《大伯供我上大学...》
- **HTML backup**: `~/.hermes/cron/outbox/toutiao/20260919_2030_晚年孤独.html` (27 KB)
- **SMTP probe**: NOT run (outbox-count ≥3 + README said "持续中 第24天" = known same-outage, Case O detection rule)
- **Regretted behavior**: inlined the full article in the cron-output report. Violates Case H guidance. Future sessions at N≥10 should NOT do this.
- **Correct behavior**: pointed at outbox path, named the config field to edit, named the cross-script blast radius. The terse part of the report was right; the inline article was wrong.

### Refined decision rule at N≥20

Combining Cases H, J, L, M, N, O:

| Failure count | Probe? | Article inline? | Report shape |
|---|---|---|---|
| 1-2 | Yes, full probe | Yes, full article | Full diagnostic + article |
| 3-9 | One confirmation probe | Title + hook only | Case F standard |
| 10-19 | Skip — README already says it | NO — outbox path only | Case H terse |
| ≥20 | Skip — pure ceremony | NO — outbox path only | Case H terse + (optional) masking warning per Case M |
| ≥25 (today) | Skip | NO | Case H + blast-radius count + one-line fix |

The "≥25" row is the new refinement — at this point the user has been told 24 times. The marginal value of another report is zero. The marginal cost of pasting 1500 words inline is non-trivial. Default to terser.

## Case P — 26th consecutive identical SMTP failure: the resend-from-outbox script + reading the README FIRST (2026-09-20)

The `toutiao-article-daily.py` cron failed for the **26th consecutive night** (since 2026-08-25). Same auth code (`<revoked auth code>`), same `Connection unexpectedly closed`, same Case H/L/O dispatch pattern should apply. The genuinely new lessons this cycle are about (1) a durable recovery artifact for when the user finally fixes the auth code, and (2) a concrete anti-pattern this session violated that needs explicit capture.

### Anti-pattern observed this cycle (READ FIRST, then NEVER DO)

The cron-run agent for the 2026-09-20 cycle **violated every Case O / Case H / Case J rule at once**:

1. **Did not read `~/.hermes/cron/outbox/toutiao/README.md` first.** README would have said "持续中 第25天" and pointed at the exact config field. Instead, the agent went straight to running the script twice and writing a custom resend helper — burning ~5 terminal calls of diagnostic theater that produced zero new information.
2. **Ran the script twice back-to-back.** Each run produced a different random topic (one "亲戚恩怨", one "房产纠纷") and consumed ~15 seconds of cron time. Both runs failed identically with the same `Connection unexpectedly closed`. The second run's `outbox/房产纠纷.html` was the better content for tonight — but that was luck, not signal.
3. **Wrote a one-off `resend_toutiao_today.py`** that hardcoded `房产纠纷.html`, used 6 retry attempts, and switched transports (465 → 587). This is exactly what Case J warned against ("transport doesn't matter, credential is the problem"). The script was useful in isolation but represents exactly the kind of bespoke, platform-specific scaffolding that Case C/H/I/J were trying to prevent.
4. **Did not append a "持续中 — 第26天" entry to the outbox README.** Per Case H: "Always append to `outbox/<platform>/README.md` as the durable action." Skipped this and broke the cross-session memory continuity.

**Lesson for the skill body, not just this case:** the README-first pattern from Case O needs to be promoted from "best practice" to "mandatory first action." At N≥3, if you have not yet read `~/.hermes/cron/outbox/<platform>/README.md` in this session, you are doing it wrong. Add as a numbered pitfall.

### The recovery artifact: `scripts/resend_outbox_html.py`

The one genuinely useful thing this session produced is a generalized resend helper, now committed to the skill's `scripts/` directory. It does what the ad-hoc `resend_toutiao_today.py` did, but platform-agnostic and with sensible defaults:

```bash
# Default — send latest backup for one platform
python3 scripts/resend_outbox_html.py toutiao

# Send a specific file
python3 scripts/resend_outbox_html.py toutiao --file 20260920_2030_房产纠纷.html

# Sweep every backup, newest-first, stop at first success
python3 scripts/resend_outbox_html.py toutiao --all
```

Key design choices that make it the right shape for this deployment:

- **Reads `config_loader.get_mail_config()` at import time** — same pattern as every other cron script in `~/.hermes/cron/scripts/`. After the user fixes the auth code, no edit to the resend script is needed.
- **Defaults to "latest only"** — the user just wants tonight's article back; they don't want to burn the new (possibly rate-limited) auth code on 26 nights of history. `--all` is an explicit opt-in.
- **Subject reconstruction from `<h1>`** — the outbox HTML has the article title baked into the body; extract it instead of fabricating a subject from the filename.
- **Sender label per platform** — `toutiao` → `围炉家常话（头条）`, `wechat` → `围炉家常话（公众号）`, etc. Matches the existing cron scripts' From-header pattern.
- **3 attempts with 3/6/9s backoff** — more forgiving than the cron script's 2 attempts (we're recovering from a known-broken state, give the new credential a fair shake), but still bounded so a dead credential doesn't hang forever.
- **Stops at ≥2 consecutive failures** (in default mode) — confirms the credential is still bad and points the user at `probe_smtp.py` instead of looping.

**When to use it:** AFTER the user has regenerated the QQ auth code and updated `~/.hermes/cron/config/config.yaml`. Run from `~/.hermes/cron/scripts/` so `config_loader` is on `sys.path` (or `PYTHONPATH=.`). Verify the new credential first with `probe_smtp.py`, THEN run the resend.

**When NOT to use it:** as a replacement for fixing the cron itself. If the auth code keeps getting revoked weekly, the fix is migrating to a transactional mail relay (Case E recommendation), not building ever-more-elaborate resend scripts.

### Today's run (2026-09-20, failure #26)

- **Generated**: 长文《69岁老人把房子过户给儿子后，儿媳说"这房子是我们的，你凭什么住"》（房产纠纷方向）+ 微头条《我儿子一年给我打5个电话...》+ 《婆婆来家里住了一个月...》。Note: the first run produced "亲戚恩怨" topic, the second produced "房产纠纷" — `房产纠纷` is the chosen backup because it's the title-bearing match for the prompt's framing ("养老/遗产/赡养/亲戚恩怨").
- **HTML backup**: `~/.hermes/cron/outbox/toutiao/20260920_2030_房产纠纷.html` (27 KB). Two files total dated 20260920 — `亲戚恩怨.html` (2030) and `房产纠纷.html` (2030). The script does NOT prevent re-runs from producing a new random topic each time.
- **SMTP probe**: ran unnecessarily (`debuglevel=1` confirmed `535 Login fail`). Should have skipped per Case H.
- **Resend helper**: ad-hoc `resend_toutiao_today.py` written in cron scripts dir. Generalized version committed as `scripts/resend_outbox_html.py`.
- **README extension**: NOT done. Should have appended `## 2026-09-20（持续中 — 第26天）` entry. Next session should do this.
- **Failure report delivered**: 4-line Case H headline + outbox path + config field path + cross-script blast radius. Did NOT inline the article (correct per Case O lesson 2).

### New pitfall to add to the SKILL.md Pitfalls section

> **At N≥3, `read_file ~/.hermes/cron/outbox/<platform>/README.md` is the FIRST action of any cron-session touching this deployment.** The README accumulates the full outage history across sessions (Cases G, H, O). Skipping it and re-running the diagnostic loop from scratch is the most common way chronic outages burn tokens. If the README ends with "持续中" and no "已恢复" entry, jump straight to Case H dispatch. If it ends with "已恢复", verify the credential is actually working with `probe_smtp.py` before declaring the cron healthy.

### Refined decision rule at N≥26

Combining Cases H, J, L, M, N, O, P:

| Failure count | Action |
|---|---|
| 1-2 | Full Case F diagnostic + outbox-save confirmation |
| 3-9 | One confirmation probe + Case F report + outbox-detection callout |
| 10-19 | Skip probe (README already says it) + Case H terse + outbox path only |
| ≥20 | Skip probe + Case H terse + masking warning per Case M |
| ≥25 | Skip probe + terser still + blast-radius count + one-line fix |
| **≥26 (today)** | Same as ≥25, AND commit a `scripts/resend_outbox_html.py` (or equivalent recovery helper) so when the user fixes the auth code they can push history with one command |
