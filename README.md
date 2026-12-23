# doubao_for_uestc

> 项目状态：数据爬取完成（2026-09-22），已增量更新至 2026-12-10

## 项目定位

面向**电子科技大学（UESTC）**师生/校友的智能体网站：让 AI 真正"懂成电"——能准确回答校园政策、教务流程、生活服务、考研保研等校园专属问题，并聚合常用校园信息与工具，而不是只会泛泛而谈的通用问答。

## 第五组作业材料

第五组（成电问答局）的产品说明、小组说明和第 3 周提交清单已统一归档到 **[`docs/第五组作业/`](docs/第五组作业/README.md)**；配套海报与功能宣传图位于 [`_materials/`](_materials/)。

## 核心问题（要解决什么）

通用大模型不了解校园细节：校历安排、教务系统操作、选课/退课规则、奖学金与保研政策、校区班车时刻、场馆预约、校内办事流程等，答案经常是"大概、可能"，无法直接落地。本项目用**专属知识库 + 智能问答 + 工具聚合**补上这一环。

## 初步思路（待细化）

1. **数据层**：爬取并持续更新校内公开信息源（学校官网、教务处、学工部、研究生院、后勤、校医院等），清洗后构建结构化知识库 + 向量库（RAG）。
2. **智能层**：大模型 + RAG 检索增强，回答时标注信息出处与时效；对无把握的问题明确说"不知道"，而不是编造。
3. **应用层**：Web 网站，核心模块包括——
   - 智能问答（校园政策 / 办事流程 / 生活服务）
   - 信息聚合（通知公告、讲座、竞赛、招聘）
   - 个性化（登录后可订阅关注的通知 / 收藏）
4. **差异化**：不只做"问答机器人"，而是校园信息的入口，答案可溯源、信息可聚合。

## 技术栈（初步）

- 前端：Web 网页（后续定）
- 后端：Python（FastAPI 等）
- AI：RAG（向量检索）
- 数据：爬虫（合规采集公开信息）+ 结构化存储 + 向量数据库

## 模型策略（2026-09-17 确认）

> **所有模型能力一律调用云 API，本地不部署任何模型，零 GPU 需求。**

| 能力 | 选型（API） | 说明 |
|---|---|---|
| 对话生成 LLM | 豆包（火山方舟）为主，DeepSeek-V4 备选 | 豆包生态、有免费额度；DeepSeek-V4 便宜、数学/推理强 |
| 向量化 Embedding | 豆包 doubao-embedding 系列（火山方舟） | 支持中英文，版本需固定 |
| 重排 Rerank | 硅基流动 SiliconCloud（Qwen3-Reranker 或 bge-reranker） | 在线 API，价格极低 |
| 向量数据库 | 本地开源（Chroma/Milvus）或云托管（VikingDB） | 非模型，不占 GPU，可选 |

要点：模型版本固定、API Key 走环境变量/密钥管理、注意各服务限流与价格口径（DeepSeek 有峰谷定价）。

## 待确认事项

- [x] 目标用户范围：全校师生 / 校友均覆盖
- [x] 数据源清单与合规边界：含登录后可见的论坛内容（自有账号抓取，仅个人学习研究用途）
- [ ] 是否需要登录 / 个性化
- [x] 部署形态：本地运行（uvicorn + 本地向量库，暂不对外提供服务）

---

## 清水河畔论坛爬虫

### 数据下载

论坛爬取数据已上传到 GitHub Releases：

