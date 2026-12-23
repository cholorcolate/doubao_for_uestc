import os
import sys

CRAWLER_DIR = r"C:/soft/opencode_download/doubao_for_uestc/crawler"
sys.path.insert(0, CRAWLER_DIR)

from uestc_bbs_crawler import UESTCBBSrawler

data_dir = r"C:/soft/opencode_download/doubao_for_uestc/_update_20261210"
crawler = UESTCBBSrawler(data_dir=data_dir, request_interval=0.5)
if not crawler.login(os.environ["BBS_USER"], os.environ["BBS_PASS"]):
    raise SystemExit("login failed")
crawler.crawl_incremental(max_pages_per_board=2, minBaseTid=2500172)
