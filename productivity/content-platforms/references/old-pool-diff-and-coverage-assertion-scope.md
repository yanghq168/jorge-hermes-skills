# 全池「旧池 vs 新池」对比 —— 加载历史池的配方 + 覆盖率断言的口径

> 2027-01-02 实测（第 131 天）。当晚会话需要做两件事，都踩到了「口径」坑：
> ① **证明修复真的落盘**（对比修复前的池与当前池）⇒ 需要加载**历史池**；
> ② **断言全池回扫的覆盖率** ⇒ `--scanned` 的口径不是 10，是 **20**。
> 本文件把这两条配方固定下来。

---

## §1 加载「修复前的池」—— 三个文件必须放进**同一个临时目录**

### 为什么不能直接 `spec_from_file_location` 指向备份

头条号选题池是**三文件拼装**（§C 已记）：

| 文件 | 内容 |
|---|---|
| `toutiao-article-daily.py` | `TOPICS_POOL`(6) + `MICRO_TOPICS_POOL`(4) + `CHECKLIST_ITEMS` + `HTML_TEMPLATE` |
| `toutiao_topics_extra.py` | `EXTRA_TOPICS`(4) + `EXTRA_MICRO_TOPICS`(6) —— **运行时才 merge 进池** |
| `toutiao_story_extensions.py` | `STORY_EXTENSIONS`（每方向 `(ext_a, ext_b)` 二元组） |

主文件按**模块名** import 扩库模块
⇒ 只把主文件复制到临时目录时，它会 `⚠️ 扩库加载失败，沿用内置选题池`
⇒ **加载出来的是「只有 6 个长文 + 4 个微头条」的残池，不是历史全池。**

⚠️ **这个失败是静默降级，不报错** ⇒ 差分结果会**安静地给出错误结论**
（与 `cron-job-debugging` §2「差分的前提 = 输入集合完全一致」同源）。

### ✅ 正确配方（当晚实测可用）

```bash
S=/home/ubuntu/.hermes/cron/scripts
B=$S/toutiao-article-daily.py.bak_<YYYYMMDD>_<HHMM>   # 三份备份必须同源同一时点

mkdir -p /tmp/oldpool && cd /tmp/oldpool
cp "$B"                                              ./toutiao-article-daily.py
cp "${B%.py.bak_*}.py.bak_<同一时点>"                ./toutiao_topics_extra.py      # ← 手工按同构命名改
cp "${B%.py.bak_*}.py.bak_<同一时点>"                ./toutiao_story_extensions.py
```

⚠️ **备份文件名不带 `.py` 后缀** ⇒ `spec_from_file_location` 对它返回 `None`
⇒ 必须**先复制成 `.py` 再 import**（与 §C「反例验证时要把备份复制成 `.py` 再跑」同款坑）。
⚠️ **三份备份必须同一时点** —— 扩写池 / 扩展池**不在**主脚本的备份序列里（§C 已记），
少复制或错配时点 ⇒ 差分无效。

### 加载并 dump 成 JSON（便于逐字段 diff）

```python
import importlib.util, sys, json

def load(path, name, extra_dir):
    sys.path.insert(0, extra_dir)          # ← 让旧池能 import 到 toutiao_topics_extra
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

old = load('/tmp/oldpool/toutiao-article-daily.py', 'oldm', '/tmp/oldpool')
new = load(f'{S}/toutiao-article-daily.py', 'newm', f'{S}')

FIELDS = ['story_a_ending','story_b_ending','viewpoint','golden1','golden2','golden3','action']
for mod, out in ((old,'/tmp/old.json'), (new,'/tmp/new.json')):
    res = {t['direction']: {k: t.get(k,'') for k in FIELDS} for t in mod.TOPICS_POOL}
    json.dump(res, open(out,'w'), ensure_ascii=False, indent=1)
```

⚠️ **`sys.path.insert` 不可省** —— 只 `spec_from_file_location` 主文件时，
它 import 到的 `toutiao_topics_extra` 会是**当前生产版本**，不是备份版本
⇒ 差分的「输入集合」又不一致了。

### 🔴 加载后必须断言「方向数对得上」

```python
assert len(old.TOPICS_POOL) == len(new.TOPICS_POOL), "旧池没加载全"
```

⚠️ 当晚实测：加载失败时旧池只有 **6** 个方向（而不是 10）⇒ 断言立刻暴露降级。
**没有这条断言，差分会安静地比较两个不同规模的池。**

---

## §2 `verify_pool_direction_coverage.py --scanned` 的口径 = **20 个方向**（两个池的并集）

### 当晚踩到的

脚本内部：

```python
def pool_directions(mod):
    dirs = set()
    for attr in ("TOPICS_POOL", "MICRO_TOPICS_POOL"):   # ← 两个池合并去重
        ...
    return sorted(dirs)
```

⇒ **「池内方向数」= 长文 10 + 微头条 10 = 20**（名字互不重叠）。

当晚我只传了 10 个长文方向：

```bash
--scanned 遗产分配 赡养义务 房产纠纷 晚年孤独 亲戚恩怨 远居赡养 兄弟姐妹 随礼人情 养老院 再婚财产
```

⇒ 脚本报 **`❌ 漏扫方向 10 个: ['丧葬费','养老金','婆媳关系','子女不孝','工资卡','工龄错算','理疗骗局','老年婚姻','退休金差','隔代育儿']`**

⚠️ **这个报错看起来像「我只扫了长文池，微头条还没扫」，实际是「口径用错了」**
—— 微头条池的 10 个方向与长文池的 10 个**完全不同名**。

### ✅ 省事写法（不要手背方向名）

```bash
# 第一步：先不带 --scanned 跑一次，把池内清单打出来
python3 $L/verify_pool_direction_coverage.py --pool $POOL
# ⇒ 打印「池内方向数: 20」+ 全部 20 个方向名

# 第二步：照抄全部 20 个，再把「本轮实际扫过的」勾上
python3 $L/verify_pool_direction_coverage.py --pool $POOL \
  --scanned <照抄的20个> --tonight <今晚投递的方向>
```

⇒ **漏项自动可见**（哪些没扫一眼就知道），不必靠记忆。

### 🔴 这条同时修正了 §8uu 的一个隐含误解

§8uu 说「上一晚只覆盖 8/10 个方向」⇒ 隐含假设「全池 = 长文池 10 个」。
**实际「全池」= 20 个方向（长文 + 微头条）**
⇒ **「全池回扫」真的包含微头条池**，
而微头条有长文**没有**的五个缺陷面（§F 微头条独立清单：hook 渲染 / 标题人称 / hook 画面兑现 /
标题长度→字数传导 / 标题复数词↔正文人数）
⇒ **只扫长文池 = 覆盖率只有 50%**，但当晚的旧口径看不出来（因为它只比长文方向）。

---

## §3 与既有纪律的关系

- `content-platforms` §C「头条号选题池是三文件拼装的」—— 本条给出**加载历史池**的具体配方。
- `content-platforms` §J「改生产源码的三个陷阱」—— 本条是「改之前先留一份可比快照」。
- `cron-job-debugging` §2「差分的前提 = 前后两次的输入集合完全一致」—— 本条是它的**内容侧实现**。
- `content-platforms` §8uu「全池回扫的覆盖率本身要断言」—— 本条修正其**方向数口径**（10 → 20）。
