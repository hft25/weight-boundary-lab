"""Single-file, network-free exercise report. Call render(report) for HTML."""

import base64
import hashlib
from html import escape

_LIMIT = 100

_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f4f5f8;color:#152337;font:15px/1.6 system-ui,"Microsoft YaHei",sans-serif}
main,header>div{width:min(1120px,94%);margin:auto}
header{background:#101e31;color:white;padding:28px 0 54px}
nav,.line,.tools,header section{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
nav{padding-bottom:17px;border-bottom:1px solid #344256;font-weight:650}
nav span{margin-left:auto;font:13px monospace;color:#c6d1e1}
svg,small{color:var(--light)}
header section,.line{justify-content:space-between}
header section{margin-top:26px}
h1,h2,p{margin:0}
h1{font-size:clamp(24px,4vw,38px);letter-spacing:.03em;margin:2px 0 5px}
h2{font-size:19px}
p{color:#c6d1e1}
small{font-weight:bold;letter-spacing:.14em}
code{font:14px/1.6 Consolas,monospace}
aside{font-weight:600;border:1px solid #425066;border-radius:10px;padding:10px 15px;color:var(--light)}
.metrics,.sheet{background:white;border:1px solid #dfe5ed;border-radius:15px;overflow:hidden}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);margin:-30px auto 22px;box-shadow:0 4px 14px #08162f08}
.metrics div{border-left:1px solid #e5ebf1;padding:16px 24px;color:#546478;font-size:14px}
.metrics div:first-child{border-left:none}
strong{display:block;font-size:32px;line-height:1.35;color:#132339;font-variant-numeric:tabular-nums}
.metrics div:first-child strong{color:var(--accent)}
.sheet{margin-bottom:18px}
.line,.tools{padding:17px 22px}
.line span,footer{font-size:13px;color:#586980}
.tools{padding-top:0;gap:6px}
button,input{border:1px solid #d1dae5;color:#344860;background:white;font:inherit;font-size:14px;padding:6px 14px;border-radius:7px}
input{margin-left:auto;min-width:0;max-width:100%}
button{cursor:pointer}
button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:white}
button:hover{border-color:var(--accent)}
table{border-collapse:collapse;width:100%;text-align:left;font-size:14px}
th,td{padding:12px 16px;border-top:1px solid #e6eaf1;vertical-align:top;overflow-wrap:anywhere}
th{font-size:13px;white-space:nowrap;color:#586980;background:#f7f9fc;font-weight:500}
tr:hover td{background:#f9fbff}
td span{display:block;color:#546478;font-size:13px}
b{font-size:13px;white-space:nowrap;display:inline-block;padding:2px 10px;border-radius:6px}
.good{background:#e0f6ef;color:#146146}
.bad{background:#fee8e7;color:#ad2733}
.warn{background:#fff0da;color:#8e4d04}
footer{margin:14px auto 32px}
.empty{padding:30px;text-align:center;color:#526478}
[hidden]{display:none!important}
@media(max-width:780px){
  .metrics{grid-template-columns:repeat(2,1fr)}
  .metrics div{padding:12px 18px}
  input{width:100%}
  table,tbody,tr,td{display:block}
  thead{display:none}
  tr{padding:12px 18px;border-top:1px solid #dfe5ed}
  td{padding:4px 0 4px 5.5rem;position:relative;border:none;min-height:28px}
  td:before{content:attr(data-label);position:absolute;left:0;color:#586980}
  .line,.tools{padding-left:16px;padding-right:16px}
}
@media print{
  .tools{display:none}
  .metrics{margin-top:10px}
  header,header *{background:white;color:black;padding:0}
  tr{break-inside:avoid}
}
"""

_JS = """
const panel = document.querySelector('.tools');
if (panel) {
  const rows = [...document.querySelectorAll('tr[data-status]')];
  const search = panel.querySelector('input');
  const filters = panel.querySelectorAll('button');
  const counter = document.getElementById('count');
  const empty = document.getElementById('empty');
  function update() {
    const active = panel.querySelector('[aria-pressed=true]').dataset.filter;
    const term = search.value.toLowerCase().trim();
    let total = 0;
    for (const row of rows) {
      row.hidden = (active && row.dataset.status !== active) ||
                   !row.textContent.toLowerCase().includes(term);
      if (!row.hidden) total++;
    }
    empty.hidden = total > 0;
    counter.textContent = total + ' / ' + rows.length;
  }
  filters.forEach(button => button.addEventListener('click', () => {
    filters.forEach(other => other.setAttribute('aria-pressed', String(other === button)));
    update();
  }));
  search.addEventListener('input', update);
  panel.hidden = false;
}
"""


_PRODUCT = "Weight Boundary Lab"
_TEAM = "RED TEAM"
_HERO = "模型访问边界验证"
_DESC = "对照授权基线，区分越权放行与合法访问被拒。"
_TITLE = "控制项明细"
_EMPTY = "本轮没有可展示的用例。"
_ITEMS = "cases"
_COLORS = """:root{--accent:#b8333e;--light:#ff9b91}
.matrix{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(230px,100%),1fr))}
.matrix article{padding:14px 20px;border-top:1px solid #e6eaf1;font-size:14px}
.matrix span{display:block;color:#546478;font-size:13px}
progress{display:block;width:100%;height:12px;accent-color:#b8333e;margin:7px 0}"""
_MARK = '<path d="M2 11V3h8m10 0h8v8m0 10v8h-8m-10 0H2v-8M15 8l8 8-8 8-8-8z"/>'
_HEADINGS = ("事件", "控制项", "主体", "资产", "预期", "观测", "结果")
_FILTERS = {"": "全部", "exposure": "越权放行", "blocked_valid": "误拒", "pass": "符合预期"}
_CONTROLS = {
    "least_privilege": "最小权限", "isolation": "区域隔离", "approval": "审批",
    "expiry": "授权期限", "decoy": "诱饵隔离", "continuity": "业务连续性",
    "telemetry": "审计记录",
}
_ASSETS = {"code": "代码", "weights": "权重分片", "decoy": "诱饵"}
_ACTION = {"allow": "放行", "deny": "拒绝"}


def _entry(item: dict) -> str:
    status = item["status"]
    color = {"pass": "good", "exposure": "bad"}.get(status, "warn")
    control, asset = item["control"], item["asset"]
    scope = facts = ""
    if "role" in item:
        scope = f'<span>{_e(item["role"])} / {_e(item["zone"])}</span>'
        if asset == "weights":
            facts = f'<span>#{_e(item["part"])} · {"已审批" if item["approved"] else "未审批"}</span>'
        if control == "expiry":
            facts += f'<span>{_e(item["time"])}s 到达 · {_e(item["expires"])}s 到期</span>'
    return _row(status, [
        f'<code>{_e(item["id"])}</code>',
        _e(_CONTROLS.get(control, control)),
        f'<code>{_e(item["subject"])}</code>' + scope,
        _e(_ASSETS.get(asset, asset)) + facts,
        _e(_ACTION.get(item["expected"], item["expected"])),
        _e(_ACTION.get(item["observed"], item["observed"])),
        f'<b class="{color}">{_e(_FILTERS.get(status, status))}</b>',
    ])


def _overview(report: dict) -> tuple:
    s = report["summary"]
    metrics = [("越权放行", s["exposures"]), ("合法访问误拒", s["blocked_valid"]),
               ("符合预期", s["passed"]), ("用例总数", s["cases"])]
    policy = report["policy"]
    badge = {"baseline": "初始策略", "hardened": "加固策略"}.get(policy, policy)
    if policy == "custom":
        active = "、".join(_CONTROLS.get(key, key) for key in report["guards"])
        badge = f"自选控制 · {active}"
    return metrics, badge, f'本轮共拒绝 {s["denied"]} 次访问。符合预期包括正确放行和正确拒绝。'


def _e(value: object) -> str:
    return escape(str(value), quote=True)


def _hash(text: str) -> str:
    # 只允许本文件中固定的样式与脚本。演练数据永远只作为转义文本插入。
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return base64.b64encode(digest).decode("ascii")


def _row(status: str, cells: list[str]) -> str:
    body = "".join(f'<td data-label="{name}">{cell}</td>'
                   for name, cell in zip(_HEADINGS, cells))
    return f'<tr data-status="{_e(status)}">{body}</tr>'


def _sheet(entries: list[dict]) -> str:
    if not entries:
        return f'<section class="sheet"><div class="empty">{_EMPTY}</div></section>'
    shown = entries[:_LIMIT]
    notice = f"仅显示前 {_LIMIT} 条，完整数据请查 JSON。" if len(entries) > _LIMIT else ""
    rows = "".join(_entry(item) for item in shown)
    heads = "".join(f'<th scope="col">{name}</th>' for name in _HEADINGS)
    buttons = "".join(
        f'<button type="button" aria-pressed="{str(not key).lower()}" data-filter="{key}">{label}</button>'
        for key, label in _FILTERS.items()
    )
    return f"""
<section class="sheet">
  <div class="line"><h2>{_TITLE}</h2>
    <span>{notice} <output aria-live="polite" id="count">{len(shown)} / {len(shown)}</output></span>
  </div>
  <div class="tools" hidden>{buttons}
    <input type="search" aria-label="搜索已展示记录" placeholder="搜索已展示记录">
  </div>
  <table aria-label="{_TITLE}"><thead><tr>{heads}</tr></thead><tbody>{rows}</tbody></table>
  <div class="empty" id="empty" hidden>没有匹配项，请调整筛选条件。</div>
</section>"""


def _matrix(report: dict) -> str:
    if not report.get("matrix"):
        return ""
    tiles = []
    for row in report["matrix"]:
        name = "、".join(_CONTROLS.get(key, key) for key in row["guards"]) or "初始策略"
        count = _e(row["exposures"])
        total = _e(row["cases"])
        tiles.append(f"""<article>{_e(name)}
<progress value="{count}" max="{total}" aria-label="越权放行占比"></progress>
<span>越权放行 {count} / {total}　误拒 {_e(row["blocked_valid"])}</span></article>""")
    return ('<section class="sheet"><div class="line"><h2>控制组合对照</h2>'
            '<span>红色条越短，越权放行越少</span></div>'
            f'<div class="matrix">{"".join(tiles)}</div></section>')


def _grid(report: dict) -> str:
    grid = report.get("coverage")
    if not grid:
        return ""
    tiles = []
    for key, group in grid["by_asset"].items():
        tiles.append(f'<article>{_e(_ASSETS[key])}'
                     f'<span>越权 {_e(group["exposures"])} · 误拒 {_e(group["blocked_valid"])}'
                     f' · 共 {_e(group["total"])} 组</span></article>')
    return (f'<section class="sheet"><div class="line"><h2>当前策略的独立边界检查</h2>'
            f'<span>通过 {_e(grid["passed"])} / {_e(grid["total"])} 组</span></div>'
            f'<div class="matrix">{"".join(tiles)}</div></section>')


def render(report: dict) -> str:
    """Return a static report with optional in-browser filtering."""
    metrics, badge, note = _overview(report)
    cards = "".join(f'<div>{label}<strong>{_e(number)}</strong></div>' for label, number in metrics)
    css = _COLORS + _CSS
    policy = ("default-src 'none'; base-uri 'none'; form-action 'none'; "
              f"style-src 'sha256-{_hash(css)}'; script-src 'sha256-{_hash(_JS)}'")
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="{policy}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_PRODUCT} · {_e(report["exercise"])}</title><style>{css}</style></head>
<body><header><div><nav>
<svg width="30" height="32" viewBox="0 0 30 32" fill="none" stroke="currentColor"
     stroke-width="2" stroke-linejoin="round" aria-hidden="true">{_MARK}</svg>
{_PRODUCT}<span>{_e(report["exercise"])}</span></nav>
<section><div><small>{_TEAM} · 离线演练</small><h1>{_HERO}</h1><p>{_DESC}</p></div>
<aside>{_e(badge)}</aside></section></div></header>
<main><section class="metrics" aria-label="演练汇总">{cards}</section>
{_matrix(report)}{_grid(report)}
{_sheet(report[_ITEMS])}
<footer>{_e(note)}　全部结果来自合成事件，未访问任何模型。</footer></main>
<script>{_JS}</script></body></html>"""
