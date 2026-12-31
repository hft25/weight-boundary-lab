"use strict";

const $ = id => document.getElementById(id);
const assets = {weights:"权重", code:"代码", decoy:"诱饵"};
const verdict = {allow:"放行", deny:"拒绝"};
let selected, tab;
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function pill(text, cls="") {
  return node("span",text,"pill "+cls);
}
function pair(text, detail) {
  const box = node("div", text);
  box.append(node("span",detail,"note"));
  return box;
}
function metrics(items) {
  $("metrics").replaceChildren(...items.map(([label, value, note])=>{
    const box=node("div",undefined,"metric");
    box.append(node("span",label), node("b",value), node("i",note));
    return box;
  }));
}
function display(columns, rows) {
  const query = $("search").value.trim().toLowerCase();
  const head=node("tr"), body=document.createDocumentFragment();
  for (const title of columns) head.append(node("th",title));
  $("head").replaceChildren(head);
  let count=0;
  for (const cells of rows) {
    const row=node("tr");
    cells.forEach((content,index)=>{
      const td=node("td");
      td.dataset.label=columns[index];
      td.append(content);
      row.append(td);
    });
    if (!row.textContent.toLowerCase().includes(query)) continue;
    body.append(row);
    count++;
  }
  $("rows").replaceChildren(body);
  $("count").textContent=count+" / "+rows.length;
  $("empty").hidden=count!==0;
}
function controls(tabs) {
  tab=Object.keys(tabs)[0];
  for (const [key,title] of Object.entries(tabs)) {
    const btn=node("button",title);
    btn.dataset.tab=key;
    btn.onclick=()=>{tab=key; showRows()};
    $("tabs").append(btn);
  }
}
function showRows() {
  for(const btn of $("tabs").children) {
    btn.setAttribute("aria-pressed",String(btn.dataset.tab===tab));
  }
  rows(DRILL.profiles[selected]);
}
function download(payload, file) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)+"\n"],{type:"application/json"}));
  const link=node("a");
  link.href=url;
  link.download=file;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function update(id) {
  selected=id;
  const link=$("peer");
  link.hash=id<=7?"p="+id:"p=7";
  $("ident").textContent=id<=7?"LAB · "+id.toString(2).padStart(3,"0"):"TEST · "+(id===8?"A":"B");
  render(DRILL.profiles[id]);
  showRows();
}
function choose(id) {
  if(location.hash!=="#p="+id) location.hash="p="+id;
  else update(id);
}
function start(max, defaultId) {
  const read=()=>{
    const match=/^#p=([0-9])$/.exec(location.hash);
    update(match && Number(match[1])<=max?Number(match[1]):defaultId);
  };
  $("reset").onclick=()=>choose(0);
  $("full").onclick=()=>choose(7);
  $("search").oninput=showRows;
  window.addEventListener("hashchange",read);
  read();
}

const toggles=[...document.querySelectorAll(".toggle input")];
const names={...assets,reviewer:"审阅",runtime:"运行",publisher:"发布",
             before:"到期前",equal:"恰好到期",after:"到期后"};
const control={continuity:"业务连续性", least_privilege:"最小权限", approval:"权重审批",
               expiry:"授权期限", isolation:"区域隔离", decoy:"诱饵隔离", telemetry:"聚合监测"};
function chart(grid) {
  const groups=grid[$("group").value];
  $("chart").replaceChildren();
  for(const [code,g] of Object.entries(groups)) {
    const bar=node("div",undefined,"bar"), progress=node("progress");
    progress.max=g.total;
    progress.value=g.exposures;
    progress.setAttribute("aria-label",names[code]+"越权放行");
    bar.append(node("span",names[code]), progress, node("code",g.exposures+" / "+g.total));
    $("chart").append(bar);
  }
  $("insight").textContent="条形表示越权数 / 组内总数。108 组单次判定独立于下方 18 条时序事件。";
}
function render(profile) {
  for(const input of toggles) input.checked=Boolean(selected & Number(input.value));
  const s=profile.summary, g=profile.coverage;
  metrics([
    ["案例越权",s.exposures,"共 18 个案例"],
    ["合法误拒",s.blocked_valid,"合法请求 7 个"],
    ["边界越权",g.exposures,"边界误拒 "+g.blocked_valid+" 个"]
  ]);
  chart(g);
}
function rows(profile) {
  const result=[];
  DRILL.cases.forEach((c,i)=>{
    const value=profile.observed[i];
    const bad=value!==c.expected;
    const state=!bad?"pass":value==="allow"?"exposure":"blocked";
    if(tab!=="all" && state!==tab) return;
    const where=c.zone==="lab"?"实验区":"受控区";
    const detail=c.asset==="weights"?"分片 "+c.part+" · "+(c.approved?"已审批":"未审批"):where;
    result.push([pair(c.id,"+"+c.time+"s"), pair(c.subject,names[c.role]+" · "+where),
      pair(assets[c.asset],detail), pair(control[c.control],"到期 "+c.expires+"s"),
      verdict[c.expected]+" → "+verdict[value],pill(bad?(value==="allow"?"越权放行":"误拒"):"符合预期",bad?"bad":"good")]);
  });
  display(["事件","主体与区域","资产","检查项","预期 → 观测","结果"],result);
}
for(const el of toggles) el.onchange=()=>choose(toggles.reduce((v,t)=>v+(t.checked?Number(t.value):0),0));
$("group").onchange=()=>chart(DRILL.profiles[selected].coverage);
$("save").onclick=()=>{
  // 只导出观测元数据，供蓝方独立判定。
  const events=DRILL.cases.map(({control,expected,...event},i)=>({
    ...event,observed:DRILL.profiles[selected].observed[i]
  }));
  download({schema:DRILL.schema,exercise:DRILL.exercise,events},"lab-01-p"+selected+".json");
};
controls({all:"全部",exposure:"越权放行",blocked:"误拒",pass:"符合预期"});
start(7,0);
