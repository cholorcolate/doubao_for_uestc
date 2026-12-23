"""导出 gid 页面 HTML 并定位子板块区域结构"""

import os
import re
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"
OUT_DIR = os.path.join(DATA_DIR, "_diag")
GIDS = [("427", "前程似锦"), ("273", "成电校园"), ("95", "科技学术"), ("201", "生活信息")]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")

    for gid, gname in GIDS:
        html = c.get_page(f"{c.base_url}/forum.php?gid={gid}")
        if not html:
            print(gid, "抓取失败")
            continue
        path = os.path.join(OUT_DIR, f"gid_{gid}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"\n=== gid={gid} {gname} len={len(html)} -> {path}")

        # 找群组标题区域：Discuz 群组页一般是 <div id="pt"> 面包屑 + 子板块表格
        for marker in ('id="subforum"', 'class="bm"', 'fl_g', 'subforum', 'mtitle', 'threadlist'):
            print(f"  marker {marker}: {html.count(marker)}")

        # 面包屑
        m = re.search(r'<div id="pt".*?</div>', html, re.S)
        if m:
            text = re.sub(r"<[^>]+>", " ", m.group(0))
            print("  面包屑:", re.sub(r"\s+", " ", text).strip()[:200])

        # 所有含 fid= 的链接里，取出现顺序最后 40 个（导航在前，正文在后）
        links = re.findall(r'href="([^"]*forumdisplay[^"]*fid=(\d+))"[^>]*>([^<]{0,30})', html)
        uniq = []
        for href, fid, name in links:
            uniq.append((fid, name.strip(), href))
        print(f"  forumdisplay 链接 {len(uniq)} 个，最后 12 个：")
        for fid, name, href in uniq[-12:]:
            print(f"    fid={fid}\t{name}\t{href[:80]}")


if __name__ == "__main__":
    main()
