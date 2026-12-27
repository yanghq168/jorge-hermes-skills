# 跨会话交接（handoff）与「改动前后差分」验证

本文件保存 `cron-job-debugging/SKILL.md` 正文中下沉的两类**跨会话硬规则**的完整实录：
① 上一会话「预算耗尽时留下的交接清单」怎么找、怎么逐项核验；
② 怎么用「改动前 / 改动后」的差分证明**我的编辑没有引入新命中**。

---

## §1. 上一会话的交接清单在 `jobs.json` 的 `last_error` 里（2026-12-27 实测）

### 现象

2026-12-26 那晚会话在工具调用额度耗尽时中断，留下 4 项明确的未完成事项：

1. 《晚年孤独》方向的「三」字排比修辞在 4 个字段重复 —— **未落盘**
2. 修复后全套复验未跑完 —— **未完成**
3. README 只追加了主体段、缺 `### 内容修复` 子段落 —— **未落盘**
4. 微头条《理疗骗局》标题「儿女」与正文仅 1 位子女 —— **未处理**

当晚（12-27）的会话如果只读 `outbox/<platform>/README.md`，**看不到这 4 项** ——
因为 12-26 的 README 段落里没有「### 内容修复」子段落（正是第 3 项自己描述的失败）。

### 关键：交接信息有两个落点，README 只是其中一个

| 落点 | 写入方 | 内容 | 是否可靠 |
|---|---|---|---|
| `outbox/<platform>/README.md` 的 `### 内容修复` 子段落 | 会话正常结束 | 修了什么、验证到哪 | ⚠️ **可能整段缺失**（额度耗尽） |
| **`jobs.json` 的 `last_error`** | **会话被额度掐断时** | **最终报告全文**（含「### ⚠️ 尚未完成」小节） | ✅ **额度耗尽时反而更可靠** |

`jobs.json` 的 `last_error` 在会话被截断时会把**报告正文**写进去
（而不是异常摘要）—— 这与 `SKILL.md` §「2026-11-23」条记录的现象一致：

```
"last_error": "RuntimeError: ## 📋 头条号日报（2026-12-26，第124天）\n\n### ✅ 内容已生成\n...\n### ⚠️ 尚未完成（工具调用额度耗尽）\n1. ..."
```

⇒ **额度耗尽时，`last_error` 是唯一可靠的交接记录。**

### 读取配方

```bash
python3 -c "
import json
j = json.load(open('/home/ubuntu/.hermes/cron/jobs.json'))
jobs = j if isinstance(j, list) else j.get('jobs', j)
if isinstance(jobs, dict): jobs = list(jobs.values())
for job in jobs:
    if job.get('name') == '头条号文章':      # ← 按 name 找，不要按 id 记
        e = job.get('last_error', '')
        i = e.find('尚未完成')
        print(e[i-200:] if i > 0 else e[-2500:])
"
```

⚠️ **`last_error` 只保留最近一次** —— 但对「上一晚会话」的交接来说，这恰好就是需要的。

### 逐项核验纪律（**不是**「README 说已修 ⇒ 认了」）

上一会话的交接清单里每一项都带一个**可判定的状态**。核验时按项处理，**不许继承结论**：

| 交接项的措辞 | 该怎么核 | 核到「没落盘」怎么办 |
|---|---|---|
| 「已修复 X」 | `diff <上一晚备份> <当前文件>` + `grep -c 旧串/新串` | 重做 |
| 「未落盘 / ⏳ 待落盘 / 未处理」 | 直接读当前源文件确认缺陷**仍在** | **当晚会话必须补做** |
| 「修复后复验未跑完」 | 补跑全套检查器 | 补跑，且**末次改动之后**才算数 |

**2026-12-27 实测结果**：4 项里 **2 项确实未落盘**（当晚补做并落盘）：
① 《晚年孤独》`golden2` 的「三个死规矩」仍在（当晚改成「攒一个去处」）
② 微头条《理疗骗局》标题「儿女发现后」仍在（当晚改成「女儿发现后」）

另 2 项**已核验落盘**（12-26 声称的配图修改 `raising small glasses of warm baijiu` /
`red spring festival couplet` / `envelope of cash from a younger man` 三串均在），
且 12-26 的三份备份 `*.bak_20261226_2056` 与当前文件的 diff 只有 6 行（全部是已声明改动）。

⇒ **纪律：交接清单不是「待办事项」的复制粘贴，而是「待核验断言」的清单。**
每项都要独立核一遍 —— 12-26 自己就声称过「只改了一半」的先例。

### 与既有纪律的关系

- `SKILL.md`「2026-12-18：claim vs landed 有更细的粒度 —— per FIELD / per DIRECTION」
  —— 本条是它的**跨会话版本**：上一会话的**整张清单**要逐项核。
