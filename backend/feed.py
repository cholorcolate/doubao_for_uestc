"""
信息聚合模块：按分类从论坛知识库提取通知公告、讲座、竞赛、招聘

数据来源：知识库 FTS 索引（knowledge_base/fts_index.db 的 docs 表），
按「板块白名单 + 标题关键词」归类（任一命中即归入），同一帖子（tid）
只取首个分块作摘要，按发帖时间倒序分页返回。
"""

import sqlite3
import threading
import time

from rag import FTS_DB_PATH

# 分类定义：boards=板块白名单，keywords=标题关键词，OR 关系
CATEGORIES = {
    "notice": {
        "name": "通知公告",
        "boards": ["站务公告", "部门直通车"],
        "keywords": ["通知", "公告", "公示"],
    },
    "lecture": {
        "name": "讲座",
        "boards": [],
        "keywords": ["讲座", "报告会", "学术报告", "沙龙"],
    },
    "contest": {
        "name": "竞赛",
        "boards": [],
        "keywords": ["竞赛", "大赛", "挑战杯", "建模"],
    },
    "job": {
        "name": "招聘",
        "boards": ["就业创业", "公考选调", "招聘信息发布栏", "实习信息发布栏", "职场交流", "非技术岗位"],
        "keywords": ["招聘", "宣讲会", "实习", "春招", "秋招", "选调"],
    },
}

# 板块归类：问答区的板块下拉按组展示（前端渲染成 optgroup）
# 未登记的板块归入「其他板块」；爬虫没取到名称的「板块_xxx」由调用方过滤掉
BOARD_GROUPS = [
    ("校园话题", ["成电锐评", "校园热点", "情感专区", "水手之家", "毕业感言", "新生专区",
                "鹊桥", "晾晒专栏", "社团交流中心"]),
    ("学习科研", ["保研考研", "学术交流", "考试专区", "自然科学", "IC电设",
                "外语学习", "Matlab技术交流", "LaTeX技术交流", "资源汇总", "藏经阁",
                "海外成电", "交换学习&CSC", "飞跃阁", "驾校考试", "招生信息"]),
    ("求职就业", ["就业创业", "公考选调", "程序员之家",
                "招聘信息发布栏", "实习信息发布栏", "职场交流", "非技术岗位"]),
    ("生活服务", ["吃喝玩乐", "交通出行", "拼车同行", "同城同乡", "失物招领", "部门直通车",
                "投资理财"]),
    ("交易市场", ["二手专区", "房屋租赁", "店铺专区", "电子数码"]),
    ("文体娱乐", ["军事国防", "成电骑迹", "音乐空间", "情系舞缘", "影视天地", "动漫时代",
                "视觉艺术", "文人墨客", "跑步家园", "体坛风云"]),
    ("站务管理", ["站务综合", "站务公告"]),
]
_BOARD_TO_GROUP = {name: group for group, names in BOARD_GROUPS for name in names}
BOARD_GROUP_ORDER = [group for group, _ in BOARD_GROUPS] + ["其他板块"]


def boardGroup(name):
    """板块所属分组，未登记的归入「其他板块」"""
    return _BOARD_TO_GROUP.get(name, "其他板块")


SNIPPET_CHARS = 150  # 列表摘要最大字数
CACHE_TTL = 300      # 列表缓存秒数；知识库增量更新需重启服务，故 5 分钟足够安全
CACHE_MAX_ITEMS = 256  # 缓存键上限，超出时整体清空，避免无限增长

_cache = {}
_cacheLock = threading.Lock()


def _cacheGet(key):
    """读取未过期的缓存结果"""
    now = time.monotonic()
    with _cacheLock:
        item = _cache.get(key)
    if not item:
        return None
    savedAt, value = item
    if now - savedAt > CACHE_TTL:
        with _cacheLock:
            _cache.pop(key, None)
        return None
    return value


def _cachePut(key, value):
    """写入缓存；键过多时整体清空（信息流缓存可随时重建）"""
    with _cacheLock:
        if len(_cache) >= CACHE_MAX_ITEMS:
            _cache.clear()
        _cache[key] = (time.monotonic(), value)

