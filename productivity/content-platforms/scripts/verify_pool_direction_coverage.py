#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""🔴 全池方向覆盖率断言（缺陷族八十七 / §8tt 的前置元规则）

背景（2027-01-01 实测，第 130 天）：
  上一晚的「全池母题回扫」名义上覆盖全池，实际只覆盖 8/10 个方向
  —— 《再婚财产》与《远居赡养》被漏掉，而《再婚财产》恰好就是当晚投递的篇目。
  ⇒ 根因 = 「全池」掩盖了一个**手写清单**；漏项不可见。
  ⇒ 本脚本把「我这一轮实际扫了哪几个方向」变成**可断言的事实**。

用法：
  # ① 只看池里有哪些方向（生产三文件拼装后已 merge 完毕）
  python3 verify_pool_direction_coverage.py --pool ~/.hermes/cron/scripts/toutiao-article-daily.py

  # ② 断言「本轮扫过的方向集合」== 池里全部方向（把 --scanned 换成你本轮实际扫的）
  python3 verify_pool_direction_coverage.py \
      --pool ~/.hermes/cron/scripts/toutiao-article-daily.py \
      --scanned 再婚财产 远居赡养 晚年孤独 兄弟姐妹 遗产分配 亲戚恩怨 \
                随礼人情 房产纠纷 赡养义务 养老院

  # ③ 断言「今晚要发的方向」在扫描清单里（每晚必问的一句）
  python3 verify_pool_direction_coverage.py \
      --pool ~/.hermes/cron/scripts/toutiao-article-daily.py \
      --scanned <本轮扫过的...> --tonight 再婚财产

退出码语义（与 content-platforms SKILL.md §C 一致）：
  0 = 覆盖完整
  1 = 有漏扫方向 / 今晚方向不在清单里   ← 内容侧问题：补扫
  2 = 参数用错 / 池装配不出正文          ← 工具侧问题：改参数或修工具
"""
import argparse
import importlib.util
import os
import sys


def load_pool(pool_path):
    """import 生产脚本（文件名带连字符 ⇒ 必须用 spec_from_file_location）。"""
    if not os.path.exists(pool_path):
        print(f"❌ 池文件不存在: {pool_path}", file=sys.stderr)
        sys.exit(2)
    spec = importlib.util.spec_from_file_location("_pool_mod", pool_path)
    if spec is None or spec.loader is None:
        print(f"❌ 无法加载池文件（spec 为 None）: {pool_path}", file=sys.stderr)
        sys.exit(2)
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:  # noqa: BLE001
        print(f"❌ 装配池失败（工具侧问题）: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(2)
    if not hasattr(mod, "TOPICS_POOL"):
        print("❌ 池里没有 TOPICS_POOL（工具侧问题）", file=sys.stderr)
        sys.exit(2)
    return mod


def pool_directions(mod):
    """池里实际存在的方向集合（长文池 + 微头条池合并去重）。"""
    dirs = set()
    for attr in ("TOPICS_POOL", "MICRO_TOPICS_POOL"):
        for t in getattr(mod, attr, []) or []:
            d = (t or {}).get("direction")
            if d:
                dirs.add(d)
    return sorted(dirs)


def main():
    ap = argparse.ArgumentParser(description="全池方向覆盖率断言")
    ap.add_argument("--pool", required=True, help="生产池脚本路径")
    ap.add_argument("--scanned", nargs="*", default=None,
                    help="本轮实际扫过的方向名（空格分隔）")
    ap.add_argument("--tonight", default=None,
                    help="今晚实际投递的方向名")
    args = ap.parse_args()

    mod = load_pool(args.pool)
    all_dirs = pool_directions(mod)

    print(f"池内方向数: {len(all_dirs)}")
    for d in all_dirs:
        print(f"  · {d}")

    if args.scanned is None:
        print("\nℹ️ 未传 --scanned ⇒ 只做池清单展示，不做覆盖率判定（exit 0）")
        return 0

    scanned = set(args.scanned)
    missing = sorted(set(all_dirs) - scanned)
    extra = sorted(scanned - set(all_dirs))

    if extra:
        print(f"\n⚠️ --scanned 里有池中不存在的方向（拼写错误?）: {extra}")

    rc = 0
    if missing:
        print(f"\n❌ 漏扫方向 {len(missing)} 个: {missing}")
        print("   ⇒ 纪律：同族缺陷必须**全池**回扫；漏扫的方向 = 读者照样读得到")
        rc = 1
    else:
        print(f"\n✅ 覆盖率完整: {len(scanned)}/{len(all_dirs)}")

    if args.tonight:
        if args.tonight in scanned:
            print(f"✅ 今晚投递方向《{args.tonight}》在扫描清单里")
        else:
            print(f"❌ 今晚投递方向《{args.tonight}》**不在**扫描清单里 ⇒ 今晚读者会读到未修版本")
            rc = 1

    return rc


if __name__ == "__main__":
    sys.exit(main())
