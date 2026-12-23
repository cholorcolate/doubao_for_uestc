"""修补老库的占位板块名：板块_<fid> -> 真实板块名

同步三处：
  1. fts_index.db 的 docs 表
  2. chroma_db 的向量元数据
  3. boards_list.json（供后续 chunk-data 使用）
可重复执行：已修补的记录不再命中过滤条件。
"""

import json
import os
import sqlite3

ROOT = r"C:/soft/opencode_download/doubao_for_uestc"
DATA_DIR = os.path.join(ROOT, "_update_20261210")
FTS = os.path.join(ROOT, "knowledge_base", "fts_index.db")
CHROMA = os.path.join(ROOT, "knowledge_base", "chroma_db")
BOARDS = os.path.join(DATA_DIR, "boards_list.json")

NAMES = {
    "115": "军事国防", "244": "成电骑迹", "74": "音乐空间", "334": "情系舞缘",
    "149": "影视天地", "140": "动漫时代", "55": "视觉艺术", "114": "文人墨客",
    "46": "站务综合", "312": "跑步家园", "313": "鹊桥", "118": "体坛风云",
    "2": "站务公告", "208": "社团交流中心", "888": "投资理财",
}


def fixSqlite():
    conn = sqlite3.connect(FTS)
    total = 0
    for fid, name in NAMES.items():
        cur = conn.execute("UPDATE docs SET board_name=? WHERE board_name=?", (name, f"板块_{fid}"))
        total += cur.rowcount
        print(f"  docs 板块_{fid} -> {name}: {cur.rowcount} 行", flush=True)
    conn.commit()
    conn.close()
    print(f"docs 表共更新 {total} 行")


def fixChroma():
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import chromadb
    client = chromadb.PersistentClient(path=CHROMA)
    col = client.get_collection(name="uestc_bbs")
    total = 0
    for fid, name in NAMES.items():
        old = f"板块_{fid}"
        ids, metas = [], []
        offset = 0
        while True:
            got = col.get(where={"board_name": old}, limit=2000, offset=offset, include=["metadatas"])
            batchIds = got.get("ids") or []
            if not batchIds:
                break
            ids.extend(batchIds)
            for meta in got.get("metadatas") or []:
                m = dict(meta or {})
                m["board_name"] = name
                metas.append(m)
            offset += len(batchIds)
        for i in range(0, len(ids), 500):
            col.update(ids=ids[i:i + 500], metadatas=metas[i:i + 500])
        total += len(ids)
        print(f"  chroma {old} -> {name}: {len(ids)} 条", flush=True)
    print(f"chroma 共更新 {total} 条")


def fixBoardsList():
    bl = json.load(open(BOARDS, encoding="utf-8"))
    have = {b["fid"] for b in bl}
    added = []
    for fid, name in NAMES.items():
        if fid not in have:
            bl.append({"fid": fid, "name": name,
                       "url": f"https://bbs.uestc.edu.cn/forum.php?mod=forumdisplay&fid={fid}"})
            added.append(f"{fid} {name}")
    json.dump(bl, open(BOARDS, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"boards_list 现有 {len(bl)} 个板块，本次新增 {len(added)}：{added}")


if __name__ == "__main__":
    print("== SQLite ==")
    fixSqlite()
    print("== Chroma ==")
    fixChroma()
    print("== boards_list ==")
    fixBoardsList()
