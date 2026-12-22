#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
扩写段场景时序链 / 配图物件持有链 / 扩写段↔dialogue 双反应 / 同构复读
—— 缺陷族七十一~七十四 的确定性探测（2026-12-22 实测）。

这四族当晚五检查器全绿仍漏报，本脚本把它们变成可复跑的粗筛。
命中 ≠ 缺陷 —— 必须逐条人工核对（与 scan_pool_defects.py 同一纪律）。

用法：
    python3 scan_extension_scene_and_dual_response.py \
        --pool ~/.hermes/cron/scripts/toutiao-article-daily.py \
        [--extensions ~/.hermes/cron/scripts/toutiao_story_extensions.py]

退出码：
    0 = 跑完（可能有命中，请人工核对）
    2 = 工具/参数用错（不是内容有问题）
"""

import argparse
import importlib.util
import os
import re
import sys

# ── 时点词表（用于「时点序列」判定，序数越大 = 越晚）────────────────────────
TIME_ORDER = [
    ("刚", 0), ("头一天", 1), ("头天晚上", 1), ("昨天", 1), ("第二天", 2),
    ("第三天", 3), ("当天", 3), ("那天下午", 3), ("这天下午", 3),
    ("开庭前", 4), ("调解室", 4), ("那天晚上", 4),
    ("开庭当天", 5), ("开庭那天", 5), ("法院", 5), ("判决", 6),
]

# ── 「沉默/无人开口」类绝对断言（出现在 dialogue 里 = 高危）──────────────────
SILENCE_CLAIMS = [
    "没一个吭声", "没人吭声", "一声不吭", "都没说话", "没有一个人说话",
    "谁都没吭声", "全都闭着嘴", "鸦雀无声",
]

# ── 「当场开口/有人反应」类动作（出现在扩写段里 = 高危）──────────────────────
SPOKE_CLAIMS = [
    "嘟囔", "嘟哝", "插嘴", "嘀咕", "搭腔", "接话", "开口说",
    "当场说", "当场就", "冷不丁说", "小声说",
]

# ── 配图 prompt 里的「产权证件类」物件 ─────────────────────────────────────
DEED_PROMPT_WORDS = ["deed", "property title", "certificate", "ownership certificate",
                     "property certificate", "house deed", "title deed"]

# ── 正文里的「已过户」事实 ──────────────────────────────────────────────────
TRANSFERRED_FACTS = ["过户", "房产证", "房本", "红本", "产权证", "不动产证"]


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def time_rank(text):
    """返回文本里最晚的时点序数；找不到返回 None。"""
    best = None
    for word, rank in TIME_ORDER:
        if word in text:
            best = rank if best is None else max(best, rank)
    return best


def get_field(t, *names):
    for n in names:
        v = t.get(n)
        if v:
            return v
    return ""


def strip_tags(html):
    return re.sub(r"<[^>]+>", "", html)


def check_timing_chain(pool, ext_map, report):
    """缺陷族七十一：扩写段时点晚于 dialogue 时点 ⇒ 渲染后时间倒流。"""
    for t in pool:
        d = t.get("direction", "?")
        ext_a = ext_map.get(d, ("", ""))[0]
        dialogue = get_field(t, "story_a_dialogue", "dialogue")
        ending = get_field(t, "story_a_ending")
        if not ext_a or not dialogue:
            continue
        r_ext = time_rank(ext_a)
        r_dlg = time_rank(dialogue)
        if r_ext is None or r_dlg is None:
            continue
        if r_ext > r_dlg:
            report.append({
                "family": "71-ext-scene-order",
                "direction": d,
                "detail": (f"ext_a 时点序 {r_ext} > dialogue 时点序 {r_dlg} "
                           f"⇒ 渲染后时间倒流（ext_a 排在 dialogue 之前）"),
                "ext_head": ext_a[:60],
                "dlg_head": dialogue[:60],
                "ext_tail": ext_a[-60:],
                "ending_head": ending[:60],
            })


def check_deed_prompt_chain(pool, ext_map, report):
    """缺陷族七十二：正文已过户/持证，封面或文中配图 prompt 仍画产权证。"""
    for t in pool:
        d = t.get("direction", "?")
        ext_a, ext_b = ext_map.get(d, ("", ""))
        prose = " ".join([
            get_field(t, "hook"), get_field(t, "story_a"), get_field(t, "story_b"),
            get_field(t, "viewpoint"), get_field(t, "action"),
            get_field(t, "golden1"), get_field(t, "golden2"), get_field(t, "golden3"),
            ext_a, ext_b,
        ])
        transferred = [w for w in TRANSFERRED_FACTS if w in prose]
        if not transferred:
            continue
        prompts = []
        cp = get_field(t, "cover_prompt")
        if cp:
            prompts.append(("cover_prompt", cp))
        for i, ip in enumerate(t.get("in_image_prompts", []) or []):
            if isinstance(ip, dict) and ip.get("prompt"):
                prompts.append((f"in_image_prompts[{i}].prompt", ip["prompt"]))
        for label, prompt in prompts:
            low = prompt.lower()
            hits = [w for w in DEED_PROMPT_WORDS if w in low]
            if hits:
                report.append({
                    "family": "72-prompt-deed-chain",
                    "direction": d,
                    "detail": (f"{label} 画了产权证类物件 {hits}，"
                               f"但正文已声明 {transferred} ⇒ 封面替文章反面作证"),
                    "ext_head": "",
                    "dlg_head": "",
                    "ext_tail": "",
                    "ending_head": "",
                })


def check_dual_response(pool, ext_map, report):
    """缺陷族七十三：扩写段有人当场开口，dialogue 却断言全场沉默。"""
    for t in pool:
        d = t.get("direction", "?")
        ext_a, ext_b = ext_map.get(d, ("", ""))
        dialogue = get_field(t, "story_a_dialogue", "dialogue")
        if not dialogue:
            continue
        silence = [w for w in SILENCE_CLAIMS if w in dialogue]
        if not silence:
            continue
        spoke = [w for w in SPOKE_CLAIMS if w in ext_a or w in ext_b]
        if spoke:
            report.append({
                "family": "73-ext-dialogue-dual-response",
                "direction": d,
                "detail": (f"扩写段有人当场开口 {spoke}，"
                           f"dialogue 却断言 {silence} ⇒ 同一时刻双反应"),
                "ext_head": "",
                "dlg_head": dialogue[:60],
                "ext_tail": "",
                "ending_head": "",
            })


def _normalize(text):
    """去标点 + 归一化单字代词（同 §H 的代词人称变体口径）。"""
    s = re.sub(r"[^一-鿿]", "", text)
    for p in ("您", "咱", "她", "他", "我"):
        s = s.replace(p, "他")
    return s


def _lcs(a, b):
    """最长公共子串。"""
    best = ""
    if not a or not b:
        return best
    for i in range(len(a)):
        for j in range(i + 8, len(a) + 1):
            if a[i:j] in b and j - i > len(best):
                best = a[i:j]
    return best


def _skeleton(text):
    """挖空主语/量词后的骨架 —— 用于同构复读判定（挖掉首句的主语名词）。"""
    s = _normalize(text)
    # 去掉常见的「主语 + 动词」开头：挖掉句首连续的 2-4 字名词短语
    s = re.sub(r"^(他|她|我|你|咱|这|那|一)?[一-鿿]{0,3}(纸|本|子|儿|手|里|上|在|把|用|是|说|问|答)", "□", s)
    return s


def check_isomorphic_echo(pool, ext_map, report, threshold=8):
    """缺陷族七十四：同构复读（只换主语/量词）—— 逐字公共子串够不着的那一类。"""
    fields = ("title", "hook", "story_a", "story_a_dialogue", "story_a_ending",
              "story_b", "story_b_ending", "viewpoint", "action",
              "golden1", "golden2", "golden3")
    for t in pool:
        d = t.get("direction", "?")
        ext_a, ext_b = ext_map.get(d, ("", ""))
        vals = {}
        for f in fields:
            v = t.get(f)
            if v:
                vals[f] = v
        if ext_a:
            vals["ext_a"] = ext_a
        if ext_b:
            vals["ext_b"] = ext_b
        keys = sorted(vals)
        for i in range(len(keys)):
            for j in range(i + 1, len(keys)):
                k1, k2 = keys[i], keys[j]
                v1, v2 = vals[k1], vals[k2]
                if not v1 or not v2:
                    continue
                n1, n2 = _normalize(v1), _normalize(v2)
                lit = _lcs(n1, n2)
                if len(lit) >= threshold:
                    report.append({
                        "family": "74-isomorphic-echo(literal)",
                        "direction": d,
                        "detail": f"{k1} ↔ {k2} 逐字复读 {len(lit)} 字：{lit[:24]}",
                        "ext_head": "", "dlg_head": "", "ext_tail": "", "ending_head": "",
                    })
                    continue
                # 逐字不够 ⇒ 试骨架（只换主语的同构复读）
                sk1, sk2 = _skeleton(v1), _skeleton(v2)
                if len(sk1) >= 6 and len(sk2) >= 6:
                    sk = _lcs(sk1, sk2)
                    if len(sk) >= threshold:
                        report.append({
                            "family": "74-isomorphic-echo(skeleton)",
                            "direction": d,
                            "detail": (f"{k1} ↔ {k2} 同构复读（骨架 {len(sk)} 字）：{sk[:24]}"
                                       f" ⇒ 逐字公共子串只有 {len(lit)} 字，低于阈值"),
                            "ext_head": "", "dlg_head": "", "ext_tail": "", "ending_head": "",
                        })


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True, help="生成器脚本路径（TOPICS_POOL 所在文件）")
    ap.add_argument("--extensions", default=None, help="扩写池脚本路径（STORY_EXTENSIONS）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.pool):
        print(f"[工具侧] pool 文件不存在: {args.pool}", file=sys.stderr)
        return 2
    try:
        main_mod = load_module(args.pool, "pool_mod")
    except Exception as e:
        print(f"[工具侧] 加载 pool 失败: {type(e).__name__}: {e}", file=sys.stderr)
        return 2

    pool = getattr(main_mod, "TOPICS_POOL", None)
    if not pool:
        print("[工具侧] 该模块没有 TOPICS_POOL（--pool 指向错文件？）", file=sys.stderr)
        return 2

    ext_map = {}
    if args.extensions:
        if not os.path.exists(args.extensions):
            print(f"[工具侧] extensions 文件不存在: {args.extensions}", file=sys.stderr)
            return 2
        try:
            ext_mod = load_module(args.extensions, "ext_mod")
        except Exception as e:
            print(f"[工具侧] 加载 extensions 失败: {type(e).__name__}: {e}", file=sys.stderr)
            return 2
        ext_map = dict(getattr(ext_mod, "STORY_EXTENSIONS", {}) or {})

    report = []
    check_timing_chain(pool, ext_map, report)
    check_deed_prompt_chain(pool, ext_map, report)
    check_dual_response(pool, ext_map, report)
    check_isomorphic_echo(pool, ext_map, report)

    if args.json:
        import json
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if not report:
        print("无命中（注意：命中 ≠ 缺陷；无命中也可能是本脚本口径没覆盖 ⇒ 仍需人工通读）")
        return 0

    print(f"共 {len(report)} 处命中（**命中 ≠ 缺陷，必须逐条人工核对**）：\n")
    for r in report:
        print(f"[{r['family']}] 《{r['direction']}》")
        print(f"  {r['detail']}")
        if r.get("ext_head"):
            print(f"  ext_a 首 : {r['ext_head']}")
            print(f"  ext_a 末 : {r['ext_tail']}")
        if r.get("dlg_head"):
            print(f"  dialogue : {r['dlg_head']}")
        if r.get("ending_head"):
            print(f"  ending   : {r['ending_head']}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
