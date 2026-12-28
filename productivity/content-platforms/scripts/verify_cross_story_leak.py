#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨故事配角泄漏链探测器（缺陷族八十三）+ 隔离 harness 正确姿势（缺陷族八十四）

用途
----
① 扫「故事A 的配角 ∩ 故事B 侧（story_b / story_b_ending / ext_b）」⇒ 找跨故事配角泄漏
   （= 空间绑定链 §8aa 的「人物侧」落点；§8aa 只查 story_b 首句，本脚本查全文）
② 当场判定每处命中是「真缺陷」还是「house style（显式对比句式）」⇒ 避免误改对的文案
③ 零生产污染：只读生产池 + 生产 history，不写任何生产文件、不重跑生产脚本

用法
----
    python3 verify_cross_story_leak.py \
        --pool   /home/ubuntu/.hermes/cron/scripts/toutiao-article-daily.py \
        --extensions /home/ubuntu/.hermes/cron/scripts/toutiao_story_extensions.py \
        [--json]

退出码
------
    0 = 跑完（**不代表没有缺陷** —— 判定必须人工看输出表）
    1 = 有真缺陷（存在「无对比句式 + 配角从未在故事B 出场」的命中）
    2 = 工具/参数用错（文件不存在 / 装配不出池）

⚠️ **命中 ≠ 缺陷**：本脚本按 §八十三 的判定公式给出「真缺陷 / house style」两档，
   但**最终判定仍须人工核对**（§N 纪律：粗筛不是判定器）。

🔴 **归属纪律（本脚本最容易踩的坑）**：`ext_a` 属**故事A** 侧、`ext_b` 属**故事B** 侧。
   把 ext_a 算进故事B ⇒ 必假报（2026-12-28 当晚 harness 第一版就错在这里）。

🔴 **首次落地必须做反向验证（§D 三步验证，本技能最常踩的坑：脚本新增即腐烂）**
   「脚本存在 + 语法正确」**证明不了规则接上了** ⇒ 首次运行必须走完三步：
   ① **正例不报**：对**修复后**的生产池跑 ⇒ 远居赡养等已修方向**不应**报真缺陷
      （2026-12-28 修复后预期：命中 2 处，全部 house style，真缺陷 0 ⇒ exit 0）
   ② **反例必报**：用**修复前的备份**当反例跑 ⇒ 必须报出真缺陷且 exit 1
      （反例来源：`~/.hermes/cron/scripts/toutiao_topics_extra.py.bak_20261227_2115`
      与 `toutiao_story_extensions.py.bak_20261227_2115` —— 那是老孟还在泄漏时的版本）
      ```bash
      python3 verify_cross_story_leak.py \
        --pool ~/.hermes/cron/scripts/toutiao_topics_extra.py.bak_20261227_2115 \
        --extensions ~/.hermes/cron/scripts/toutiao_story_extensions.py.bak_20261227_2115
      # 期望：命中里含「远居赡养」且 verdict=REAL-DEFECT，exit 1
      ```
   ③ **跨池型不误报**：确认「house style」档里**没有**被误判成真缺陷的方向
      （当晚预期：《晚年孤独》老王 / 《随礼人情》老周 ⇒ house style，不改）
   ⚠️ **只有跑完这三步才能声称「规则生效」**；只跑干净内容 exit 0 证明不了任何事。
