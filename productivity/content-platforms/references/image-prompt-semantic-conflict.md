# 缺陷三十二「配图 desc ↔ prompt 语义冲突」—— 画面与论点正面矛盾

**2026-12-06 头条号实测。** 当晚 `audit` / `lint` / `check_pool_type_false_positives` /
`scan_pool_defects` / `verify_cross_night_collisions` **五个工具全部 exit 0**，
脚本 exit 0，飞书 `message.get` 回查送达（`file_name` 与当晚那份一致）—— **全程绿灯**。
人工通读仍抓到 **1 处读者可见硬伤**，且它是**全新的缺陷族**。

---

## 一、症状

配图的 **desc（中文说明，给人看）** 与 **prompt（英文指令，给生图模型看）** 说的不是同一件事，
而且**方向相反**。

当晚实例（长文《75岁独居老人…》· 晚年孤独方向 · 配图5）：

```
desc  : 观点配图：老人走出家门参加活动
prompt: Close-up of elderly hands holding a smartphone with a video call interface,
        lonely figure in background sitting by window, late afternoon warm light,
        documentary style, no text --ar 16:9 --v 6
```

⇒ desc 承诺「**走出去**」，prompt 却画「**独自坐在窗前的孤独老人**」。
⇒ 而本文的主张（`golden3`「主动走出去，是老人最重要的生存能力」/ 观点段「最怕的是把自己关起来」）
正是「**要走出去**」⇒ **配图在替文章的反面作证** ⇒ **配图反噬论点**。

## 二、为什么所有自动化工具都漏报

| 工具 | 为什么够不着 |
|---|---|
| `audit_rendered_article.py` | 只数**配图块数量** + 查 `no text` 约束 + 查结构在位。**不看 desc 与 prompt 的关系** |
| `lint_content_consistency.py` | `PROMPT_HAS_CJK` 只查「prompt 里混进中文」（会渲染成乱码汉字）。本例 prompt **全英文、格式全对** ⇒ 零命中 |
| `scan_pool_defects.py` | 六段式全是**文本**扫描（复读/承诺/撞名/年龄/否定承诺）。**配图是图片提示词，不在文本字段里** |
| `HOOK_PROMISE` | 钩子/标题的承诺与**正文**兑现。**配图 prompt 不属于承诺链** |
| `GOLDEN_ECHO` | 金句与正文的字面/近复读。**跨不到 prompt** |

> 🔴 **根因**：现有全部配图相关规则都是**格式类**（数量、`no text`、纯英文），
> **没有任何一条查「desc 与 prompt 是否同向」**。
> 配图 prompt 是**唯一一处「给模型看的指令」与「给人看的说明」并存的字段** ⇒ 它自带一对「双轨表述」，
> 而这条双轨**从来没有被对账过**。

## 三、检测配方（新增口径）

对每张配图，把 **desc 的语义极性** 与 **prompt 的语义极性** 对账：

**社交/孤独信号词表**（中英各一套）：

| 极性 | desc 中文信号 | prompt 英文信号 |
|---|---|---|
| **主动社交** | 走出家门 / 参加活动 / 出门 / 打招呼 / 围着 / 做义工 / 视频通话 | walking out / activity room / greeting / surrounded by / chatting / video call / group |
| **孤独封闭** | 独自 / 一个人 / 坐在窗前 / 空荡 / 一个人扛 | lonely / alone / solitary / sitting by window / empty room / sitting alone |

**判定**：desc 命中「主动社交」而 prompt 命中「孤独封闭」（或**反向**）⇒ **冲突**。

⚠️ **必须双向查**：反向组合（desc 说独处、prompt 画热闹人群）同样是错。

### 假阳性排除（当晚实测 2 处，均为关键词误配）

| 条目 | desc | prompt | 结论 |
|---|---|---|---|
| 养老院 配图4 | 「老邱在女儿家**小区门口**租下一室一厅」 | 「unpacking a few belongings into a small one-room apartment」 | **假阳性** —— desc 的「门口」是「小区门口」这一地点修饰语，画面确实是「租的一室一厅」，语义不矛盾 |
| 再婚财产 配图2 | 「赵叔给三个子女说**房子**改名的事」 | 「holding a phone to his ear in an empty living room」 | **假阳性** —— desc 的「房子」是「房子改名」这件事的对象，画面是空客厅，语义不矛盾 |

