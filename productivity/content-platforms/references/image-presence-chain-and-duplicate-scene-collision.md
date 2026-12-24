# 缺陷族七十九~八十：配图在场链（desc 说的人不在画面里）/ 篇内配图撞车（同篇两张图画面雷同）

> **2026-12-24 实测**：当晚 `py_compile` / `lint` / `FP` / `scan` / `跨夜碰撞` / `audit` **六连 exit 0**、
> 跨夜碰撞 0/60（两池方向覆盖 10/10）、飞书附件已 API 回查送达
> —— **全程绿灯**仍靠人工通读 + 字段级扫描抓到 **2 处读者可见硬伤**。
> 当晚长文 = 《72岁老人存了40万，遗嘱写好两年，去世后三个子女差点打起来》（方向：遗产分配）。
> 版本号 v1.5.4 → **v1.5.5**；`CHECKLIST_ITEMS` 42 → **43 条**（新增「配图在场链」）。
> ⚠️ 当晚 SMTP 连续第 122 晚失败（QQ 授权码失效）⇒ 走飞书附件备用通道送达。

---

## 缺陷族七十九「配图在场链：desc 说在场的人，prompt 却把他画没了」

### 实例（当晚配图2）

《遗产分配》配图 2 的**中文 desc** 写：

```
三个子女在老父亲面前争吵
```

但**英文 prompt** 写的是：

```
after an elderly father's passing, ...          ← 父亲已去世
```

⇒ **desc 说老人在场，画面把老人画没了** ⇒ 读者先看图（知道这是配图说明）再读正文，
会发现「父亲明明在场吵，图里怎么没人」⇒ **配图与正文当面对不上**。

### 根因

- 缺陷三十二/七十二/七十五~七十七已经建立「配图是正文之外的第二条渲染轨道」这条纪律，
  但**配图事实断言只覆盖了三个维度**：**物件**（产权证）、**性别**（man/woman）、
  **状态**（孤独/社交）。**「在场/不在场」是第四个维度，此前零覆盖** ⇒ 自动化必然全绿。
- ⚠️ **desc 与 prompt 是同一张图的两份文案**，但两者可以**互相矛盾**：
  desc 是「给人看的中文说明」，prompt 是「给生图模型看的英文」——
  **改哪一侧取决于哪一侧跑偏**：desc 写「老人面前」而 prompt 画「去世之后」⇒ **prompt 跑偏 ⇒ 改 prompt**。
  （这与缺陷三十二、七十二、七十七的方向**相反**，必须逐条判断，不能一律「改 prompt 不改 desc」。）

### 🔴 判别口诀（关键）

```
desc 说「在场」+ prompt 画「不在场」  ⇒  改 prompt（让画面里有人）
desc 说「不在场」+ prompt 画「在场」  ⇒  改 prompt（让画面里没人）
desc 与 prompt 都错                    ⇒  改 desc
```

⇒ **永远先比 desc 与 prompt 哪一侧更贴合正文事实**，再决定改哪边。
⇒ **「改 prompt 不改 desc」不是无条件规则** —— 它是「desc 已经对了、prompt 跑偏」时的正确修法。

### 修法（当晚实际做法）

```
原：after an elderly father's passing, three adult children arguing over a will
改：an elderly Chinese father still alive, seated at a table, holding a folded will
    in his hand, while his three adult children (two women and one man) argue around him
```

⇒ 同时把**正文钩子里的关键物件**（折起的遗嘱）放进画面（与七十二/七十五同纪律：
改完要让配图物件与正文钩子里的物件对齐）。

### 检测配方（10 条 5 秒）

```bash
# ① 抽出每个 in_image_prompts 的 desc（中文）与 prompt（英文）对照打印
python3 - <<'PY'
import importlib.util, json
spec = importlib.util.spec_from_file_location('m', 'toutiao-article-daily.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for t in m.TOPICS_POOL:
    for i, im in enumerate(t.get('in_image_prompts', [])):
        print(f"[{t.get('direction')}] img{i+1}")
        print("  desc :", im.get('desc'))
        print("  prompt:", im.get('prompt'))
PY
```

**判据**：desc 里出现「在…面前 / 围着 / 旁边 / 一起」等**在场/共处**表述
⇒ prompt 里必须能读到**对应那个人在场**（prompt 不得写 `passing/deceased/after his death`）。
⚠️ **命中 ≠ 缺陷**：desc 只写「桌面特写」之类的物件特写 ⇒ 不构成在场链，不必改。

---

## 缺陷族八十「篇内配图撞车：同一篇里的两张配图画了同一个画面」

### 实例（当晚配图 5 vs 配图 2）

- 配图 5 的 desc 写「子女围着老人」，prompt 只画了**一把空椅子**（老人不在画面）；
- 配图 2 画的是「**三个子女围着桌子争执**」；
- ⇒ 两张图的**画面几乎一样**（**prompt 文本相似度 0.53，全池最高**；次高仅 0.40）
  ⇒ **读者在同���封邮件里连看两张几乎相同的图** ⇒ 以为图没换 / 以为配图坏了。

### 根因

- 12-23 已建立「**跨方向**配图撞车」检测（相似度 0.84 ⇒ 0.36），但**只查了跨方向**（不同选题之间）。
- **本篇内部的 N 张配图之间没有任何相似度检查** ⇒ 同篇撞车是盲区 ⇒ 自动化必然全绿。
- ⚠️ 当晚最高相似度 0.53 只比次高 0.40 高出一点 ⇒ **必须看「全池排序」而不是只看绝对值**：
  单看 0.53 感觉「还行」，**排序后才发现它是离群点**。

