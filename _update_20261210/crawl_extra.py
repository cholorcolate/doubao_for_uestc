"""按 extra_crawl_list.json 抓取正文，已存在的跳过（可重复执行）"""

import json
import os
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"


def main():
    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")

    crawlList = json.load(open(os.path.join(DATA_DIR, "extra_crawl_list.json"), encoding="utf-8"))
    postsDir = os.path.join(DATA_DIR, "posts")
    ok = fail = skip = 0
    failed = []
    for i, row in enumerate(crawlList, 1):
        tid = row["tid"]
        path = os.path.join(postsDir, f"thread_{tid}.json")
        if os.path.exists(path):
            skip += 1
            continue
        info = c.crawl_thread(tid)
        if info:
            ok += 1
        else:
            fail += 1
            failed.append(tid)
        if i % 10 == 0 or i == len(crawlList):
            print(f"进度 {i}/{len(crawlList)}：成功 {ok}，失败 {fail}，跳过 {skip}", flush=True)

    print(f"\n完成：成功 {ok}，失败 {fail}，跳过 {skip}")
    if failed:
        print("失败 tid:", failed)


if __name__ == "__main__":
    main()
