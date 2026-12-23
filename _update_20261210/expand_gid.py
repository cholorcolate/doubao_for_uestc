"""展开 gid 群组，取得真实子板块 fid 列表"""

import json
import os
import re
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"
GIDS = [("427", "前程似锦"), ("273", "成电校园"), ("95", "科技学术"), ("201", "生活信息")]


def main():
    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")

    result = {}
    for gid, gname in GIDS:
        html = c.get_page(f"{c.base_url}/forum.php?gid={gid}")
        if not html:
            print(f"{gname} gid={gid} 抓取失败")
            continue
        # 群组页内的子板块链接：forum.php?mod=forumdisplay&fid=NNN
        pairs = re.findall(r'forum\.php\?mod=forumdisplay&(?:amp;)?fid=(\d+)"[^>]*>([^<]{1,30})<', html)
        seen = {}
        for fid, name in pairs:
            name = name.strip()
            if fid and name and fid not in seen:
                seen[fid] = name
        # 过滤掉 gid 自身（Discuz 群组页也会带 fid=gid 的自链接）
        seen.pop(gid, None)
        result[gid] = {"gname": gname, "boards": seen}
        print(f"\n{gname} (gid={gid}) 展开出 {len(seen)} 个子板块：")
        for fid, name in seen.items():
            print(f"  {fid}\t{name}")

    out = os.path.join(DATA_DIR, "gid_boards.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n保存到 {out}")


if __name__ == "__main__":
    main()
