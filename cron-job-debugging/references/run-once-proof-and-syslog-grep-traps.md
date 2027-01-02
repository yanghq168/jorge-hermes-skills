# 「今晚只跑了一次吗」的取证口径 —— syslog grep 的两类假阳性

> 2027-01-02 实测。当晚头条号 cron 的「经典 crontab 触发恰好一次」这条合规证据
> 差点被我报成**触发 3 次** —— 而实际只跑了 1 次。
> ⇒ 本文件把「怎么证明只跑了一次」这件事的**取证口径**固定下来，
> 避免下一会话在**证据链上撒谎**（这比内容缺陷更严重：它会让整个报告失去可信度）。

---

## §1 核心纪律：**syslog 的 grep 必须锚到 `CRON` 那一行**

### 当晚踩到的假阳性

合规检查的标准配方是：

```bash
grep "toutiao-article-daily" /var/log/syslog | grep "2027-01-02" | wc -l
# ⇒ 3   ❌ 假的！
```

**这 3 行里有 2 行不是 cron 触发行**，而是我自己的**工具调用错误输出**被
hermes agent 写进了 syslog：

```
2027-01-02T20:30:01.230612+08:00 localhost CRON[1501580]: (ubuntu) CMD (python3 .../toutiao-article-daily.py >> ...)
2027-01-02T20:32:57.353074+08:00 localhost hermes[2374846]: WARNING agent.tool_executor: Tool terminal returned error ...
2027-01-02T20:32:59.675556+08:00 localhost hermes[2374846]: WARNING agent.tool_executor: Tool terminal returned error ...
```

⇒ **syslog 是全系统共享的日志**，`hermes[...]` 行里会带上我刚才 `grep` 的**关键词本身**
⇒ **任何「按关键词 + 按日期」grep syslog 的写法，都会把自己的调试痕迹算进去。**

### ✅ 正确口径（锚到 `CRON` + 锚到 `CMD`）

```bash
# 🔴 正确：只认真正的 cron 触发行
grep "CRON.*toutiao-article-daily" /var/log/syslog | grep "2027-01-02" | wc -l
# ⇒ 1   ✅
```

⚠️ **两条锚都要加**：
- `CRON.*` —— 排除 `hermes[...]` / `systemd[...]` / 任何应用自己的日志行；
- `CMD (` —— 排除 syslog 里其它提到该脚本名字的普通行。

### 🔴 更稳的做法：**不要只依赖 syslog，用三信号交叉验证**

当晚实际用的证据链（三条互相独立，任一为假都暴露问题）：

| # | 信号 | 判定 | 当晚实测 |
|---|---|---|---|
| ① | 真正的 CRON 触发行 | = 1 | `grep "CRON.*toutiao-article-daily" \| grep 2027-01-02 \| wc -l` → **1** |
| ② | 当日产物数 | = 1 | `ls -1 outbox/toutiao/20270102*.html \| wc -l` → **1** |
| ③ | history 当日条目数 | = 1 | `sum(1 for e in history if '2027-01-02' in e['date'])` → **1** |

⚠️ **产物数 + history 条目数比 syslog 更可靠** ——
syslog 会丢（轮转）、会被非 cron 行污染；而**产物与 history 是脚本真的跑过的直接后果**。

### 🔴 第四个易踩的坑：**历史累积的日志会让「出现次数」暴涨**

当晚 `grep -c "69岁老人把房子过户给儿子后" ~/.hermes/cron/logs/toutiao-article-daily.log`
返回 **76** —— 看着像今晚跑了 76 次！

真相：这个标题**从 2026 年 6 月起**（去重机制上线之前）就被反复用作同一条长文，
而 `toutiao-article-daily.log` 是**累积日志**（不是每晚覆盖）。

⇒ **判别「今晚跑了几次」绝不能用「标题在日志里出现几次」** ——
必须用**带日期的判定**：

```bash
# ✅ 按当晚日期计数横幅
grep -B6 "日期：2027年01月02日" ~/.hermes/cron/logs/toutiao-article-daily.log \
  | grep -c "围炉家常话 · 头条号文章生成器"
# ⇒ 1   ✅
```

⚠️ **注意反例的方向**：2026 年 6 月那批日志里写着「✅ 邮件发送成功！」
⇒ **同一篇标题被投递过多次是历史事实**（旧版没有 LRU 去重），
不是今晚重复投递的证据。**引用日志时必须带日期上下文，否则会把 6 月的记录当成今晚的。**

---

## §2 误判的代价

把「1 次」报成「3 次」会直接摧毁报告的可信度：
用户会以为 cron 在重复投递 ⇒ 可能触发用户去查 crontab / 停任务
⇒ **一个纯测量口径的 bug，制造了一个真实的生产事故**。

⇒ **纪律：凡是写进报告的合规数字，必须用「锚到 CRON + 三信号交叉」的口径取。**

---

## §3 与既有纪律的关系

- `SKILL.md`「✅ Cheap proof that the script fired exactly once —— check the crontab log + the outbox together」
  —— 本条**修正**了那条的 grep 写法（它没提 `CRON.*` 锚点 ⇒ 在 agent 自身也写 syslog 的部署上会假阳性）。
- `SKILL.md`「📄 逐夜实录 → `references/case-log-chronic-outage.md`」
  —— 本条是该主题的**取证口径**专章。