⇒ **判别口径**：冲突必须是**画面主体状态**与 desc 的**画面主体状态**相反，
而不是 desc 里出现了某个名词、prompt 里没有对应名词。
**desc 的名词常是「事情的对象」而非「画面内容」**（房子/门口/本子…）⇒
**只看「主体状态词」（独自/热闹/走出去/围着），不看普通名词。**

## 四、修法

**改 prompt，不改 desc** —— desc 是正确的意图（它写着「观点配图：老人走出家门参加活动」），
跑偏的是落地那条 prompt。

```
prompt: An elderly Chinese man in his 70s walking out of his apartment doorway into a
        lively community activity room, a few other elderly people greeting him at a
        table, upright and hopeful expression, warm morning light,
        documentary photography, no text --ar 16:9 --v 6
```

修完必须做（既有纪律）：

- 锚点**跨三个源文件 `count()`** 定位（本例旧串只在 `toutiao-article-daily.py` = 1，其余两个文件 = 0）
- 双向修复点断言：**旧串 count=0（逐文件回读）+ 新串 count=1**
- 运行时行为断言：新串生效 / 旧串清除 / **`no text` 保留** / **desc 未被改动**
- `py_compile` rc=0
- **全池复扫**（一次跑出全池同类问题，别只修当晚这一张）
- 修后工具链复跑（lint / FP / scan / 跨夜碰撞 各自**单独看退出码**）

## 五、当晚全池复扫结果

| 范围 | 结果 |
|---|---|
| 长文配图 50 张 | **1 处真冲突**（晚年孤独 配图5）· 2 处假阳性（已人工排除） |
| 微头条封面 10 张 | 0 处 |
| 50 张长文配图 `no text` 约束 | **无一缺失 ✓** |
| 10 条微头条封面 `no text` 约束 | **无一缺失 ✓** |
| 长文配图数量 | **全部 5 张 ✓** |

## 六、与既有缺陷族的关系

| 本次发现 | 既有对应 | 增量 |
|---|---|---|
| 配图 desc ↔ prompt 语义冲突 | 缺陷八 `HOOK_PROMISE`（正文承诺兑现）、缺陷二十三「场景型承诺」 | **新：承诺的兑现对象是「图片」而非「文字」** |
| desc/prompt 双轨无对账 | `PROMPT_HAS_CJK`（格式类） | **新：从「格式检查」升级到「语义一致性」** |
| 图片反噬论点 | 缺陷九「金句 vs 故事事实方向冲突」 | **同族的新载体**：金句是文字，卡片是图片 |

> **通用教训**：**任何「同一件事的两种表述并存的字段」都需要对账。**
> 本脚本里这样的双轨字段有：① desc ↔ prompt（配图）② title ↔ 正文（已在多处覆盖）
> ③ 发件人名 ↔ 检查清单里的发件人名（已覆盖）。**配图双轨是唯一漏掉的那个。**

## 七、通读清单补充（第 27 条链）

| # | 链 | 问法 |
|---|---|---|
| ㉗ | **配图语义一致链** | 配图的 desc 说画面是「热闹 / 走出去 / 围着」还是「独自 / 坐在窗前 / 空荡」？**prompt 画的是同一个方向吗？** 方向相反 ⇒ 配图在替文章的反面作证 |

## 八、顺带发现：跨夜 grep 计数口径的坑（差点误判双跑）

当晚用 `grep 'toutiao-article-daily' /var/log/syslog | grep -c "$(date +%Y-%m-%d)"`
统计 classic cron 触发数，**返回 2** —— 但第二条**不是 CRON 触发**，而是
**Hermes 自己某条工具报错日志的 stderr 文本里恰好含脚本名**（本会话某条 terminal 命令的报错内容被写进了 syslog）。

⇒ **正确口径必须锁定 `CRON[` 前缀**：

```bash
grep "CRON\[.*toutiao-article-daily" /var/log/syslog | grep "$(date +%Y-%m-%d)" | wc -l
```

> 🔴 **为什么这条值得写进纪律**：Case R 规定「当晚已产物 ⇒ 本会话 0 次运行许可」。
> 如果计数口径被自己的日志污染成 2，**就会误判成「经典 cron 触发两次、可能双跑」**
> ⇒ 既可能违反 Case R（多跑一次生成第二份产物），也可能**误判并回滚掉一个其实是正确的产物**。
> **凡是用 grep 数「某脚本今天跑了几次」，必须同时用 `CRON\[` 过滤 + 用产物文件数 + history mtime 交叉验证**（既有纪律「产物文件数 + 两个 history 文件 mtime 交叉验证」正是为此存在）。
