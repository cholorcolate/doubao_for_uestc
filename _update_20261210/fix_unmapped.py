"""修补无板块名的分块：从帖子页面包屑反查 fid 与板块名，
同步更新 fts_index.db 的 docs 表与 Chroma 元数据"""

import json
import os
import re
import sqlite3
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

ROOT = r"C:/soft/opencode_download/doubao_for_uestc"
DATA_DIR = os.path.join(ROOT, "_update_20261210")
CHUNKS = os.path.join(DATA_DIR, "processed", "chunks.jsonl")


def collectUnmapped():
    tids = {}
    with open(CHUNKS, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if not (r.get("board_name") or "").strip():
                tids.setdefault(str(r["tid"]), []).append(r["chunk_id"])
    return tids


def main():
    tids = collectUnmapped()
    print(f"待修补帖子 {len(tids)} 个，块 {sum(len(v) for v in tids.values())} 个")
    if not tids:
        return

    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")

    mapping = {}
    for tid in tids:
        html = c.get_page(f"{c.base_url}/forum.php?mod=viewthread&tid={tid}")
        if not html:
            print(f"  tid={tid} 抓取失败")
            continue
        # 面包屑区域：#pt 内的 forumdisplay 链接
        m = re.search(r'<div id="pt".*?</div>', html, re.S)
        seg = m.group(0) if m else html
        hit = re.search(r'forum\.php\?mod=forumdisplay&(?:amp;)?fid=(\d+)"[^>]*>([^<]{1,20})<', seg)
        if not hit:
            print(f"  tid={tid} 面包屑里没找到板块")
            continue
        fid, name = hit.group(1), hit.group(2).strip()
        mapping[tid] = {"fid": fid, "name": name}
        print(f"  tid={tid} -> {fid} {name}")

    if not mapping:
        print("没有可修补的映射")
        return

    # 1) SQLite docs 表
    db = os.path.join(ROOT, "knowledge_base", "fts_index.db")
    conn = sqlite3.connect(db)
    upd = 0
    for tid, info in mapping.items():
        cur = conn.execute(
            "UPDATE docs SET board_name=? WHERE tid=? AND (board_name IS NULL OR board_name='')",
            (info["name"], tid),
        )
        upd += cur.rowcount
    conn.commit()
    conn.close()
    print(f"docs 表更新 {upd} 行")

    # 2) Chroma 元数据
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import chromadb
    client = chromadb.PersistentClient(path=os.path.join(ROOT, "knowledge_base", "chroma_db"))
    col = client.get_collection(name="uestc_bbs")
    fixed = 0
    for tid, info in mapping.items():
        got = col.get(where={"tid": tid}, include=["metadatas"])
        ids = got.get("ids") or []
        metas = got.get("metadatas") or []
        if not ids:
            continue
        newMetas = []
        for meta in metas:
            meta = dict(meta or {})
            meta["board_name"] = info["name"]
            newMetas.append(meta)
        col.update(ids=ids, metadatas=newMetas)
        fixed += len(ids)
    print(f"Chroma 更新 {fixed} 条向量元数据")

    out = os.path.join(DATA_DIR, "patched_unmapped.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    print("映射已存:", out)


if __name__ == "__main__":
    main()
