"""诊断 4 个返回 302 的板块：看跳转目标和最终落点页面内容"""

import os
import re
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)
from uestc_bbs_crawler import UESTCBBSrawler  # noqa: E402

DATA_DIR = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"
FIDS = [("427", "前程似锦"), ("273", "成电校园"), ("95", "科技学术"), ("201", "生活信息"), ("305", "失物招领")]


def main():
    c = UESTCBBSrawler(data_dir=DATA_DIR, request_interval=1.0)
    if not c.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
        raise SystemExit("login failed")
    print("已登录，cookie:", list(c.session.cookies.keys()))

    s = c.session
    for fid, name in FIDS:
        url = f"{c.base_url}/forum.php?mod=forumdisplay&fid={fid}"
        r = s.get(url, allow_redirects=False, timeout=20)
        print(f"\n=== {name} fid={fid} -> {r.status_code}")
        if r.status_code in (301, 302, 303, 307):
            loc = r.headers.get("Location", "")
            print("  Location:", loc)
            r2 = s.get(loc if loc.startswith("http") else c.base_url + "/" + loc.lstrip("/"),
                       allow_redirects=True, timeout=20)
            print("  跟随跳转后:", r2.status_code, r2.url)
            text = re.sub(r"<[^>]+>", " ", r2.text)
            text = re.sub(r"\s+", " ", text)
            for kw in ("权限", "登录", "无权", "不存在", "抱歉", "审核", "认证", "抱歉"):
                idx = text.find(kw)
                if idx > 0:
                    print(f"  命中『{kw}』:", text[max(0, idx - 60):idx + 100].strip())
                    break
            print("  页面长度:", len(r2.text))
        else:
            m = re.search(r"normalthread_(\d+)", r.text)
            print("  可解析主题:", "是" if m else "否", "| 页面长度", len(r.text))


if __name__ == "__main__":
    main()
