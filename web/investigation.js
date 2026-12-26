"use strict";
const el=id=>document.getElementById(id);
const apiBase="/tenants/demo/athletes/athlete-01";
let historyData, records=[], active=false;
const labels={squat:"Squat maximum",cmj:"Countermovement jump",rsi:"Reactive strength index",contacts:"Reactive contacts",internal:"Session RPE load",velocity:"Squat velocity",rdl:"Romanian deadlift",volume:"Resistance volume",jump:"Drop jump height",contact:"Ground contact time",broad:"Standing broad jump"};
Object.assign(labels,{sprint10:"Standing sprint · 10 m",fly30:"Flying sprint · 30 m",intensity:"Strength intensity",duration:"Representative session",rpe:"Session RPE",sprints:"Sprint exposure",sessions:"Weekly frequency"});
const label=m=>labels[m]||m;
function node(parent,tag,content){
 const child=document.createElement(tag);
 if(content!==undefined)child.textContent=content;
 parent.append(child);
 return child;
}
function options(id,items,selected){
 const select=el(id);
 select.replaceChildren();
 for(const [key,value] of items)select.add(new Option(value,key));
 if([...select.options].some(o=>o.value===selected))select.value=selected;
}
function detail(parent,title,data){
 const box=node(parent,"details");
 node(box,"summary",title);
 if(data!==undefined)node(box,"pre",JSON.stringify(data,null,2));
 return box;
}
async function request(path,data){
 const response=await fetch(apiBase+path,{method:data?"POST":"GET",headers:{"X-Demo-Key":"demo-coach-key","Content-Type":"application/json"},body:JSON.stringify(data)});
 const obj=await response.json();
 if(!response.ok)throw Error(obj.code||"Request rejected. Check the period, values and access.");
 return obj;
}
async function task(fn){
 if(active)return;
 active=true;
 el("feedback").textContent="Working with the synthetic history…";
 const controls=[...document.querySelectorAll("#lab input,#lab button,#lab select")];
 controls.forEach(c=>c.disabled=true);
 try{await fn();el("feedback").textContent="";}
 catch(err){el("feedback").textContent=err.message;}
 finally{active=false;controls.forEach(c=>c.disabled=false);}
}
function parameters(){
 return {profile:el("profile").value,start:Number(el("start").value),end:Number(el("end").value)};
}
function change(item){
 if(item.status!=="available")return item.status;
 const f=item.facts;
 return f.first+" → "+f.last+" "+f.unit+" · "+(typeof f.percent==="number"?(f.percent>0?"+":"")+f.percent+"%":"no relative change available")+" · weeks "+f.first_week+"–"+f.last_week+" · n="+f.measured+"/"+f.scheduled+(f.direction==="faster"||f.direction==="slower"?" · "+f.direction:"");
}
function edit(){
 const r=historyData.rows.find(v=>v.id===el("reading").value);
 el("value").value=r.value??"";
 el("setup").textContent=historyData.dates[r.week]+" · block "+(r.week<=5?"I":"II")+" · "+(r.load===null?"":r.load+" kg · ")+" · "+r.protocol+" · "+r.device+" · "+r.conditions+" · "+historyData.units[r.metric]+" · "+r.source;
 el("quality").value=r.quality;
}
function chart(){
 const h=historyData,m=el("metric").value;
 const selected=h.trends[m];
 el("trend").textContent=change(selected)+" · "+selected.limitations.join(" ");
 el("plot").replaceChildren();
 el("marks").replaceChildren();
 el("evidence").replaceChildren();
 for(const metric of ["squat","cmj","rsi"]){
  const b=node(el("marks"),"button",label(metric)+" · "+change(h.trends[metric]));
  b.type="button";
  b.setAttribute("aria-pressed",String(metric===m));
  b.onclick=()=>{el("metric").value=metric;chart();};
 }
 const inputs={rsi:["jump","contact"],internal:["duration","rpe"]}[m]||[m];
 const groups=h.weeks.map(w=>h.rows.filter(r=>r.week===w&&inputs.includes(r.metric)));
 const values=groups.map(g=>{
  if(g.some(r=>r.value===null))return null;
  if(m==="rsi"||m==="internal"){
   if(g.some(r=>r.quality!=="measured"))return null;
   const lookup=k=>g.find(r=>r.metric===k).value;
   return m==="rsi"?lookup("jump")/lookup("contact"):lookup("duration")*lookup("rpe");
  }
  return g[0].value;
 });
 const highest=Math.max(...values,0.001);
 groups.forEach((g,i)=>{
  const b=node(el("plot"),"button"),v=values[i],w=h.weeks[i];
  b.type="button";
  b.title=h.dates[w]+" · "+g.map(r=>r.quality+" "+r.protocol).join(", ");
  b.setAttribute("aria-label",b.title+" "+(v??"missing")+" "+h.units[m]);
  node(b,"small",v===null?"—":Number(v.toPrecision(4)));
  const bar=node(b,"span");
  bar.style.height=(v/highest*75)+"%";
  if(g.some(r=>r.quality==="estimated"))bar.className="estimate";
  node(b,"small","W"+w);
  b.onclick=()=>{
   el("reading").value=g[0].id;
   edit();
   el("evidence").replaceChildren();
   detail(el("evidence"),"Source · "+b.title,g).open=true;
  };
 });
 detail(el("evidence"),"Calculation and source references",selected);
}
function show(parent,r){
 const box=node(parent,"article");
 node(box,"small",(r.request.mode==="live"?"OpenAI":r.request.mode==="baseline"?"Deterministic · no AI":"Simulation · script")+" · "+r.model+" · "+r.created+" UTC");
 node(box,"h2",r.state.replaceAll("_"," "));
 
 if(r.stale)node(box,"p","Outdated · the synthetic history changed. This report uses earlier readings.").className="flag";
 node(box,"p",r.request.question);
 if(r.request.mode==="simulated")node(box,"p","A predefined script selected the tests. Interpretations are illustrative.");
 if(r.request.mode==="baseline")node(box,"p","Deterministic calculations · no language model.");
 node(box,"p",r.snapshot.objective+" · weeks "+r.request.start+"–"+r.request.end);
 if(r.reason)node(box,"p",r.reason).className="flag";
 const report=r.report;
 const results=new Map(r.trace.filter(t=>t.result).map(t=>[t.result.id,t.result]));
 function evidence(id){
  const item=results.get(id);
  const m=item.args.metric;
  if(item.tool==="get_metric_trend")return label(m)+" · "+change(item);
  const f=item.facts;
  const base=item.tool.replaceAll("_"," ")+" "+Object.values(item.args).join(" ");
  if(item.status!=="available")return base+" · "+item.status;
  if(typeof f.pearson_r==="number")return base+" · r="+f.pearson_r+" · n="+f.n;
  if(typeof f.block1==="number")return base+" · "+f.block1.toFixed(2)+" → "+f.block2.toFixed(2)+" "+f.unit;
  return base;
 }
 if(report){
  node(box,"h3","Calculated findings");
  if(report.abstain)node(box,"p","Insufficient evidence for an overall interpretation. Inspect the individual tests below.");
  const comparable=report.findings.map(id=>results.get(id)).filter(x=>x.tool==="get_metric_trend"&&x.status==="available");
  const observation=m=>comparable.find(x=>x.args.metric===m)?.facts;
  const max=observation("squat"),jump=observation("cmj"),rebound=observation("rsi");
  if(max&&jump&&rebound&&[jump,rebound].every(x=>x.first_week===max.first_week&&x.last_week===max.last_week)){
   const direction=f=>f.delta>0?"rose":f.delta<0?"fell":"was unchanged";
   node(box,"p","Across matched endpoints, squat maximum "+direction(max)+", countermovement height "+direction(jump)+" and reactive strength index "+direction(rebound)+".");
  }
  for(const id of report.findings){
   const item=results.get(id);
   const panel=detail(box,evidence(id)+(item.limitations.length?" · "+item.limitations.join(" / "):""),item);
   const ids=new Set(item.refs);
   if(item.tool==="get_imported_strength_session"){
    detail(panel,"Captured strength export and quality",r.snapshot.imported_strength);
   }else{
    detail(panel,"Snapshot measurements",r.snapshot.rows.filter(row=>ids.has(row.id+"@"+row.revision)));
   }
  }
  if(report.hypotheses.length){
   node(box,"h3",r.access==="simulated"?"Scripted hypotheses · unresolved":"Model hypotheses · human review required");
   for(const h of report.hypotheses){
    const card=node(box,"div");
    card.className="interpret";
    node(card,"strong",h.possibility);
    node(card,"p","Support · "+h.support.map(evidence).join(" / "));
    node(card,"p","Counterevidence · "+(h.against.map(evidence).join(" / ")||"None cited"));
   }
  }
  node(box,"h3","Uncertainty and evidence gaps");
  node(box,"p",report.limitations.join(" · ").replaceAll("_"," "));
  node(box,"p",report.uncertainty);
  report.missing.forEach(t=>node(box,"p",t));
  node(box,"h3","Suggested checks");
  report.next_checks.forEach(t=>node(box,"p",t));
 }
 node(box,"p",(r.turns??0)+" turns · "+(r.calls??0)+" requested calls · "+(r.elapsed_ms??"—")+" ms");
 if(r.usage_complete===false)node(box,"p","Provider usage is incomplete. Actual charges are unknown.");
 if(r.usage)detail(box,"Provider token usage and estimated cost",{...r.usage,estimated_usd:r.estimated_usd});
 const log=detail(box,"Analytical trace · "+r.trace.length+" entries");
 for(const t of r.trace)detail(log,t.result?t.source+" · "+t.turn+" · "+t.result.tool+" "+Object.values(t.result.args).join(" "):"Rejected request",t);
 detail(box,"Run events",r.events);
 detail(box,"Captured history · "+r.fingerprint,r.snapshot);
}
async function compare(){
 const entry=records.find(x=>x.id===el("archive").value);
 const area=el("comparison");
 area.replaceChildren();
 if(!entry)return;
 const baseline=records.find(x=>x.request.mode==="baseline"&&Boolean(x.request.include_imported_strength)===Boolean(entry.request.include_imported_strength)&&x.fingerprint===entry.fingerprint&&x.request.start===entry.request.start&&x.request.end===entry.request.end&&x.request.question===entry.request.question&&["COMPLETED","INSUFFICIENT_EVIDENCE"].includes(x.state));
 const fetchRun=x=>request("/investigations/"+x.id+"?profile="+x.request.profile);
 if(entry.request.mode!=="baseline"&&baseline)show(area,await fetchRun(baseline));
 show(area,await fetchRun(entry));
}
async function refresh(id){
 const p=parameters();
 const h=await request("/history?"+new URLSearchParams(p));
 historyData=h;
 options("profile",Object.entries(h.profiles),p.profile);
 options("guide",h.questions.map(q=>[q,q]),el("guide").value);
 if(!el("question").value)el("question").value=h.questions[0];
 const modes=[["baseline","Deterministic · no AI"],["simulated","Simulated AI · script"]];
 if(h.live)modes.push(["live","OpenAI · "+h.live+" · paid"]);
 options("mode",modes,el("mode").value);
 el("imported-source").replaceChildren();
 if(h.imported_strength){
  const source=h.imported_strength.facts.source;
  node(el("imported-source"),"p",source.repository+" · "+source.date+" · import v"+source.import_version+(source.disputed?" · disputed":""));
  detail(el("imported-source"),"Verified source observations and provenance",h.imported_strength);
 }
 el("objective").textContent=h.objective;
 el("period").textContent=h.dates[p.start]+" — "+h.dates[p.end]+" · "+h.note;
 options("metric",Object.keys(h.units).map(m=>[m,label(m)+" · "+h.units[m]]),el("metric").value);
 options("reading",h.rows.map(r=>[r.id,r.id+" · "+r.quality+" · v"+r.revision]),el("reading").value);
 edit();
 chart();
 records=await request("/investigations?limit=50&profile="+p.profile);
 options("archive",records.map(r=>[r.id,(r.stale?"Outdated · ":"")+r.created+" · "+r.model+" · "+r.state+" · "+r.request.question]),id);
 await compare();
}
for(const key of ["profile","start","end","refresh"])el(key).addEventListener(key==="refresh"?"click":"change",()=>task(()=>refresh()));
el("guide").onchange=()=>el("question").value=el("guide").value;
el("archive").onchange=()=>task(compare);
el("metric").onchange=chart;
el("reading").onchange=edit;
el("revisions").onclick=()=>task(async()=>{
 const list=await request("/history/revisions?limit=50&profile="+historyData.profile);
 el("evidence").replaceChildren();
 detail(el("evidence"),"Latest corrections · "+list.length,list).open=true;
});
el("save").onclick=()=>task(async()=>{
 if(!el("value").checkValidity()){el("value").reportValidity();throw Error("Check the revised value.");}
 if(el("profile").value!==historyData.profile)throw Error("Refresh the history before saving.");
 const old=historyData.rows.find(r=>r.id===el("reading").value);
 const quality=el("quality").value;
 const value=["missing","invalidated"].includes(quality)||el("value").value===""?null:Number(el("value").value);
 await request("/history/revisions?profile="+historyData.profile,{expected:historyData.fingerprint,observation:{...old,value,quality,revision:old.revision+1}});
 await refresh(el("archive").value);
});
el("work").onsubmit=event=>{
 event.preventDefault();
 const body={...parameters(),question:el("question").value,mode:el("mode").value,include_imported_strength:el("include-strength").checked};
 task(async()=>{
  el("feedback").textContent="Investigating · "+body.mode+" · waiting for validated results…";
  if(body.mode==="live"&&!window.confirm("Use the server’s single paid investigation allowance for this guided question?"))return;
  const run=await request("/investigations",body);
  await refresh(run.id);
 });
};
task(()=>refresh());
