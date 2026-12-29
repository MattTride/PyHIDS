"""
pyhids.web - 事件仪表盘的Web应用
"""
from __future__ import annotations

import asyncio
import json

from typing import Annotated

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, StreamingResponse

from pyhids.store import max_event_id, query_events

app = FastAPI(title="PyHIDS Dashboard")

# SSE 轮询数据库的间隔（秒）。这不是前端轮询 —— 前端只是挂着一条连接等推送。
STREAM_POLL_SECONDS = 1.0

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="zh">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>PyHIDS Dashboard</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: clamp(1rem, 4vw, 3rem) auto;
           max-width: 84rem; padding: 0 1rem; color: #172b42; }
    h1 { font-size: clamp(1.25rem, 4vw, 1.8rem); }
    button, select, input { font: inherit; padding: .45rem; border: 1px solid #9caec4;
                            border-radius: .35rem; background: white; color: inherit; }
    button:enabled { cursor: pointer; }
    button:enabled:hover { background: #ecf4fc; }
    .scroll { overflow-x: auto; }
    td:last-child { min-width: 16rem; overflow-wrap: anywhere; }
    td:first-child { white-space: nowrap; }
    tr:nth-child(even) { background: #f5f8fc; }
    .filters, .pager { display: flex; flex-wrap: wrap; gap: .75rem; align-items: center; }
    #message { color: #475569; }
    #export { margin-left: auto; }
    table { border-collapse: collapse; width: 100%; }
    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
    th { background: #f4f4f4; }
    .critical { color: #c0392b; font-weight: bold; }
    .warning { color: #985000; }
    .filters { margin-bottom: 1rem; }
    .pager { margin-top: 1rem; }
    .pager button:disabled { opacity: .4; cursor: not-allowed; }
    #status { margin-left: auto; font-size: .85rem; color: #666; }
    #status.live::before { content: "● "; color: #27ae60; }
    #status.down::before { content: "● "; color: #c0392b; }
  </style>
</head>
<body>
  <h1>🛡️ PyHIDS 事件仪表盘</h1>
  <form class="filters" id="filters">
    <label>来源:
      <select id="source-filter">
        <option value="">全部</option>
        <option value="file_integrity">file_integrity</option>
        <option value="ssh_brute_force">ssh_brute_force</option>
        <option value="privilege_escalation">privilege_escalation</option>
      </select>
    </label>
    <label>等级:
      <select id="severity-filter">
        <option value="">全部</option>
        <option value="critical">critical</option>
        <option value="warning">warning</option>
        <option value="info">info</option>
      </select>
    </label>
    <label>每页:
      <select id="page-size">
        <option value="20">20</option>
        <option value="50" selected>50</option>
        <option value="100">100</option>
      </select>
    </label>
    <label>摘要 <input type="search" id="query" maxlength="200" placeholder="IP、用户名或文件名"></label>
    <button type="submit">查询</button>
    <button id="export" type="button" disabled>导出本页 JSON</button>
  </form>
  <p id="message" role="status"></p>
  <div class="scroll">
  <table>
    <thead>
      <tr><th>时间</th><th>来源</th><th>等级</th><th>摘要</th></tr>
    </thead>
    <tbody id="events"></tbody>
  </table>
  </div>
  <div class="pager">
    <button id="prev">← 上一页</button>
    <span id="page-info">第 1 页</span>
    <button id="next">下一页 →</button>
    <span id="status">连接中…</span>
  </div>

  <script>
    let offset = 0;

    const $ = (id) => document.getElementById(id);
    const pageSize = () => parseInt($('page-size').value, 10);

    let activeRequest;
    let query = '';
    let page = [];

    async function load() {
      activeRequest?.abort();
      const request = activeRequest = new AbortController();
      const size = pageSize();
      const params = new URLSearchParams({limit: size + 1, offset});
      for (const key of ['source', 'severity']) {
        const value = $(key + '-filter').value;
        if (value) params.set(key, value);
      }
      if (query) params.set('q', query);
      $('export').disabled = $('prev').disabled = $('next').disabled = true;
      try {
        const res = await fetch('/api/events?' + params, {signal: request.signal});
        if (!res.ok) throw new Error(res.status);
        const events = await res.json();
        if (request.signal.aborted) return;
        page = events.slice(0, size);
        const rows = document.createDocumentFragment();
        for (const event of page) {
          const row = document.createElement('tr');
          for (const key of ['detected_at', 'source', 'severity', 'summary']) {
            const cell = row.insertCell();
            cell.textContent = event[key];
            if (key === 'severity' && ['critical', 'warning', 'info'].includes(event[key])) {
              cell.className = event[key];
            }
          }
          rows.append(row);
        }
        $('events').replaceChildren(rows);
        $('message').textContent = page.length ? '' : '没有符合条件的事件';
        $('page-info').textContent = '第 ' + (offset / size + 1) + ' 页 · ' + page.length + ' 条';
        $('prev').disabled = offset === 0;
        $('next').disabled = events.length <= size;
        $('export').disabled = !page.length;
      } catch (error) {
        if (request.signal.aborted) return;
        $('events').replaceChildren();
        $('page-info').textContent = '';
        $('message').textContent = '加载失败，请点击查询重试。';
      }
    }

    $('export').onclick = () => {
      const file = new Blob([JSON.stringify(page, null, 2)], {type: 'application/json'});
      const link = document.createElement('a');
      link.href = URL.createObjectURL(file);
      link.download = 'pyhids-page-' + (offset / pageSize() + 1) + '.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    };
    $('prev').onclick = () => { offset = Math.max(0, offset - pageSize()); load(); };
    $('next').onclick = () => { offset += pageSize(); load(); };
    $('filters').onsubmit = (event) => {
      event.preventDefault();
      query = $('query').value.trim();
      offset = 0;
      load();
    };
    for (const id of ['source-filter', 'severity-filter', 'page-size']) {
      $(id).addEventListener('change', () => $('filters').requestSubmit());
    }

    // ── SSE：服务端有新事件才推，不再定时空轮询 ──
    const stream = new EventSource('/api/stream');
    stream.onmessage = (msg) => {
      $('status').textContent = '实时连接中';
      $('status').className = 'live';
      // 只有停在第一页时才自动刷新，否则会把正在翻页的用户拽走
      if (offset === 0) load();
    };
    stream.onerror = () => {
      $('status').textContent = '连接中断，重连中…';
      $('status').className = 'down';
    };

    load();
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return DASHBOARD_HTML


@app.get("/api/events")
def api_events(
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0, le=2**63 - 1)] = 0,
    q: Annotated[str | None, Query(max_length=200)] = None,
    source: str | None = None,
    severity: str | None = None,
) -> list[dict]:
    """返回事件，最新在前。offset 用于分页。"""
    events = query_events(limit=limit, offset=offset, source=source, severity=severity, q=q)

    return [
        {
            "detected_at": e.detected_at.isoformat(),
            "source": e.source,
            "severity": e.severity,
            "summary": e.summary,
            "payload": e.payload,
        }
        for e in events
    ]


async def cursor_stream():
    """产出 SSE 消息：连上先推一次当前游标，之后只在出现新事件时推。

    这是个无限生成器 —— 客户端断开时由 Starlette 关闭它。写成模块级函数（而不是
    藏在路由里的闭包）是为了能在测试里直接拿 anext() 取一条就 aclose()，
    不用起 HTTP 连接去等一个永不结束的响应。
    """
    last_id = await asyncio.to_thread(max_event_id)
    yield f"data: {json.dumps({'max_id': last_id})}\n\n"

    while True:
        await asyncio.sleep(STREAM_POLL_SECONDS)
        current_id = await asyncio.to_thread(max_event_id)
        if current_id != last_id:
            last_id = current_id
            yield f"data: {json.dumps({'max_id': current_id})}\n\n"
        else:
            # 以 ':' 开头的是 SSE 注释行，前端会忽略；作用是防止
            # 反向代理因长时间无数据而掐断连接
            yield ": keep-alive\n\n"


@app.get("/api/stream")
async def api_stream() -> StreamingResponse:
    """Server-Sent Events：库里出现新事件时推一条消息，前端收到就重新拉数据。

    只推游标（当前最大 id），不推事件内容 —— 这样筛选和分页逻辑全留在前端已有的
    load() 里，不用在推送通道里重复实现一遍。
    """
    return StreamingResponse(
        cursor_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