### 修法

**让两张图的动作/机位不同**（与 12-23 跨方向修法同纪律：改动作，不改主题）：

```
原（配图5）：a single empty armchair in a dim living room
改（配图5）：the elderly father seated in his own armchair in a dim living room,
           an old family photo on the wall, his children standing at the doorway
```

⇒ 老人**坐回自家客厅扶手椅**（与 desc 的「围着老人」对齐 ⇒ 顺带修掉了 79 的空椅子问题）
⇒ 相似度 **0.53 → 0.29**。

### 检测配方（篇内相似度矩阵）

```python
# 对每个选题，N 张配图两两算 prompt 文本相似度
from difflib import SequenceMatcher
for t in m.TOPICS_POOL:
    ps = [im['prompt'] for im in t.get('in_image_prompts', [])]
    for a in range(len(ps)):
        for b in range(a+1, len(ps)):
            r = SequenceMatcher(None, ps[a], ps[b]).get_ratio()
            print(t['direction'], a+1, b+1, round(r,2))
```

**判据**：同篇两张配图的 prompt 相似度**明显高于该篇其它配图对**（离群点）⇒ 缺陷。
⚠️ **阈值不要写死** —— 当晚 0.53 vs 次高 0.40 ⇒ 用**排序离群**（该篇最高分 vs 其它对的分差）
比用「> 0.5 即缺陷」更可靠。
⇒ **同时也查跨方向**（12-23 那条）—— 两类撞车要一起跑。

---

## 当晚 2 处硬伤 全表

| # | 缺陷族 | 位置 | 修法 |
|---|---|---|---|
| 1 | **七十九 配图在场链**（新） | 《遗产分配》配图2：desc「三个子女在老父亲面前争吵」vs prompt `after an elderly father's passing` | 改 prompt → 老人在世坐桌前手捏折起的遗嘱 + 二女一男 |
| 2 | **八十 篇内配图撞车**（新） | 《遗产分配》配图5 只画空椅子，与配图2 画面雷同（相似度 **0.53**） | 改 prompt → 老人坐回自家扶手椅 ⇒ 相似度降到 **0.29** |

附带核对（当晚确认无缺陷，非缺陷但容易误改）：
- **子女性别链**（七十六）：正文老大女/老二男/老三女 ⇒ 二女一男 ⇒ 与 8gg 一致 ✔
- **格式断言**（纯英文 / `no text` / `16:9`）：6/6 通过 ✔
- **U+FFFD**：三个源文件均 0 ✔

---

## 元规则（本晚新增/强化）

1. **🔴 配图事实断言是**四个**维度，不是三个**：
   **物件**（七十二/七十七）· **性别**（七十五/七十六）· **状态**（三十二）· **在场**（七十九）。
   ⇒ 修任何一处 prompt 事实 ⇒ **四个维度一起核**。

2. **🔴 「改 prompt 不改 desc」不是无条件规则** —— 它是「desc 已经对了、prompt 跑偏」时的正确修法。
   七十九的判别口诀：
   ```
   desc 说「在场」+ prompt 画「不在场」 ⇒ 改 prompt（让人在画面里）
   desc 与 prompt 都错                   ⇒ 改 desc
   ```
   ⇒ **永远先比 desc 与 prompt 哪一侧更贴合正文事实**，再决定改哪边。

3. **🔴 篇内配图撞车（同一篇 N 张图之间）是一个独立盲区** ——
   12-23 只查了**跨方向**；同篇的 N 张图必须**两两算相似度**，
   用**排序离群**（该篇最高分 vs 其它对的分差）判定，**不要写死阈值**。

4. **🔴 「命中 ≠ 缺陷」在配图侧的通用形态** —— prompt 命中（在场词/性别词/证件词）
   **一律先核故事前提**再判（过户状态 / 主角生死 / 人物在场性）。
   当晚配图 5 的空椅子看着像「不在场」缺陷，实际它同时命中八十（撞车）⇒ **两族可同时命中**。

5. **🔴 版本号两处同步 + 清单条目数变化后必须复跑 harness** ——
   当晚 v1.5.4 → v1.5.5 改了**文件头 docstring + `main()` stdout 两处**（8i 纪律）；
   `CHECKLIST_ITEMS` 42 → 43 ⇒ 12-18 那条推论「新增清单条目后必须重跑 harness」再次生效。

---

## 与既有缺陷族的关系表（便于检索）

| 本族 | 与谁同源不同形 | 关键区别 |
|---|---|---|
| 七十九 在场链 | 三十二 desc↔prompt 语义冲突 / 七十五 性别链 | 三十二查**状态**、七十五查**性别**；七十九查**谁在场** |
| 七十九 在场链 | 缺陷族十一「人物生死状态链」 | 11 查**正文侧**人物生死；79 查**配图侧**（画面里该不该有这个人） |
| 八十 篇内撞车 | 12-23 跨方向配图撞车 | 那条查**不同选题之间**；八十查**同一篇的 N 张图之间** |
| 八十 篇内撞车 | §E-1b 跨条目撞名 | 撞名查**人名**；撞车查**画面** |