"""
import argparse
import importlib.util
import json
import os
import re
import sys

# 常见姓氏（用于「老 + 单字且是姓氏」与「姓 + 称谓」两种人名形态）
SUR = (
    "赵李孙陈顾钱周吴郑王冯朱秦尤许何吕施张孔曹严华金魏陶姜谢邹柏窦章苏潘葛范彭鲁韦"
    "马苗方俞任袁柳史唐费廉岑薛雷贺倪汤滕殷罗毕郝邬安常傅卞齐康伍余元孟平黄穆萧尹姚邵"
    "汪祁毛贝臧伏戴谈宋庞熊纪舒屈祝董梁杜阮蓝闵席季麻强贾路娄危江童颜郭梅盛林刁钟徐邱骆"
    "高夏蔡田樊胡凌霍虞万柯管卢莫房解应宗丁邓郁单杭洪包左石崔吉龚程嵇邢裴陆荣翁荀羊惠甄"
    "曲封储靳糜井段富巫焦巴牧山谷车侯班秋仲伊宫宁仇栾甘厉祖武符刘景詹龙叶幸司韶黎印宿白"
    "怀蒲鄂索赖卓蔺屠蒙池乔翟谭姬申堵冉雍桑桂牛通边燕浦尚农温庄晏柴瞿阎充慕连茹艾鱼容向"
    "古易戈廖步耿满国文寇广师巩聂晁敖冷辛阚简饶沙鞠丰巢关相查后荆红权盖桓公"
)
TITLES = "大爷|大妈|大娘|大伯|叔|婶|姨|婆|老师|师傅|师|头|哥|嫂"

# 「显式对比句式」—— 命中这些说明读者明确知道这是「另一个人的另一套做法」
CONTRAST_PAT = re.compile(
    r"(完全不一样|做法不一样|不一样|同样是|另一套|他采取了|另一个)"
)

_p_laolao = re.compile(r"老([" + SUR + r"])[一-龥]?")
_p_sur_title = re.compile(r"([" + SUR + r"])(?:" + TITLES + r")")


def names(text):
    """抽取人名。老+单字且是姓氏 / 姓+称谓（称谓后缀不可选，否则退化成找姓氏字开头的词）。"""
    out = set()
    if not text:
        return out
    out |= {"老" + x for x in _p_laolao.findall(text)}
    out |= set(_p_sur_title.findall(text))
    return out


def load_module(path, name):
    if not os.path.exists(path):
        raise SystemExit("工具/参数用错：文件不存在 → %s" % path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def collect(topic, ext_pair):
    """返回 (故事A侧人名, 故事B侧人名, story_b首句)。"""
    a, b = set(), set()
    for k in ("story_a", "story_a_dialogue", "story_a_ending", "hook"):
        a |= names(topic.get(k) or "")
    for k in ("story_b", "story_b_ending"):
        b |= names(topic.get(k) or "")
    if ext_pair:
        ext_a, ext_b = ext_pair[0], ext_pair[1]
        a |= names(ext_a)          # ⚠️ ext_a ⇒ 故事A 侧
        b |= names(ext_b)          # ⚠️ ext_b ⇒ 故事B 侧
    first = (topic.get("story_b") or "").split("\n")[0]
    return a, b, first


def main():
    ap = argparse.ArgumentParser(description="跨故事配角泄漏链探测器")
    ap.add_argument("--pool", required=True, help="生成器脚本路径（TOPICS_POOL 所在文件）")
    ap.add_argument("--extensions", help="扩写段池路径（STORY_EXTENSIONS 所在文件）")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    try:
        pool_mod = load_module(args.pool, "toutiao_pool")
        ext_mod = load_module(args.extensions, "toutiao_ext") if args.extensions else None
    except SystemExit:
        raise
    except Exception as e:
        raise SystemExit("工具/参数用错：装配不出池 → %r" % (e,))

    topics = getattr(pool_mod, "TOPICS_POOL", None)
    if not topics:
        raise SystemExit("工具/参数用错：--pool 指向的脚本没有 TOPICS_POOL（是否指错文件？）")
    exts = getattr(ext_mod, "STORY_EXTENSIONS", {}) if ext_mod else {}

    rows = []
    for t in topics:
        d = t.get("direction")
        a, b, first = collect(t, exts.get(d))
        inter = {x for x in (a & b) if len(x) >= 2}
        if not inter:
            continue
        # 判定公式（§八十三）
        #   是缺陷 ⟸ 无显式对比句式 ∧ 该配角在故事B 的空间里从未出场
        #   不是缺陷 ⟸ story_b 首句显式点名对比
        has_contrast = bool(CONTRAST_PAT.search(first))
        # 配角是否在故事B 正文里真正出场（不只是被提到）
        sb_text = (t.get("story_b") or "") + (t.get("story_b_ending") or "")
        if exts.get(d):
            sb_text += exts[d][1]
        appears_in_b = any(x in sb_text for x in inter)
        verdict = "house-style" if (has_contrast and appears_in_b) else "REAL-DEFECT"
        rows.append({
            "direction": d,
            "shared_names": sorted(inter),
            "story_b_first": first[:80],
            "has_contrast_phrase": has_contrast,
            "shared_name_appears_in_story_b": appears_in_b,
            "verdict": verdict,
        })

    real = [r for r in rows if r["verdict"] == "REAL-DEFECT"]

    if args.json:
        print(json.dumps({"rows": rows, "real_defects": len(real)}, ensure_ascii=False, indent=2))
    else:
        print("=" * 74)
        print("跨故事配角泄漏链扫描（缺陷族八十三）")
        print("=" * 74)
        if not rows:
            print("✅ 无命中（故事A 配角未出现在故事B 侧）")
        for r in rows:
            mark = "🔴 真缺陷" if r["verdict"] == "REAL-DEFECT" else "⚪ house style（不改）"
            print("\n[%s]  %s" % (r["direction"], mark))
            print("   共享人名 : %s" % r["shared_names"])
            print("   story_b首句: %s" % r["story_b_first"])
            print("   显式对比句式=%s  配角在故事B出场=%s"
                  % (r["has_contrast_phrase"], r["shared_name_appears_in_story_b"]))
        print("\n" + "-" * 74)
        print("命中 %d 处（真缺陷 %d / house style %d）"
              % (len(rows), len(real), len(rows) - len(real)))
        if real:
            print("🔴 真缺陷 ⇒ 修法：改 story_b 与 ext_b（不动故事A 的该配角、不动 golden1）")
        print("⚠️ 命中 ≠ 缺陷：house style 判定基于「story_b 首句有显式对比句式」，")
        print("   最终仍须人工核对（§N 纪律：粗筛不是判定器）。")

    return 1 if real else 0


if __name__ == "__main__":
    sys.exit(main())
