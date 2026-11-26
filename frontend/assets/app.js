(function(){
  "use strict";

  /* ===== 通用工具 ===== */

  /* 后端地址优先级：?api=<地址> > localStorage（「我的」页可改） > config.js > 兜底。
     GitHub Pages 是 https 站点、本地后端是 http，浏览器豁免 loopback
     （localhost / 127.0.0.1）的混合内容限制，故可直接直连；
     非 loopback 的 http 后端会被浏览器拦截，需自行配置 https 隧道。 */
  var DEFAULT_API_BASE = (window.ZD_CONFIG && window.ZD_CONFIG.apiBase) ||
    "http://127.0.0.1:8000";
  var API_BASE = (function(){
    var fallback = DEFAULT_API_BASE;
    var saved = "";
    try {
      var m = /[?&]api=([^&#]+)/.exec(location.search);
      if (m) {
        saved = decodeURIComponent(m[1]);
        localStorage.setItem("zd_api_base", saved);
      } else {
        saved = localStorage.getItem("zd_api_base") || "";
      }
    } catch(e){ saved = ""; }
    return (saved || fallback).replace(/\/+$/, "");
  })();

  function apiUrl(path){
    return API_BASE + path;
  }

  function $(id){ return document.getElementById(id); }
  function esc(s){
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /* ===== 通用状态页 =====
     加载 / 空 / 无结果 / 错误 / 离线共用同一套结构：图标 + 标题 + 说明 + 操作。
     文案一律走 esc()；action 由调用方生成，只放本项目自己的按钮。 */
  function typingDots(){
    var s = "";
    for (var i = 0; i < 8; i++) s += '<i style="--i:' + i + '"></i>';
    return s;
  }
  var STATE_ICONS = {
    error: '<svg viewBox="0 0 48 48"><circle cx="20" cy="20" r="12"/><path d="M29 29l10 10"/><path d="M20 15v6M20 25h.01"/></svg>',
    noresult: '<svg viewBox="0 0 48 48"><circle cx="20" cy="20" r="12"/><path d="M29 29l10 10"/><path d="M15 20h10"/></svg>',
    empty: '<svg viewBox="0 0 48 48"><path d="M9 18h30l-3 21H12z"/><path d="M17 18v-6h14v6"/><path d="M19 28h10"/></svg>',
    offline: '<svg viewBox="0 0 48 48"><path d="M8 8l32 32"/><path d="M13 21a16 16 0 0 1 22 0"/><path d="M18 26a9 9 0 0 1 9-2"/><path d="M24 39h.01"/></svg>',
    loading: '<span class="typing" aria-hidden="true">' + typingDots() + '</span>'
  };
  function stateView(kind, title, desc, action, compact){
    return '<div class="state-view state-' + kind + (compact ? " compact" : "") + '" role="status">' +
      '<div class="state-art">' + (STATE_ICONS[kind] || STATE_ICONS.empty) + '</div>' +
      '<div class="state-title">' + esc(title) + '</div>' +
      (desc ? '<div class="state-desc">' + esc(desc) + '</div>' : '') +
      (action ? '<div class="state-actions">' + action + '</div>' : '') +
      '</div>';
  }
  function loadingView(title){ return stateView("loading", title || "加载中", "", ""); }
  function stateBtn(label, attrs, extraCls){
    return '<button type="button" class="state-btn ' + (extraCls || "") + '" ' +
      (attrs || "") + '>' + esc(label) + '</button>';
  }

  /* ===== Markdown 渲染 =====
     模型返回的是 Markdown，直接塞进气泡会露出 ** 和 ##。
     安全策略：整段先 esc() 转义，再按行解析，最终插入的标签全部由本函数生成，
     所以模型输出里的原始 HTML/脚本不会被浏览器执行。这个顺序不能调换。 */
  function mdInline(s){
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener">$1</a>');
    return s;
  }

  function mdToHtml(text){
    var lines = esc(text).split(/\r?\n/);
    var out = [];
    var list = null;   // 当前打开的列表："ul" / "ol" / null
    var para = [];
    var i = 0;

    function closeList(){ if (list){ out.push("</" + list + ">"); list = null; } }
    function flushPara(){
      if (para.length){ out.push("<p>" + mdInline(para.join("<br>")) + "</p>"); para = []; }
    }
    function cells(line){
      return line.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|")
        .map(function(c){ return c.trim(); });
    }

    while (i < lines.length){
      var line = lines[i].replace(/\s+$/, "");
      var m;

      // 表格：本行含 |，且下一行是 |---|---| 形式的分隔行
      if (line.indexOf("|") >= 0 && /^\s*\|?[\s:|-]*-[\s:|-]*\|?\s*$/.test(lines[i + 1] || "")){
        flushPara(); closeList();
        var head = cells(line), body = [];
        i += 2;
        while (i < lines.length && lines[i].indexOf("|") >= 0){
          body.push(cells(lines[i])); i++;
        }
        var tbl = "<table><thead><tr>" + head.map(function(c){
          return "<th>" + mdInline(c) + "</th>";
        }).join("") + "</tr></thead><tbody>";
        body.forEach(function(r){
          tbl += "<tr>" + r.map(function(c){
            return "<td>" + mdInline(c) + "</td>";
          }).join("") + "</tr>";
        });
        out.push(tbl + "</tbody></table>");
        continue;
      }

      if (!line.trim()){ flushPara(); closeList(); i++; continue; }

      // 标题：映射到 h3 起，避免回答里冒出巨型标题
      if ((m = /^(#{1,6})\s+(.*)$/.exec(line))){
        flushPara(); closeList();
        var lv = Math.min(m[1].length + 2, 6);
        out.push("<h" + lv + ">" + mdInline(m[2]) + "</h" + lv + ">");
        i++; continue;
      }

      if (/^\s*(\*\s*\*\s*\*|-{3,}|_{3,})\s*$/.test(line)){
        flushPara(); closeList(); out.push("<hr>"); i++; continue;
      }

      // esc() 之后 > 已变成 &gt;
      if ((m = /^&gt;\s?(.*)$/.exec(line))){
        flushPara(); closeList();
        out.push("<blockquote>" + mdInline(m[1]) + "</blockquote>");
        i++; continue;
      }

      if ((m = /^\s*[-*+]\s+(.*)$/.exec(line))){
        flushPara();
        if (list !== "ul"){ closeList(); out.push("<ul>"); list = "ul"; }
        out.push("<li>" + mdInline(m[1]) + "</li>");
        i++; continue;
      }

      if ((m = /^\s*\d+[.)]\s+(.*)$/.exec(line))){
        flushPara();
        if (list !== "ol"){ closeList(); out.push("<ol>"); list = "ol"; }
        out.push("<li>" + mdInline(m[1]) + "</li>");
        i++; continue;
      }

      closeList();
      para.push(line);
      i++;
    }

    flushPara(); closeList();
    return out.join("");
  }

  /* 板块下拉：按后端返回的 group 渲染成 optgroup，避免 20+ 个板块平铺成一根长条。
     顺序由后端给（组按预设顺序、组内按帖子数降序），这里只负责分组装箱。 */
  function fillBoardOptions(sel, boards, exclude){
    var groups = [], map = {};
    (boards || []).forEach(function(b){
      if (exclude && exclude.indexOf(b.name) >= 0) return;
      var g = b.group || "其他板块";
      if (!map[g]){ map[g] = []; groups.push(g); }
      map[g].push(b);
    });
    groups.forEach(function(g){
      var og = document.createElement("optgroup");
      og.label = g;
      map[g].forEach(function(b){
        var opt = document.createElement("option");
        opt.value = b.name;
        opt.textContent = b.name + "（" + b.count + "）";
        og.appendChild(opt);
      });
      sel.appendChild(og);
    });
  }

  /* ===== 收藏 / 订阅（localStorage，无需登录） ===== */
  var FAV_KEY = "zd_favorites";
  var SUB_KEY = "zd_subscriptions";

  function loadFavs(){
    try { return JSON.parse(localStorage.getItem(FAV_KEY)) || []; }
    catch(e){ return []; }
  }
  function saveFavs(list){ localStorage.setItem(FAV_KEY, JSON.stringify(list)); }
  function loadSubs(){
    try { return JSON.parse(localStorage.getItem(SUB_KEY)) || []; }
    catch(e){ return []; }
  }
  function saveSubs(list){ localStorage.setItem(SUB_KEY, JSON.stringify(list)); }
  function favId(item){ return (item.url || "") + "|" + (item.title || ""); }
  function isFaved(item){
    var id = favId(item);
    return loadFavs().some(function(f){ return favId(f) === id; });
  }
  function toggleFav(item){
    var list = loadFavs(), id = favId(item), idx = -1;
    list.forEach(function(f, i){ if (favId(f) === id) idx = i; });
    if (idx >= 0){ list.splice(idx, 1); saveFavs(list); return false; }
    list.unshift({
      title: item.title, url: item.url,
      board: item.board || "", time: item.time || "", ts: Date.now()
    });
    saveFavs(list);
    return true;
  }
  function favBtnHtml(it, mini){
    var on = isFaved(it);
    return '<button class="fav-btn' + (on ? " on" : "") + (mini ? " mini" : "") +
      '" title="' + (on ? "取消收藏" : "收藏") + '" aria-label="' + (on ? "取消收藏" : "收藏") + '" aria-pressed="' + on + '"' +
      ' data-title="' + esc(it.title) + '" data-url="' + esc(it.url) + '"' +
      ' data-board="' + esc(it.board || "") + '" data-time="' + esc(it.time || "") + '">' +
      (on ? "★" : "☆") + "</button>";
  }

  // 收藏按钮全局委托：信息流/工具/订阅/问答来源/我的 共用
  document.addEventListener("click", function(e){
    var btn = e.target.closest(".fav-btn");
    if (!btn) return;
    var item = {
      title: btn.dataset.title, url: btn.dataset.url,
      board: btn.dataset.board, time: btn.dataset.time
    };
    var now = toggleFav(item);
    // 同一条目的所有星标按钮同步状态
    document.querySelectorAll(".fav-btn").forEach(function(b){
      if (b.dataset.title === item.title && b.dataset.url === item.url){
        b.classList.toggle("on", now);
        b.textContent = now ? "★" : "☆";
        b.title = now ? "取消收藏" : "收藏";
        b.setAttribute("aria-label", b.title);
        b.setAttribute("aria-pressed", String(now));
      }
    });
    if (currentView === "mine" && mineTab === "fav") renderFavs();
  });

  /* ===== 视图切换 ===== */
  var currentView = "chat";
  var mineTab = "fav";
  var feedLoaded = false;
  var toolsLoaded = false;

  function switchView(name){
    currentView = name;
    document.body.dataset.view = name;
    document.querySelectorAll(".nav-btn").forEach(function(b){
      b.classList.toggle("active", b.dataset.view === name);
      if (b.dataset.view === name) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    document.querySelectorAll(".view").forEach(function(v){
      v.classList.toggle("active", v.id === "view-" + name);
    });
    if (name === "feed" && !feedLoaded) loadFeedTabs();
    if (name === "tools" && !toolsLoaded) loadTools();
    if (name === "mine") renderMine();
  }
  $("nav").addEventListener("click", function(e){
    var b = e.target.closest(".nav-btn");
    if (b) switchView(b.dataset.view);
  });

  /* ===== 信息聚合 ===== */
  var feedState = { category: "", page: 1, size: 15, total: 0 };
  var feedRequest = 0;

  function feedItemHtml(it){
    return '<div class="feed-item"><div class="fi-main">' +
      '<a class="fi-title" href="' + esc(it.url) + '" target="_blank" rel="noopener">' +
      esc(it.title) + "</a>" +
      '<div class="fi-meta">' + esc(it.board || it.site || "") + " · " + esc(it.time) + "</div>" +
      '<div class="fi-snippet">' + esc(it.snippet) + "</div></div>" +
      favBtnHtml(it) + "</div>";
  }

  function loadFeedTabs(){
    feedLoaded = true;
    fetch(apiUrl("/api/feed/categories")).then(function(r){
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function(res){
      var cats = res.categories || [];
      $("feedTabs").innerHTML = cats.map(function(c, i){
        return '<button class="ftab' + (i === 0 ? " active" : "") +
          '" data-cat="' + esc(c.id) + '">' + esc(c.name) + "</button>";
      }).join("");
      if (cats.length){
        feedState.category = cats[0].id;
        loadFeed();
      } else {
        $("feedList").innerHTML = stateView("empty", "暂无分类", "后端没有返回可用的信息流分类");
      }
    }).catch(function(){
      feedLoaded = false;
      $("feedList").innerHTML = stateView("offline", "分类加载失败", "请确认后端已启动，然后重试",
        stateBtn("重新加载", 'data-retry="categories"', "empty-action"));
    });
  }

  function loadFeed(){
    var request = ++feedRequest;
    document.querySelector(".pager").hidden = true;
    $("feedList").innerHTML = loadingView("正在加载内容");
    fetch(apiUrl("/api/feed?category=" + encodeURIComponent(feedState.category) +
      "&page=" + feedState.page + "&size=" + feedState.size
    )).then(function(r){
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function(res){
      if (request !== feedRequest) return;
      feedState.total = res.total || 0;
      var items = res.items || [];
      if (!items.length){
        $("feedList").innerHTML = stateView("empty", "暂无内容", "换个分类，或者翻到上一页看看");
      } else {
        $("feedList").innerHTML = items.map(feedItemHtml).join("");
      }
      var pages = Math.max(1, Math.ceil(feedState.total / feedState.size));
      $("pageInfo").textContent = feedState.page + " / " + pages + " · 共 " +
        feedState.total + " 条";
      $("prevPage").disabled = feedState.page <= 1;
      $("nextPage").disabled = feedState.page >= pages;
      document.querySelector(".pager").hidden = feedState.total === 0;
    }).catch(function(){
      if (request !== feedRequest) return;
      $("feedList").innerHTML = stateView("error", "内容加载失败", "网络或后端暂时不可用",
        stateBtn("重新加载", 'data-retry="feed"', "empty-action"));
    });
  }

  $("feedList").addEventListener("click", function(e){
    var retry = e.target.closest("[data-retry]");
    if (!retry) return;
    if (retry.dataset.retry === "categories") loadFeedTabs();
    else loadFeed();
  });

  $("feedTabs").addEventListener("click", function(e){
    var b = e.target.closest(".ftab");
    if (!b) return;
    document.querySelectorAll(".ftab").forEach(function(t){
      t.classList.remove("active");
    });
    b.classList.add("active");
    feedState.category = b.dataset.cat;
    feedState.page = 1;
    loadFeed();
  });
  $("prevPage").addEventListener("click", function(){
    if (feedState.page > 1){ feedState.page--; loadFeed(); }
  });
  $("nextPage").addEventListener("click", function(){
    feedState.page++; loadFeed();
  });

  /* ===== 校园工具 ===== */
  function loadTools(){
    toolsLoaded = true;
    $("toolGrid").innerHTML = loadingView("正在加载工具");
    fetch(apiUrl("/api/tools")).then(function(r){
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function(res){
      var tools = res.tools || [];
      if (!tools.length){
        $("toolGrid").innerHTML = stateView("empty", "暂无工具", "后端没有返回可用工具");
        return;
      }
      $("toolGrid").innerHTML = tools.map(function(t){
        return '<button class="tool-card" data-tool="' + esc(t.id) + '">' +
          '<div class="t-name">' + esc(t.name) + "</div>" +
          '<div class="t-desc">' + esc(t.desc) + "</div></button>";
      }).join("");
    }).catch(function(){
      toolsLoaded = false;
      $("toolGrid").innerHTML = stateView("offline", "工具加载失败", "请确认后端已启动，然后重试",
        stateBtn("重新加载", 'data-retry="tools"', "empty-action"));
    });
  }

  $("toolGrid").addEventListener("click", function(e){
    if (e.target.closest('[data-retry="tools"]')) { loadTools(); return; }
    var card = e.target.closest(".tool-card");
    if (!card) return;
    document.querySelectorAll(".tool-card").forEach(function(c){
      c.classList.remove("active");
    });
    card.classList.add("active");
    var id = card.dataset.tool;
    $("toolResult").innerHTML = loadingView("正在检索资料");
    fetch(apiUrl("/api/tools/" + encodeURIComponent(id))).then(function(r){
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function(res){
      if (res.error){
        $("toolResult").innerHTML = stateView("error", "检索失败", res.error,
          stateBtn("重新检索", 'data-retry-tool="' + esc(id) + '"'));
        return;
      }
      var items = res.items || [];
      var head = '<div class="tr-head"><span class="tr-title">' +
        esc(res.name) + " · 相关资料（" + items.length + "）</span>" +
        '<button class="quick ask-btn" data-ask="' + esc(res.ask || "") +
        '">去问答深挖 →</button></div>';
      if (!items.length){
        $("toolResult").innerHTML = head +
          stateView("noresult", "没有找到相关资料", "换个关键词，或点上方按钮去问答页直接提问");
        return;
      }
      $("toolResult").innerHTML = head +
        '<div class="feed-list">' + items.map(feedItemHtml).join("") + "</div>";
    }).catch(function(){
      $("toolResult").innerHTML = stateView("offline", "检索失败", "无法连接后端或请求超时",
        stateBtn("重新检索", 'data-retry-tool="' + esc(id) + '"'));
    });
  });

  $("toolResult").addEventListener("click", function(e){
    var retry = e.target.closest("[data-retry-tool]");
    if (retry) {
      document.querySelectorAll(".tool-card").forEach(function(c){
        if (c.dataset.tool === retry.dataset.retryTool) c.click();
      });
      return;
    }
    var b = e.target.closest(".ask-btn");
    if (!b || !b.dataset.ask) return;
    switchView("chat");
    send(b.dataset.ask);
  });

  /* ===== 我的（收藏 / 订阅） ===== */
  function renderMine(){
    if (mineTab === "fav") renderFavs();
    else renderSubs();
  }

  function renderFavs(){
    var list = loadFavs();
    if (!list.length){
      $("mineFav").innerHTML =
        stateView("empty", "还没有收藏", "点击信息流条目右侧的 ☆ 收藏");
      return;
    }
    $("mineFav").innerHTML = '<div class="feed-list">' +
      list.map(feedItemHtml).join("") + "</div>";
  }

  function renderSubs(){
    var subs = loadSubs();
    var html = '<div class="sub-bar">' +
      '<select id="subSel"><option value="">选择板块订阅…</option></select>' +
      '<button class="quick" id="subAdd">添加订阅</button></div>';
    html += '<div class="chips">';
    if (subs.length){
      html += subs.map(function(b){
        return '<span class="chip">' + esc(b) +
          '<button class="x" type="button" data-board="' + esc(b) +
          '" aria-label="取消订阅' + esc(b) + '">×</button></span>';
      }).join("");
    } else {
      html += '<span style="font-size:12.5px;color:var(--text-3)">未订阅任何板块</span>';
    }
    html += "</div><div id=\"subUpdates\"></div>";
    $("mineSub").innerHTML = html;

    // 板块下拉（排除已订阅）
    fetch(apiUrl("/api/boards")).then(function(r){
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function(res){
      var sel = $("subSel");
      if (!sel) return;
      fillBoardOptions(sel, res.boards, subs);
    }).catch(function(){});

    // 订阅板块最新内容
    if (!subs.length) return;
    $("subUpdates").innerHTML = loadingView("正在加载订阅更新");
    Promise.all(subs.map(function(board){
      return fetch(apiUrl("/api/feed?board=" + encodeURIComponent(board) + "&size=5"))
        .then(function(r){ if (!r.ok) throw new Error("bad status"); return r.json(); })
        .then(function(res){ return { board: board, items: res.items || [] }; })
        .catch(function(){ return { board: board, items: [], failed: true }; })
    })).then(function(groups){
      $("subUpdates").innerHTML =
        '<div class="mine-section-title">订阅板块最新</div>' +
        groups.map(function(g){
          return '<div class="sub-group"><h3>' + esc(g.board) + "</h3>" +
            (g.items.length
              ? '<div class="feed-list">' + g.items.map(feedItemHtml).join("") + "</div>"
              : stateView(g.failed ? "offline" : "empty",
                  g.failed ? "加载失败" : "暂无新内容",
                  g.failed ? "请检查后端连接后重试" : "这个板块暂时没有新帖子",
                  "", true)) +
            "</div>";
        }).join("");
    });
  }

  $("mineSub").addEventListener("click", function(e){
    var add = e.target.closest("#subAdd");
    if (add){
      var sel = $("subSel");
      if (!sel || !sel.value) return;
      var subs = loadSubs();
      if (subs.indexOf(sel.value) < 0){
        subs.push(sel.value);
        saveSubs(subs);
        renderSubs();
      }
      return;
    }
    var x = e.target.closest(".chip .x");
    if (x){
      var board = x.dataset.board;
      saveSubs(loadSubs().filter(function(b){ return b !== board; }));
      renderSubs();
    }
  });

  document.querySelectorAll(".mtab").forEach(function(t){
    t.addEventListener("click", function(){
      mineTab = t.dataset.mine;
      document.querySelectorAll(".mtab").forEach(function(m){
        m.classList.toggle("active", m.dataset.mine === mineTab);
          m.setAttribute("aria-pressed", String(m.dataset.mine === mineTab));
      });
      // 两个页签互斥显示，缺这一步「订阅」内容会被 hidden 永久挡住
      $("mineFav").hidden = mineTab !== "fav";
      $("mineSub").hidden = mineTab !== "sub";
      renderMine();
    });
  });

  /* ===== 智能问答 ===== */
  var area = $("msgArea");
  var input = $("chatInput");
  var sendBtn = $("sendBtn");
  var boardSel = $("boardSel");
  var timeSel = $("timeSel");

  // 加载板块列表（失败时仅保留「全部板块」）
  fetch(apiUrl("/api/boards")).then(function(r){
    if (!r.ok) throw new Error("bad status");
    return r.json();
  }).then(function(res){
    fillBoardOptions(boardSel, res.boards);
  }).catch(function(){});

  function scrollBottom(){ area.scrollTop = area.scrollHeight; }

  function addMsg(role, html){
    var wrap = document.createElement("div");
    wrap.className = "msg " + role;
    var avatar = role === "user"
      ? '<span class="msg-avatar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-4 4-6 8-6s8 2 8 6"/></svg></span>'
      : '<span class="msg-avatar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3c2.8 1.4 5 1.8 7 1.8v8.2c0 4.4-3.4 8-7 10-3.6-2-7-5.6-7-10V4.8c2 0 4.2-.4 7-1.8z"/><path d="M12 6v13M9.5 10h5"/></svg></span>';
    wrap.innerHTML = avatar + '<div class="bubble">' + html + "</div>";
    area.appendChild(wrap);
    scrollBottom();
  }

  function showTyping(){
    var wrap = document.createElement("div");
    wrap.className = "msg bot";
    wrap.setAttribute("aria-label", "正在查找答案");
    wrap.innerHTML = '<span class="msg-avatar"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3c2.8 1.4 5 1.8 7 1.8v8.2c0 4.4-3.4 8-7 10-3.6-2-7-5.6-7-10V4.8c2 0 4.2-.4 7-1.8z"/><path d="M12 6v13M9.5 10h5"/></svg></span>' +
      '<div class="bubble"><span class="typing" aria-hidden="true">' + typingDots() + '</span></div>';
    area.appendChild(wrap);
    scrollBottom();
    return wrap;
  }

  function removeTyping(wrap){
    if (wrap) wrap.remove();
  }

    function srcLine(src){
    var icon = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 3h7v7M21 3l-9 9"/><path d="M19 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h6"/></svg>';
    return '<div class="src-line">' + icon + (src === "知识库未收录" ? "知识库未收录" : "来源：" + esc(src)) + "</div>";
  }

  // 直接展示问答引用的原文链接，方便回看与核对。
  function sourcesBlock(sources){
    if (!Array.isArray(sources) || !sources.length) return "";
    var links = sources.map(function(s, i){
      var url = String(s.source || "");
      if (!/^https?:\/\//i.test(url)) return "";
      var item = { title:s.title, url:url, board:s.board_name, time:(s.create_time || "").slice(0,10) };
      return '<div class="src-item"><a href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">[' + (i+1) + '] ' + esc(s.title || url) + '</a>' +
        '<span class="src-meta">' + esc(s.board_name || "") + '</span>' + favBtnHtml(item,true) + '</div>';
    }).filter(Boolean);
    return links.length ? '<div class="source-list"><div class="source-heading">资料来源 · 原文链接</div>' + links.join("") + "</div>" : "";
  }

  function send(text){
    text = (text || "").trim();
    if (!text) return;
    if (currentView !== "chat") switchView("chat");
    addMsg("user", esc(text));
    input.value = "";
    var pending = showTyping();
    fetch(apiUrl("/api/chat"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question: text,
        board: boardSel.value || null,
        time_range: timeSel.value || null
      })
    }).then(function(r){
      if (!r.ok) throw new Error("bad status");
      return r.json();
    }).then(function(res){
      removeTyping(pending);
      addMsg("bot", '<div class="md">' + mdToHtml(res.answer || "服务没有返回回答，请重试。") + "</div>" +
        (res.sources && res.sources.length ? sourcesBlock(res.sources) : (res.source ? srcLine(res.source) : "")));
    }).catch(function(){
      removeTyping(pending);
      addMsg("bot", stateView("offline", "问答暂时不可用", "请检查「我的 → 后端连接」，或稍后重试",
        stateBtn("重试此问题", 'data-question="' + esc(text) + '"', "retry-chat"), true));
    });
  }

  area.addEventListener("click", function(e){
    var retry = e.target.closest(".retry-chat");
    if (retry) send(retry.dataset.question);
  });

    sendBtn.addEventListener("click", function(){ send(input.value); });
  input.addEventListener("keydown", function(e){
    // isComposing：中文输入法选词时按回车不应触发发送
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing && e.keyCode !== 229){ e.preventDefault(); send(input.value); }
  });
  /* ===== 后端连接设置 ===== */
  function setApiBase(v){
    var next = (v || DEFAULT_API_BASE).trim().replace(/\/+$/, "");
    try {
      var parsed = new URL(next);
      if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return false;
    } catch(e){ return false; }
    API_BASE = next;
    feedLoaded = false;
    toolsLoaded = false;
    try { localStorage.setItem("zd_api_base", API_BASE); } catch(e){}
    var inp = $("apiBaseInput");
    if (inp) inp.value = API_BASE;
    return true;
  }

  function checkConn(){
    var st = $("connState"), tip = $("connTip");
    if (!st) return;
    st.className = "state";
    st.textContent = "检测中…";
    fetch(apiUrl("/api/health"), { cache:"no-store" })
      .then(function(r){ if (!r.ok) throw new Error("bad status"); return r.json(); })
      .then(function(j){
        st.className = "state ok";
        st.textContent = "已连接";
        var llmText = "LLM " + (j.llm ? "已配置" : "未配置");
        var err = j.llm_error || "";
        if (err) {
          var low = err.toLowerCase();
          llmText = "LLM 异常" + ((err.indexOf("402") >= 0 || low.indexOf("balance") >= 0 ||
            low.indexOf("insufficient") >= 0) ? "（余额不足）" : "（调用失败）");
        }
        if (tip) tip.textContent = "后端 " + API_BASE + " · 知识库条目 " +
          (j.count != null ? j.count : "?") + " · " + llmText;
      })
      .catch(function(){
        st.className = "state bad";
        st.textContent = "未连接";
        if (tip) tip.textContent = "无法连接 " + API_BASE +
          "。请确认后端已启动，或在上方修改地址。";
      });
  }

  $("connToggle").addEventListener("click", function(){
    var body = $("connBody");
    body.hidden = !body.hidden;
    $("connToggle").setAttribute("aria-expanded", String(!body.hidden));
  });
  function saveApiBase(){
    if (!setApiBase($("apiBaseInput").value)){
      $("connTip").textContent = "请输入以 http:// 或 https:// 开头的有效后端地址。";
      $("apiBaseInput").focus();
      return;
    }
    checkConn();
  }
  $("apiBaseSave").addEventListener("click", saveApiBase);
  $("apiBaseReset").addEventListener("click", function(){
    setApiBase(DEFAULT_API_BASE);
    checkConn();
  });
  $("apiBaseInput").addEventListener("keydown", function(e){
    if (e.key === "Enter"){ e.preventDefault(); saveApiBase(); }
  });
  $("apiBaseInput").value = API_BASE;
  checkConn();
})();