- `SKILL.md`「2026-12-01：README 的『本会话改动』块是声明不是证据」——
  本条给出**声明的备份落点**（`last_error`）与**逐项核验动作**。

---

## §2. 「我的改动有没有引入新命中」—— 改动前/改动后差分（2026-12-27 实测）

### 场景

修完内容后要重跑检查器，但检查器报的命中数**比昨晚多**（当晚 ext-scene 从 6 处变 8 处）。
问题：**这 8 处是我引入的，还是本来就有的？**

### 错误做法（当晚第一次就踩了）

只把**主文件**的备份复制到临时目录，跑检查器：

```bash
cp toutiao-article-daily.py.bak_20261227_2115 /tmp/preedit/toutiao-article-daily.py
cp toutiao_story_extensions.py.bak_20261227_2115 /tmp/preedit/toutiao_story_extensions.py
python3 scan_extension_scene_and_dual_response.py --pool /tmp/preedit/toutiao-article-daily.py \
    --extensions /tmp/preedit/toutiao_story_extensions.py
# ⇒ 报「共 3 处命中」；而当前文件报「共 8 处命中」⇒ 看起来像我的改动引入了 5 处新命中！
```

⚠️ **这个结论是假的** —— 因为 `toutiao-topics-extra.py`（第三个源文件）**没复制过去**，
检查器在备份池上跑时**少加载了 4 个方向** ⇒ 命中自然少。

⇒ **⚠️ 差分测试的前提 = 改动前后的「输入集合」必须完全一致。**
头条号选题池是**三文件拼装**（主文件 + `toutiao_topics_extra.py` + `toutiao_story_extensions.py`），
少复制任何一个 ⇒ 差分无效。

### 正确做法

```bash
S=/home/ubuntu/.hermes/cron/scripts
mkdir -p /tmp/preedit
cp $S/toutiao-article-daily.py.bak_20261227_2115      /tmp/preedit/toutiao-article-daily.py
cp $S/toutiao_topics_extra.py.bak_20261227_2115       /tmp/preedit/toutiao_topics_extra.py
cp $S/toutiao_story_extensions.py.bak_20261227_2115   /tmp/preedit/toutiao_story_extensions.py

cd ~/.hermes/skills/productivity/content-platforms/scripts
python3 scan_extension_scene_and_dual_response.py \
    --pool /tmp/preedit/toutiao-article-daily.py \
    --extensions /tmp/preedit/toutiao_story_extensions.py > /tmp/e_pre.out 2>&1
python3 scan_extension_scene_and_dual_response.py \
    --pool $S/toutiao-article-daily.py \
    --extensions $S/toutiao_story_extensions.py > /tmp/e_post.out 2>&1

# ① 命中总数应相同
grep -E "^共 [0-9]+ 处" /tmp/e_pre.out /tmp/e_post.out
# ② 规则名分布应相同
grep -oE "\[[0-9]+-[a-z-]+\]" /tmp/e_pre.out | sort | uniq -c
grep -oE "\[[0-9]+-[a-z-]+\]" /tmp/e_post.out | sort | uniq -c
# ③ 逐字 diff（去掉路径差异）⇒ 最强证据
diff <(sed 's|/tmp/preedit/||' /tmp/e_pre.out) /tmp/e_post.out && echo "IDENTICAL — 我的改动未引入新命中"
```

**当晚结果**：①②③ 三项全部一致 ⇒ 8 处命中**全是既有项**，与当晚改动无关。

### 为什么这条值得单独做

「命中数变多了」有两种可能，**方向完全相反**：
- **我的改动引入了新缺陷** ⇒ 必须改我的文案
- **我这次的调用口径变了**（多传了 `--extensions` / 换了源文件组合）⇒ **是我的测法变了**

⇒ **不跑这个差分就会去改本来正确的文案** —— 这是 §E「假阳性比漏报更危险」的又一次复现，
只不过这次的假阳性来自**自己的对比实验设计**，而不是检查器的规则。

### 触发条件（什么时候该做这个差分）

- 检查器命中数**比上一晚多**，且上一晚的记录里有命中数；
- 上一晚的会话**改过同一个池/同一个方向**；
- 任何「我要证明我的改动是干净的」的自证需求。

### 与既有纪律的关系

- `SKILL.md` §L「证明改动带来行为变化要跑**反向对照**」——
  本条是它的**内容侧变体**：反向对照的基线必须是**改动前的备份**，且**输入集合一致**。
- `content-platforms` §L「⚠️『修复前』配置必须从备份脚本 import 真实旧池」——
  **同一条纪律的两面**：手工 stub 会 `KeyError`；真实备份但**少复制文件**会**静默少覆盖**。
  ⇒ **两种错误都表现为「对照结果不对」**：一个报错、一个安静地给出错误结论。
  **更危险的是后者。**
