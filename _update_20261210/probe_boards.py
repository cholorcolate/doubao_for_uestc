"""探测候选 fid 是否为有效板块，并取板块名与首页最新主题 tid"""

import json
import os
import re
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"
CANDIDATES = ["134", "183", "214", "256", "259", "260", "261", "262", "263",
              "267", "308", "313", "378", "383", "387", "389", "395"]


def main():
    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")

    alive = {}
    for fid in CANDIDATES:
        url = f"{c.base_url}/forum.php?mod=forumdisplay&fid={fid}"
        html = c.get_page(url)
        if not html:
            print(f"fid={fid}\t无响应/302")
            continue
        tids = re.findall(r"normalthread_(\d+)", html)
        # 板块标题：<title> 或 h1
        m = re.search(r"<title>([^<]{1,60})</title>", html)
        title = m.group(1).strip() if m else ""
        title = re.sub(r"\s*-\s*清水河畔.*$", "", title)
        maxTid = max((int(t) for t in tids), default=0)
        if tids:
            alive[fid] = {"name": title, "threads": len(tids), "maxTid": str(maxTid)}
            print(f"fid={fid}\t有效\t主题 {len(tids)} 个\t最大 tid {maxTid}\t{title}")
        else:
            print(f"fid={fid}\t无主题列表\t{title}")

    out = os.path.join(DATA_DIR, "extra_boards.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(alive, f, ensure_ascii=False, indent=2)
    print(f"\n有效板块 {len(alive)} 个 -> {out}")


if __name__ == "__main__":
    main()