# 官方源识别表：tid 前缀 official_{key} -> 站点信息
# infoPattern 为单篇链接模板（{id} 占位），无单篇链接的源退回 home 首页
OFFICIAL_SITES = {
    "jwc": {
        "name": "教务处",
        "home": "https://www.jwc.uestc.edu.cn/",
        "infoPattern": "https://www.jwc.uestc.edu.cn/info/{}",
    },
    "yjsy": {
        "name": "研究生院",
        "home": "https://yz.uestc.edu.cn/",
        "infoPattern": None,
    },
}
BBS_HOST = "bbs.uestc.edu.cn"


def classify(tid, source):
    """按帖子类型识别跳转链接与来源站点，返回 (url, siteName)。

    - 论坛帖：原样返回清水河畔链接，站点为「清水河畔」
    - 官方源帖（tid=official_{key}_{id}）：不跳论坛，按类型跳官网
      · 数据层已修正 source 时直接沿用
      · 旧数据 source 仍是假论坛链接时按 tid 还原真实链接
    """
    tid = str(tid or "")
    source = source or ""
    if not tid.startswith("official_"):
        return source, "清水河畔"
    parts = tid.split("_", 2)
    site = OFFICIAL_SITES.get(parts[1]) if len(parts) > 1 else None
    if not site:
        return source, "官方网站"
    # source 已是该官网域名的真实链接则直接使用
    host = site["home"].split("//", 1)[-1].rstrip("/")
    if host in source and BBS_HOST not in source:
        return source, site["name"]
    if len(parts) == 3 and site["infoPattern"]:
        return site["infoPattern"].format(parts[2]), site["name"]
    return site["home"], site["name"]


def buildWhere(category=None, board=None):
    """拼接 WHERE 条件，返回 (sql 片段, 参数列表)"""
    clauses = []
    params = []
    if category:
        spec = CATEGORIES[category]
        parts = []
        if spec["boards"]:
            marks = ",".join("?" * len(spec["boards"]))
            parts.append(f"board_name IN ({marks})")
            params.extend(spec["boards"])
        for kw in spec["keywords"]:
            parts.append("title LIKE ?")
            params.append(f"%{kw}%")
        clauses.append("(" + " OR ".join(parts) + ")")
    if board:
        clauses.append("board_name = ?")
        params.append(board)
    where = " AND ".join(clauses) if clauses else "1=1"
    return where, params


def queryFeed(category=None, board=None, page=1, size=20):
    """分页查询信息流；分类未知或索引缺失时返回空列表"""
    try:
        page = max(1, int(page))
        size = min(max(1, int(size)), 50)
    except (TypeError, ValueError):
        page, size = 1, 20

    if category and category not in CATEGORIES:
        return {"items": [], "total": 0, "page": page, "size": size,
                "error": "未知分类"}
    if not FTS_DB_PATH.exists():
        return {"items": [], "total": 0, "page": page, "size": size}

    board = board or None
    cacheKey = (category, board, page, size)
    cached = _cacheGet(cacheKey)
    if cached is not None:
        return cached

    where, params = buildWhere(category, board)
    conn = sqlite3.connect(str(FTS_DB_PATH), timeout=5)
    try:
        total = conn.execute(
            f"SELECT COUNT(DISTINCT tid) FROM docs WHERE {where}", params
        ).fetchone()[0]
        rows = conn.execute(
            "SELECT d.tid, d.title, d.board_name, d.source, d.create_time, d.text"
            " FROM docs d"
            f" JOIN (SELECT MIN(id) AS mid FROM docs WHERE {where} GROUP BY tid) t"
            " ON d.id = t.mid"
            " ORDER BY d.create_time DESC LIMIT ? OFFSET ?",
            params + [size, (page - 1) * size],
        ).fetchall()
    finally:
        conn.close()

    items = []
    for tid, title, boardName, source, createTime, text in rows:
        url, site = classify(tid, source)
        items.append({
            "tid": str(tid),
            "title": title or "",
            "board": boardName or "",
            "site": site,
            "url": url,
            "time": (createTime or "")[:10],
            "snippet": (text or "").replace("\n", " ")[:SNIPPET_CHARS],
        })
    result = {"items": items, "total": total, "page": page, "size": size}
    _cachePut(cacheKey, result)
    return result


def warmFeed():
    """预热各分类首页。

    feed 的分类查询需要对 docs 全表做标题 LIKE 扫描（约 0.8 秒/次），
    启动预热后用户首次打开信息流即可命中缓存，避免等待。
    """
    for category in CATEGORIES:
        try:
            queryFeed(category, None, 1, 15)
        except Exception as e:
            print(f"信息流预热失败（{category}）：{e}")
