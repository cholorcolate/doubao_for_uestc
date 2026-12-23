"""扫描 16 个补充板块的列表页，更新 boards 列表与 threads 索引，输出待抓主题清单

产物：
  extra_boards_list.json  —— 补进 boards_list 的板块元数据（含清洗后的板块名）
  threads/threads_<fid>.json —— tid -> fid 映射（供 chunk-data 补板块名）
  extra_crawl_list.json    —— 待抓 tid 列表（tid > 基准且 posts/ 里还没有）
"""

import json
import os
import re
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"
BASE_TID = 2500172
PAGES = 3


def cleanName(raw: str) -> str:
    name = re.sub(r"\s*-\s*Powered by Discuz!?.*$", "", raw or "").strip()
    name = re.sub(r"\s*-\s*清水河畔.*$", "", name).strip()
    return name


def main():
    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")

    extra = json.load(open(os.path.join(DATA_DIR, "extra_boards.json"), encoding="utf-8"))
    postsDir = os.path.join(DATA_DIR, "posts")
    crawled = {f[7:-5] for f in os.listdir(postsDir) if f.startswith("thread_") and f.endswith(".json")}

    boardMeta = []
    crawlList = []
    seen = set()
    for fid, meta in extra.items():
        name = cleanName(meta.get("name", ""))
        items = []
        for page in range(1, PAGES + 1):
            threads, hasNext = c.parse_thread_list(fid, page=page)
            if not threads:
                break
            items.extend(threads)
            if not hasNext:
                break
        if items:
            c.save_threads(fid, items)
        boardMeta.append({
            "fid": fid,
            "name": name,
            "url": f"{c.base_url}/forum.php?mod=forumdisplay&fid={fid}",
        })
        new = 0
        for t in items:
            tid = str(t.get("tid", ""))
            if not tid.isdigit():
                continue
            if int(tid) > BASE_TID and tid not in crawled and tid not in seen:
                seen.add(tid)
                crawlList.append({"tid": tid, "fid": fid, "board": name, "title": t.get("title", "")})
                new += 1
        print(f"fid={fid}\t{name}\t列表 {len(items)} 条\t待抓 {new} 个", flush=True)

    with open(os.path.join(DATA_DIR, "extra_boards_list.json"), "w", encoding="utf-8") as f:
        json.dump(boardMeta, f, ensure_ascii=False, indent=2)
    with open(os.path.join(DATA_DIR, "extra_crawl_list.json"), "w", encoding="utf-8") as f:
        json.dump(crawlList, f, ensure_ascii=False, indent=2)

    print(f"\n补充板块 {len(boardMeta)} 个；待抓主题合计 {len(crawlList)} 个")
    for row in crawlList[:10]:
        print("  ", row["tid"], row["board"], row["title"][:30])


if __name__ == "__main__":
    main()
