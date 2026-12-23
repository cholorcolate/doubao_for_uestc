"""补建 tid -> fid 索引（threads_<fid>.json）

背景：crawl_incremental 只写 posts/，不写 threads/ 索引，导致
_preprocess 无法从 thread_*.json 拿到 fid，新数据入库后 board_name 为空。
本脚本重新扫一遍各板块前 2 页列表，把 threads_<fid>.json 补回来，
chunk-data.py --threads 指向该目录即可正确补全板块名。

用法：
    set BBS_USER=xxx & set BBS_PASS=xxx   (或 bash 下 export)
    python build_threads_index.py
"""

import json
import os
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"

sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402


def main():
    user = os.environ.get("BBS_USER")
    pwd = os.environ.get("BBS_PASS")
    if not user or not pwd:
        raise SystemExit("缺少环境变量 BBS_USER / BBS_PASS")

    crawler = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=0.5)
    if not crawler.login(user, pwd):
        raise SystemExit("登录失败")

    boards = crawler.parse_boards()
    mapping = {}
    total = 0
    for i, board in enumerate(boards, 1):
        fid = str(board["fid"])
        got = []
        for page in (1, 2):
            items, hasNext = crawler.parse_thread_list(fid, page=page)
            if not items:
                break
            got.extend(items)
            if not hasNext:
                break
        if got:
            crawler.save_threads(fid, got)
        for item in got:
            mapping[str(item.get("tid"))] = fid
        total += len(got)
        print(f"[{i}/{len(boards)}] {board.get('name')} (fid={fid}) -> {len(got)} 条", flush=True)

    outPath = os.path.join(DATA_DIR, "tid_fid.json")
    with open(outPath, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False)
    print(f"完成：累计 {total} 条列表记录，去重后 {len(mapping)} 个 tid -> {outPath}", flush=True)


if __name__ == "__main__":
    main()
