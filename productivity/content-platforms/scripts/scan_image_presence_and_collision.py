#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
scan_image_presence_and_collision.py — 缺陷族七十九~八十 的确定性探测（2026-12-24 新增）

把当晚六检查器全绿仍漏掉的两族变成可复跑粗筛：

  ① 配图在场链（缺陷族七十九）
     desc 写「在…面前 / 围着 / 旁边 / 一起」等共处表述，
     但 prompt 画的是「去世之后 / 之后 / 空椅子」⇒ 配图把在场的人画没了。

  ② 篇内配图撞车（缺陷族八十）
     同一篇的 N 张配图之间 prompt 文本相似度离群 ⇒ 读者以为图没换。

用法:
    python3 scan_image_presence_and_collision.py --pool <生成器.py> [--json]

退出码:
    0 = 跑完（是否有命中看输出；命中 ≠ 缺陷）
    2 = 工具/参数用错

⚠️ 命中 ≠ 缺陷，必须逐条人工核对（先核故事前提：谁在世、谁在场、过户状态）。
⚠️ 「无命中」也可能只是本脚本口径没覆盖 ⇒ 仍需人工通读。
"""
import argparse
import importlib.util
import json
import re
import sys
from difflib import SequenceMatcher

# ── 在场类词汇 ────────────────────────────────────────────────────────────────
# desc 侧：表示「这些人同处一室 / 围在某人旁边」
DESC_COPRESENCE = re.compile(
    r'(面前|围着|围在|身旁|身边|旁边|一起|跟前|面前吵|面前争|面前谈|当面|同桌|同屋)'
)
# prompt 侧：表示「这些人已经不在场 / 画的是事后 / 空座位」
# ⚠️ 不要把 alone / no one 放进这里 —— 「an elderly man sitting alone」在很多条目里
#    是**合法**的画面（独居主题），放进来会造成整池假阳性。
PROMPT_ABSENT = re.compile(
    r'\b(passing|passed away|deceased|after (his|her|their|the) death|'
    r'after (his|her|their|the) passing|empty (chair|armchair|seat|room|sofa)|'
    r'vacant)\b'
)
# prompt 侧：表示「画面里有人」（在场的正向信号）
PROMPT_PRESENT = re.compile(
    r'\b(seated|sitting|standing|holding|gripping|leaning|reaching|'
    r'beside|next to|around him|around her|around the table|watching)\b'
)


def load_pool(path):
    spec = importlib.util.spec_from_file_location("pool_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def topics_of(mod):
    """头条号选题池是三文件拼装的 —— 顶层 TOPICS_POOL 之外还要合并 EXTRA_TOPICS。"""
    out = list(getattr(mod, "TOPICS_POOL", []) or [])
    seen = {id(t) for t in out}
    for attr in ("EXTRA_TOPICS", "EXTRA_MICRO_TOPICS"):
        for t in (getattr(mod, attr, []) or []):
            if id(t) not in seen:
                out.append(t)
                seen.add(id(t))
    return out


def images_of(topic):
    """配图侧内部是多落点：cover_prompt 一个 + in_image_prompts[*] N 个（列表，逐项）。"""
    imgs = []
    cov = (topic.get("cover_prompt") or "").strip()
    if cov:
        imgs.append({"where": "cover", "desc": "", "prompt": cov})
    for i, im in enumerate(topic.get("in_image_prompts") or []):
        if isinstance(im, dict):
            imgs.append({
                "where": f"in_image_prompts[{i}]",
                "desc": (im.get("desc") or "").strip(),
                "prompt": (im.get("prompt") or "").strip(),
            })
    return imgs


def check_presence(entries):
    """desc 说共处 ⇒ prompt 不得画「不在场/事后/空椅子」，且最好能读出有人在场。"""
    hits = []
    for e in entries:
        d, p = e["desc"], e["prompt"]
        if not d or not p:
            continue
        if not DESC_COPRESENCE.search(d):
            continue
        absent = PROMPT_ABSENT.search(p)
        present = PROMPT_PRESENT.search(p)
        if absent and not present:
            hits.append({
                "where": e["where"],
                "desc": d,
                "prompt": p,
                "reason": "desc 写共处/在场，但 prompt 画的是不在场/事后/空椅子 ⇒ 配图把在场的人画没了",
                "signals": {"absent": absent.group(0), "present": None},
            })
        elif absent and present:
            hits.append({
                "where": e["where"],
                "desc": d,
                "prompt": p,
                "reason": "prompt 同时出现「不在场」与「有人」信号 ⇒ 需人工判定画面主体",
                "signals": {"absent": absent.group(0), "present": present.group(0)},
            })
    return hits


def _strip_boilerplate(prompt, boilerplate):
    """剥掉全池样板词（风格/光线/参数尾巴）后再比相似度。

    ⚠️ 为什么必须剥：这些词出现在 88–100% 的 prompt 里，留着会把**任意两张**
    图的相似度抬高 0.1～0.2 ⇒ 离群判据失效（假阳性）。
    """
    s = prompt
    for tok in boilerplate:
        s = re.sub(re.escape(tok), " ", s, flags=re.I)
    s = re.sub(r"\s+", " ", s)
    return s.strip(" ,")


def _pool_boilerplate(prompts, min_ratio=0.70):
    """找出在全池 prompt 中出现率 ≥ min_ratio 的 token = 样板词集合。"""
    from collections import Counter
    c = Counter()
    for p in prompts:
        for tok in set(re.split(r"[,\s]+", (p or "").lower())):
            if tok:
                c[tok] += 1
    n = len(prompts) or 1
    return tuple(tok for tok, cnt in c.items() if cnt / n >= min_ratio)


def check_collision(entries, min_gap=0.08, boilerplate=None):
    """同篇 N 张配图两两算相似度；最高分与次高分差值过小 ⇒ 离群判据失效 ⇒ 报出排序。

    ⚠️ 2026-12-25 修正：**必须先剥掉全池样板词**再算相似度。
    本池 60 条 prompt 里 `documentary photography` / `no text` / `--ar 16:9 --v 6`
    出现在 88–100% 的 prompt 中 ⇒ 这段公共尾巴会把**任意两张**图的相似度
    抬高 0.1～0.2 ⇒ 原始分数被样板词主导 ⇒ 离群判据失效（假阳性）。
    ⇒ 修法 = 先剥离「全池出现率 ≥ 阈值」的样板词，再算 ratio。
    """
    boilerplate = boilerplate or ()
    ps = [(e["where"], _strip_boilerplate(e["prompt"], boilerplate)) for e in entries if e["prompt"]]
    pairs = []
    for a in range(len(ps)):
        for b in range(a + 1, len(ps)):
            r = SequenceMatcher(None, ps[a][1], ps[b][1]).ratio()
            pairs.append({"a": ps[a][0], "b": ps[b][0], "ratio": round(r, 3)})
    if len(pairs) < 2:
        return [], pairs
    pairs.sort(key=lambda x: -x["ratio"])
    top = pairs[0]
    rest = [p for p in pairs[1:] if p["ratio"] < top["ratio"]]
    gap = top["ratio"] - (rest[0]["ratio"] if rest else 0.0)
    out = []
    # 离群：最高分明显高于其它对 ⇒ 它是可疑的雷同对
    if top["ratio"] >= 0.45 and gap >= min_gap:
        out.append({
            "pair": [top["a"], top["b"]],
            "ratio": top["ratio"],
            "runner_up": rest[0]["ratio"] if rest else None,
            "gap": round(gap, 3),
            "reason": "同篇两张配图的 prompt 相似度离群 ⇒ 画面几乎一样，读者以为图没换",
        })
    return out, pairs


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument("--pool", required=True, help="生成器 .py 路径")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args()
    except SystemExit as e:
        if e.code not in (0, None):
            sys.stderr.write("scan_image_presence_and_collision: 参数用错（见 --help）\n")
            raise SystemExit(2)

    try:
        mod = load_pool(args.pool)
    except Exception as e:
        sys.stderr.write(f"scan_image_presence_and_collision: 装配失败 {e!r}\n")
        raise SystemExit(2)

    topics = topics_of(mod)
    if not topics:
        sys.stderr.write("scan_image_presence_and_collision: 装配不出选题池\n")
        raise SystemExit(2)

    presence_hits, collision_hits, all_pairs = [], [], []
    # 先算出全池样板词（跨全部方向），再逐方向算相似度
    all_prompts = []
    for t in topics:
        for e in images_of(t):
            if e["prompt"]:
                all_prompts.append(e["prompt"])
    boilerplate = _pool_boilerplate(all_prompts)
    for t in topics:
        entries = images_of(t)
        direction = t.get("direction") or t.get("title") or "?"
        for h in check_presence(entries):
            h["direction"] = direction
            presence_hits.append(h)
        cols, pairs = check_collision(entries, boilerplate=boilerplate)
        all_pairs.extend([dict(p, direction=direction) for p in pairs])
        for c in cols:
            c["direction"] = direction
            collision_hits.append(c)

    if args.json:
        print(json.dumps({
            "presence_hits": presence_hits,
            "collision_hits": collision_hits,
            "pairs": all_pairs,
        }, ensure_ascii=False, indent=2))
        return 0

    print("═" * 60)
    print("① 配图在场链（缺陷族七十九）")
    if not presence_hits:
        print("  （无命中）")
    for h in presence_hits:
        print(f"  ⚠️  [{h['direction']}] {h['where']}")
        print(f"      desc  : {h['desc'][:70]}")
        print(f"      prompt: {h['prompt'][:90]}")
        print(f"      理由  : {h['reason']}")

    print("═" * 60)
    print("② 篇内配图撞车（缺陷族八十）")
    if not collision_hits:
        print("  （无命中）")
    for c in collision_hits:
        print(f"  ⚠️  [{c['direction']}] {c['pair'][0]}  ↔  {c['pair'][1]}")
        print(f"      相似度 {c['ratio']}（次高 {c['runner_up']}，差值 {c['gap']}）")
        print(f"      理由  : {c['reason']}")

    print("═" * 60)
    print("ℹ️  全部配图对相似度（人工核对用）")
    for p in sorted(all_pairs, key=lambda x: -x["ratio"])[:12]:
        print(f"    [{p['direction']}] {p['a']} ↔ {p['b']} : {p['ratio']}")

    print("═" * 60)
    print("⚠️ 本脚本是【粗筛】。命中 ≠ 缺陷 —— 必须逐条人工核对后再改文案。")
    print("   ⚠️ 「无命中」也可能只是本脚本口径没覆盖 ⇒ 仍需人工通读。")
    print("   ⚠️ 判别口诀：先核故事前提（谁在世 / 谁在场 / 过户状态）再判。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