**全量数据（推荐）：**
- [清水河畔论坛全量数据 2026-09-18](https://github.com/cholorcolate/doubao_for_uestc/releases/tag/uestc-bbs-full-data-20260918)
- 205,439 个主题，18个分卷压缩包（共 289.78 MB）
- 需登录账号抓取

**增量数据（2026-10-08）：**
- [论坛增量数据 2026-10-08](https://github.com/cholorcolate/doubao_for_uestc/releases/tag/uestc-bbs-incremental-20261008)
- 1,528 个新主题（基准 tid 2490829）+ 教务处/研究生院官方源 51 篇，1.2 MB

**本地最新增量（已随仓库提交）：**
- [`_update_20261210/`](_update_20261210/) — 增量抓取与预处理结果，2,094 个主题索引、2,051 条知识单元，更新至 2026-12-10
- 公开版本已对抓取内容中出现的疑似 API Key 做脱敏处理（`sk-***REDACTED***`）

**知识库向量库快照（最新）：**
- [知识库向量库快照 2026-12-10](https://github.com/cholorcolate/doubao_for_uestc/releases/tag/knowledge-base-20261210)
- 包含 `knowledge_base/chroma_db/`、`knowledge_base/processed/` 与 `knowledge_base/fts_index.db`，约 9.3 GB；下载全部 7z 分卷后解压到项目根目录即可使用

**早期数据（仅供参考）：**
- [清水河畔论坛数据 2026-09-18](https://github.com/cholorcolate/doubao_for_uestc/releases/tag/uestc-bbs-data-20260918)
- 13,943 个主题，匿名抓取

### 快速开始

#### 1. 安装依赖

```bash
cd crawler
pip install -r requirements.txt
```

#### 2. 下载数据

从 [Releases](https://github.com/cholorcolate/doubao_for_uestc/releases) 下载压缩包，解压到本地目录。

#### 3. 使用爬虫

**匿名抓取（公开内容）：**
```bash
python uestc_bbs_crawler.py --no-login
```

**登录抓取（完整内容）：**
```bash
# 方式1：使用环境变量
export BBS_USER="你的用户名"
export BBS_PASS="你的密码"
python uestc_bbs_crawler.py

# 方式2：直接运行，按提示输入
python uestc_bbs_crawler.py
```

**全量抓取（所有板块所有页面）：**
```bash
export BBS_USER="你的用户名"
export BBS_PASS="你的密码"
export BBS_MODE="7"
python uestc_bbs_crawler.py --data-dir ./data --max-pages 100
```

**批量抓取正文（断点续传）：**
```bash
export BBS_USER="你的用户名"
export BBS_PASS="你的密码"
export BBS_MODE="5"
python uestc_bbs_crawler.py --data-dir ./data
```

### 爬虫模式说明

| 模式 | 说明 |
|------|------|
| 1 | 爬取所有板块和帖子（每板块前5页，前10个主题正文） |
| 2 | 爬取指定板块（需输入板块ID） |
| 3 | 爬取指定帖子（需输入帖子ID） |
| 4 | 只爬取板块列表 |
| 5 | 批量抓取已发现帖子的完整正文（断点续传） |
| 6 | 依据现有索引重抓全部主题正文（断点续传，可选覆盖） |
| **7** | **全量抓取（推荐）：登录后抓取所有板块所有页面+所有主题正文** |
| **8** | **增量抓取：只抓基准 tid（已有正文最大 tid）之后的新主题正文** |

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--data-dir` | 数据输出目录 | `C:\soft\opencode_download\uestc-public` |
| `--interval` | 最小请求间隔（秒） | 1.0 |
| `--max-pages` | 每个板块最大抓取页数 | 100 |
| `--max-threads` | 每个板块最大抓取主题数（0=全部） | 0 |
| `--force` | 重抓已有正文文件 | false |
| `--no-login` | 匿名抓取公开内容 | false |

### 数据结构

```
data/
├── boards/              # 板块信息
│   ├── board_45.json
│   └── ...
├── threads/             # 主题索引（每个板块一个文件）
│   ├── threads_45.json
│   └── ...
├── posts/               # 主题正文（每个主题一个文件）
│   ├── thread_123456.json
│   └── ...
└── boards_list.json     # 所有板块列表
```

### JSON 格式示例

**主题索引（threads_*.json）：**
```json
[
  {
    "tid": "123456",
    "title": "帖子标题",
    "url": "https://bbs.uestc.edu.cn/forum.php?mod=viewthread&tid=123456",
    "author": "用户名",
    "replies": 10,
    "views": 100,
    "fid": "45"
  }
]
```

**主题正文（thread_*.json）：**
```json
{
  "tid": "123456",
  "title": "帖子标题",
  "posts": [
    {
      "post_id": "789",
      "author": "用户名",
      "time": "发表于 2026-1-1 12:00",
      "content": "帖子内容...",
      "floor": "1楼"
    }
  ],
  "total_posts": 10,
  "complete": true,
  "pages_fetched": 2,
  "crawled_at": "2026-09-18T04:21:59"
}
```

### 注意事项

1. **合规使用**：本爬虫仅供学习和研究使用，请遵守论坛 robots.txt 规则
2. **控制频率**：默认请求间隔 1 秒，请勿设置过小以免对服务器造成压力
3. **登录账号**：使用自己的论坛账号登录，不要使用他人账号
4. **数据存储**：爬取的数据体积较大（约 845 MB），请确保磁盘空间充足
5. **断点续传**：支持断点续传，中断后可继续抓取

### 常见问题

**Q: 登录失败怎么办？**
A: 检查用户名密码是否正确，如果论坛启用验证码可能需要手动处理。

**Q: 爬取速度太慢？**
A: 可以减小 `--interval` 的值，但建议不低于 0.3 秒。

**Q: 如何爬取特定板块？**
A: 使用模式 2，输入板块ID（fid）。可在论坛页面 URL 中找到。

**Q: 数据保存在哪里？**
A: 默认保存在 `--data-dir` 指定的目录，程序运行目录下的 `data` 文件夹。

---

## RAG 智能问答

### 架构

```
用户提问 → 混合检索（向量 30 + BM25/FTS5 30 → RRF 融合 top-10）
         → Rerank 精排（硅基流动 bge-reranker-v2-m3）
         → 加权融合（0.7×Rerank + 0.3×归一化RRF）→ top-5
         → LLM 生成（Qwen3-8B，带出处标注）→ 前端展示
```

- 向量库：Chroma（本地 bge-small-zh-v1.5，560,300 条）
- 关键词索引：SQLite FTS5（jieba 分词，标题权重 10×）
- 支持板块过滤与时间过滤（近一月/三月/一年/三年）
- 检索失败降级：Rerank/生成失败时逐级回退，不阻断回答

### 检索质量评测

评测集 `backend/eval/eval_set.jsonl`（47 条真实问题 + 期望 tid），
指标为期望帖子进入第 1 / 前 5 条的比例：

| 组别 | hit@1 | hit@5 | MRR@5 |
|------|-------|-------|-------|
| A 纯向量（原基线） | 44.7% | 68.1% | 0.529 |
| B 混合检索 | 55.3% | 78.7% | 0.660 |
| **C 混合+Rerank（当前线上）** | **61.7%** | 76.6% | **0.667** |

复跑：`cd backend && python eval/evaluate.py`

### 本地启动

```powershell
# 1. 配置密钥
Copy-Item .env.example .env   # 填入 SILICONFLOW_API_KEY

# 2. 启动服务（无 --reload，改代码需重启）
cd backend
C:\soft\python\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
# 打开 http://127.0.0.1:8000
```

> **关于数据文件**：`knowledge_base/chroma_db/`、`knowledge_base/processed/` 和
> `knowledge_base/fts_index.db` 体积较大（合计约 9.3 GB），按 `.gitignore` 不入库。
> 部署时可直接下载上文 [知识库向量库快照 2026-12-10](https://github.com/cholorcolate/doubao_for_uestc/releases/tag/knowledge-base-20261210)，
> 解压到项目根目录即可恢复；也可以从上文 Releases 下载原始数据，再结合
> [`_update_20261210/`](_update_20261210/) 按 [`knowledge_base/README.md`](knowledge_base/README.md)
> 的步骤重建向量库与 FTS 索引。

### 前端 GitHub Pages 部署

前端是纯静态无构建的项目，全部代码在 [`frontend/`](frontend/README.md)：

```
frontend/
├── index.html          # 页面结构
├── config.js           # 运行时配置（后端地址）
└── assets/
    ├── style.css       # 样式
    └── app.js          # 交互逻辑
```

前后端通过 HTTP 解耦：前端不 import 任何后端代码，只依赖 6 个 `/api/*` 接口。
接口契约、字段说明、请求响应示例见 **[frontend/README.md](frontend/README.md)**。

页面默认直连本地后端 `http://127.0.0.1:8000`。

> 混合内容说明：GitHub Pages 是 https，本地后端是 http，但浏览器对
> `127.0.0.1`/`localhost` 有 loopback 豁免，故可直接跨域访问。
> 代价是**只有运行后端的这台电脑能正常使用问答功能**。

站点地址：<https://linduer.github.io/doubao_for_uestc/>

**后端地址的三层优先级**（改 `frontend/config.js` 可改默认值）：

```
?api=<地址>  >  浏览器已保存的地址  >  config.js 里的 apiBase
```

临时覆盖示例（页面会记住选择）：

```
https://linduer.github.io/doubao_for_uestc/?api=http://192.168.1.10:8000
```

也可在页面「我的 → 后端连接」面板中填写并测试连通性。

**发布流程**：

```powershell
# 1. 修改 frontend/ 下的文件后提交
git add frontend
git commit -m "feat: 更新前端"
git push

# 2. 同步到 Pages 部署仓库并推送（触发 Actions 自动发布）
.\scripts\sync-pages.ps1
```

> **关于 `.github/workflows/deploy-pages.yml`**：它只在**仓库所有者已在该仓库启用
> Pages** 的前提下有效。主仓库 `cholorcolate/doubao_for_uestc` 没有 Pages 站点，
> 协作者权限也无法创建，`configure-pages` 会报
> `Resource not accessible by integration` 而失败——这一步失败不影响代码提交，
> 线上站点实际由 `scripts/sync-pages.ps1` 同步到 `Linduer/doubao_for_uestc`
> 后发布。若要让主仓库也自动发布，需仓库所有者执行：
> `gh api -X POST repos/cholorcolate/doubao_for_uestc/pages -f "build_type=workflow"`

---

## 知识库增量更新

`knowledge_base/run-update.ps1` 一键流水线：增量抓取（模式 8）→ 预处理 →
分块 → 向量入库（`embed-index.py --min-tid`）→ FTS 入库（`build-fts.py --min-tid`）。

```powershell
$env:BBS_USER = "用户名"; $env:BBS_PASS = "密码"
cd knowledge_base
.\run-update.ps1                # 全流程
.\run-update.ps1 -SkipCrawl     # 跳过抓取，只重建入库
.\run-update.ps1 -MinTid 2400000  # 手动指定基准 tid
```

- 增量入库幂等：向量走 upsert，FTS 按 chunk_id 去重，重复执行安全
- 全量 FTS 重建约 10 分钟；增量只处理新分块
- 更新完成后需重启 uvicorn 才生效
- 官方源（教务处等）骨架：`crawler/official_sources.py`（`--list` 查看已配置源）

---

## 免责声明

本项目仅供学习和研究使用，不得用于任何商业或非法用途。使用本爬虫造成的一切后果由用户自行承担。
