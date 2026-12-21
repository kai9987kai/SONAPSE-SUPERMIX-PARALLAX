"use strict";
const $=id=>document.getElementById(id);
const data=JSON.parse($("data").textContent);
const labels={persistent:"Retained sensor",random:"Random replacement",structured:"Structured swap",scene:"Wall opening",healthy:"Healthy",stale_healthy:"Stale on healthy",delay:"One-tick delay",missing:"Missing cells",flicker:"Intermittent flips",false_wall:"False walls",mid_swap:"Mid-mission swap"};
const names=Object.keys(labels);
const actions=["North","South","West","East"],arrows=["↑","↓","←","→"];
const color={advice:"#69edd0",local:"#a8b6ff"};
const num=v=>v.toLocaleString("en-US"),fmt=(v,d=2)=>v.toFixed(d),pp=v=>(v>0?"+":"")+fmt(v);
const tickName=v=>v<0?"—":"t"+String(v).padStart(2,"0");
const sign=v=>v>0?"positive":v<0?"negative":"";
const mask=v=>v===null?"none":"0x"+v.toString(16).toUpperCase().padStart(7,"0");
const cases=data.cases.sort((a,b)=>names.indexOf(a.regime)-names.indexOf(b.regime)||a.id-b.id);
let item,t=0,clock=null;
const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
const point=([r,c])=>[24*c+12,24*r+12];
function board(key,id) {
  const run=item[key],i=Math.min(t,run.steps),pos=run.positions[i];
  const size=item.walls.length,side=24*size,ink=color[key],where=point(pos);
  const [cx,cy]=where,[sx,sy]=point(run.positions[0]),door=item.door;
  const opened=door&&i>=door[0]&&door[0]<run.steps;
  let tiles="",food="",grid="";
  for(let r=0;r<size;r++) {
    grid+=`<path d="M0 ${r*24}h${side}M${r*24} 0v${side}" stroke="#1d2c3c" stroke-width=".85"/>`;
    for(let c=0;c<size;c++) {
      const isDoor=door&&r===door[1]&&c===door[2],x=c*24+1.25,y=r*24+1.25;
      if(item.walls[r][c]==="1"&&!(isDoor&&opened)){
        tiles+=`<rect x="${x}" y="${y}" width="21.5" height="21.5" rx="3" fill="#34465a" stroke="#40546a" stroke-width=".6"/><path d="M${x+3} ${y+1}h15" stroke="#53687f" stroke-width=".8"/>`;
      }
      if(isDoor)tiles+=`<rect x="${x}" y="${y}" width="21.5" height="21.5" rx="2" fill="none" stroke="#ffc679" stroke-width="1.5" stroke-dasharray="3 2"/>`;
    }
  }
  const positions=run.positions.slice(0,i+1);
  for(const rp of item.resources) {
    const [x,y]=point(rp),gone=positions.some(p=>p[0]===rp[0]&&p[1]===rp[1]);
    food+=gone?`<circle cx="${x}" cy="${y}" r="3" fill="#896e46"/>`:
      `<g transform="translate(${x} ${y})"><circle r="10" fill="#704b23" opacity=".44"/><path d="M0-6.6L6.6 0 0 6.6 -6.6 0Z" fill="#ffbf69" stroke="#ffe2a9" stroke-width="1.2"/><circle r="2" fill="#fff3ce"/></g>`;
  }
  const path=ps=>ps.map(p=>point(p).join(",")).join(" ");
  const live=i<run.steps,cmd=live?"NSWE".indexOf(run.path[i]):-1;
  const blocked=live&&String(pos)===String(run.positions[i+1]);
  const ghost=$("ghost").checked&&live?`<polyline points="${path(run.positions.slice(i))}" fill="none" stroke="${ink}" opacity=".46" stroke-linejoin="round" stroke-width="2.7" stroke-dasharray="4 4"/>`:"";
  const agent=`<g transform="translate(${cx} ${cy})"><circle r="11" fill="#09111c" stroke="${ink}" stroke-width="2"/><circle r="8" fill="${ink}"/>${live?`<path transform="rotate(${[0,180,270,90][cmd]})" d="M0-6L5 4 0 2 -5 4Z" fill="#0a1624"/>`:'<circle r="3" fill="#0a1624"/>'}</g>`;
  const title=`${key==="local"?"Mapper":"Candidate"}, ${live?"tick "+i:"terminal state"}, row ${pos[0]+1}, column ${pos[1]+1}, ${run.collected[i]} of 5 collected. ${live?actions[cmd]+(blocked?", blocked":", moves"):"Finished"}.`;
  $(id+"Map").innerHTML=`<svg role="img" aria-label="${title}" viewBox="-1 -1 ${side+2} ${side+2}" xmlns="http://www.w3.org/2000/svg"><rect width="${side}" height="${side}" rx="5" fill="#08121e" stroke="#31445a"/>${grid}${tiles}${ghost}<polyline points="${path(positions)}" fill="none" stroke="${ink}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/><circle cx="${sx}" cy="${sy}" r="6" fill="#0b1420" stroke="#eaf2ff" stroke-width="1.5"/>${food}${agent}</svg>`;
  const outcome=$(id+"Outcome");
  outcome.className="badge "+(run.win?"good":"bad");
  outcome.textContent=(run.win?"Win":"Loss")+" · "+run.steps;
  $(id+"Detail").innerHTML=`<span>${run.collected[i]}/5 collected</span><b class="${blocked?"negative":key==="local"?"blue":"mint"}">${live?arrows[cmd]+" "+(blocked?"Blocked":actions[cmd]):"Finished"}</b>`;
}
function patch(id,x,isHint) {
  const off=!x||isHint&&(!x.active||item.hint===null);
  let html="",desc=[];
  for(let i=0;i<25;i++) {
    const val=off?null:x.raw[i],unknown=val==="?";
    const diff=isHint&&!off&&!unknown&&((item.hint>>i)&1);
    const wall=!off&&!unknown&&((+val)^(+diff)),res=!off&&((x.resources>>i)&1);
    const content=off?"":unknown?"?":i===12?"●":res?"◆":"";
    const cell=off?"unavailable":(unknown?"unknown":wall?"wall":"free")+(res?", resource":"")+(diff?", flipped":"");
    desc.push(cell);
    html+=`<span aria-hidden="true" class="pixel${off?" blank":""}${wall?" full":""}${diff?" changed":""}${i===12?" center":""}" title="Cell ${i} · ${cell}">${content}</span>`;
  }
  $(id).innerHTML=html;$(id).setAttribute("role","img");
  $(id).setAttribute("aria-label",off?"View inactive":("5 by 5, in row order. "+desc.join(". ")));
}
function decisions(){
  const x=item.ticks[t],status=$("status");
  $("wire").textContent=item.packet.match(/../g).join(" ").toUpperCase();
  patch("raw",x,false);patch("corrected",x,true);
  const state=!x?"Finished":x.revoked?"Revoked":x.status==="absent"||item.hint===null?"Abstained":x.active?"In use":x.mask!==null?"Local solve":"Idle";
  status.className="badge "+(state==="Revoked"?"bad":state==="In use"?"good":"");
  status.textContent=state;
  $("proposals").innerHTML=[["Local GRU",x?.local],["Packet GRU",x?.donor],["Selected",x?.cmd]].map(([n,a])=>`<div>${n}<b><i>${a==null?"–":arrows[a]}</i>${a==null?"Idle":actions[a]}</b></div>`).join("");
  const reasons={"agree":"The two proposals agree.","corrected task move":"The packet branch chose the task move. No probe was charged.","test disputed exit":"A diagnostic move tests a disputed exit. One probe was spent.","local task move":"The local policy proposed this task move.","revoked":"Evidence rejected the packet before choosing a move. The mapper takes over.","local solution":"The local mask is complete. The mapper takes control.","local":"The local mapper chooses this move.","waiting":"The packet is waiting for evidence."};
  $("reason").innerHTML=x?`<strong>${actions[x.cmd]} · </strong>${reasons[x.why]||x.why}`:"The candidate has reached its terminal state. No further sensor readings are taken.";
  const remain=x?x.remaining:2-item.probes;
  $("budget").innerHTML=[["Moves left",x?60-t:0],["Probes left",remain+" / 2"],["GRU calls",x?x.calls:0]].map(([k,v])=>`<div>${k}<b>${v}</b></div>`).join("");
  $("evidence").innerHTML=!x?"No command at this tick.":`<p>${x.known}/25 anchored bits · ${["no axis","vertical","horizontal","both axes"][x.axes]} · ${x.evidence}. Local estimate ${mask(x.mask)}.</p><p>Mapper on this path · ${actions[x.fallback]}. Probe allowance is after this command. Probes expire after tick 7.</p>`+
    (x.choices.length?`<table><thead><tr><th>Move</th><th>Free</th><th>Exits</th><th>Gain</th><th>Cost</th></tr></thead><tbody>${x.choices.map(([w,n,g,c],a)=>`<tr><th>${actions[a]}</th><td>${w}</td><td>${n}</td><td>${g}</td><td>${c}</td></tr>`).join("")}</tbody></table><p>Free is a heuristic weight out of 100. When proposals differ, the best diagnostic must test a disputed exit and score at least 35 from free × gain − 70 × cost.</p>`:"<p>Packet view inactive. No diagnostic ranking.</p>");
}
function draw(v){
  t=Math.max(0,Math.min(v,+$("tick").max));
  $("tick").value=t;
  $("tick").setAttribute("aria-valuetext",t===+$("tick").max?"Terminal state":"Tick "+t);
  $("counter").textContent=String(t).padStart(2,"0")+" / "+$("tick").max;
  $("prev").disabled=t===0;$("next").disabled=t===+$("tick").max;
  board("advice","a");board("local","b");decisions();
  const timing=item.door?` Door [${item.door[1]}, ${item.door[2]}] opens at tick ${item.door[0]}.`:item.regime==="mid_swap"?" Mask changes at tick 8.":"";
  $("truth").innerHTML=`<strong>Audit</strong> · Sender ${item.donorWin?"won":"failed"}. Decoded hint ${mask(item.hint)}. Target ${mask(t>=8?item.after:item.truth)}.${timing} Final collisions · ${item.advice.hits} candidate, ${item.local.hits} mapper.`;
  if(t===+$("tick").max)pause();
}
function pause(){
  clearInterval(clock);clock=null;
  $("play").setAttribute("aria-label","Play replay");
  $("play").innerHTML='<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M4 2L16 9L4 16Z"/></svg>';
}
function play(){
  if(clock!==null){pause();return}
  if(t===+$("tick").max)draw(0);
  $("play").setAttribute("aria-label","Pause replay");
  $("play").innerHTML='<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M3 2h4v14H3zM11 2h4v14h-4z"/></svg>';
  clock=setInterval(()=>draw(t+1),+$("speed").value);
}
function step(v){pause();draw(v)}
function selectCase(i){
  item=cases[i];$("case").value=i;
  const end=Math.max(item.advice.steps,item.local.steps);
  $("tick").max=end;
  document.querySelectorAll("[data-label]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.label===item.label));
  $("mapid").textContent="#"+item.id+" · "+(item.topology==="maze"?"Maze":"Grid")+(["column","row"].includes(item.family)?" · "+item.family+" pair":"");
  $("marks").innerHTML="";
  for(const [id,key,n,css] of [["jump","first","Diverge","amber"],["revoke","reject","Reject","negative"],["complete","solved","Solve","mint"]]){
    const q=item[key],el=$(id);
    el.textContent=n+" "+tickName(q);el.disabled=q<0;el.onclick=()=>step(q);
    if(q>=0)$("marks").innerHTML+=`<i class="${css}" style="left:${100*q/end}%"></i>`;
  }
  step(Math.max(0,item.first));
  $("announcer").textContent=`${labels[item.regime]} group ${item.id}, ${item.label}. Candidate collected ${item.advice.picks}, mapper collected ${item.local.picks}.`;
}
function byOutcome(label){
  const matched=cases.filter(c=>c.regime===item?.regime&&c.label===label);
  const group=matched.length?cases.indexOf(matched[(matched.indexOf(item)+1)%matched.length]):-1;
  const next=group>=0?group:cases.findIndex(c=>c.label===label);
  if(next>=0)selectCase(next);
}
function init(){
  $("cohort").textContent=data.profile;
  $("case").innerHTML=cases.map((c,i)=>`<option value="${i}">${labels[c.regime]} · #${c.id} · ${c.label}${c.collisionExample?" · blocked":""}</option>`).join("");
  $("case").onchange=e=>selectCase(+e.target.value);
  $("tick").oninput=e=>step(+e.target.value);
  $("prev").onclick=()=>step(t-1);$("next").onclick=()=>step(t+1);
  $("ghost").onchange=()=>draw(t);$("play").onclick=play;
  if(reduce)$("speed").value=840;
  $("speed").onchange=()=>{if(clock!==null){pause();play()}};
  document.querySelectorAll("[data-label]").forEach(b=>b.onclick=()=>byOutcome(b.dataset.label));
  document.addEventListener("keydown",e=>{
    if(e.target.closest("button,input,select,a,summary,[tabindex]")||e.altKey||e.metaKey||e.ctrlKey)return;
    const op={ArrowLeft:()=>step(t-1),ArrowRight:()=>step(t+1)," ":play,Home:()=>step(0),End:()=>step(+$("tick").max)}[e.key];
    if(op){e.preventDefault();op()}
  });
  document.addEventListener("visibilitychange",()=>{if(document.hidden)pause()});
  const q=new URLSearchParams(location.search);
  let i=cases.findIndex(c=>String(c.id)===q.get("group")&&c.regime===q.get("regime"));
  if(i<0)i=cases.findIndex(c=>c.regime==="structured"&&c.label==="loss"&&c.branch>=0);
  if(i<0)i=cases.findIndex(c=>c.label==="loss");
  selectCase(Math.max(0,i));
  if(q.has("tick")&&/^\d+$/.test(q.get("tick")))step(Number(q.get("tick")));
}
function results(){
  const tests=data.tests,locked=!!data.lock;
  $("resultHeading").textContent=num(data.groups)+" matched donors";
  const heading=locked?`${Object.values(tests).filter(v=>v.passed).length} of 6 criteria passed. ${data.passed?"Resource and integrity review remain separate.":"The candidate did not qualify."} The joint difference was ${pp(tests.joint.delta_pp)} points against the mapper, the strongest eligible validation baseline.`:"Development validation only. The locked report is unavailable in this preview.";
  $("summary").textContent=heading;
  const testLabels={transfer:"Retained · R",joint:"Primary · J",healthy:"Healthy · R",random:"Random · R",structured:"Structured · R",scene:"Scene · R"};
  if(locked) {
    const spread=Math.max(1,...Object.values(tests).flatMap(v=>[Math.abs(v.delta_pp),Math.abs(v.lower_pp),Math.abs(v.threshold_pp)]))+.3;
    const scale=v=>50+50*v/spread;
    $("stats").innerHTML=`<div class="blockhead"><h3>Six predeclared tests</h3><span class="muted">95% family · ${num(data.draws)} paired cluster draws</span></div>
    <div class="scroll" tabindex="0" aria-label="Adjusted decision bounds"><table><thead><tr><th>Endpoint</th><th>Δ pp</th><th>Lower</th><th class="plot" style="text-align:center">Lower ── ● estimate</th><th>Point goal</th><th>Lower must exceed</th><th>Test</th></tr></thead><tbody>${Object.keys(testLabels).map(k=>{
      const x=tests[k];
      return `<tr><th scope="row">${testLabels[k]}</th><td class="${sign(x.delta_pp)}">${pp(x.delta_pp)}</td><td>${pp(x.lower_pp)}</td>
      <td class="plot"><div class="axis" aria-hidden="true"><i class="zero"></i><i class="barline ${x.passed?"mint":"negative"}" style="left:${scale(x.lower_pp)}%;width:${Math.max(.1,scale(x.delta_pp)-scale(x.lower_pp))}%"></i></div></td>
      <td>${x.minimum_pp===null?"—":"≥ +"+x.minimum_pp}</td><td>${x.threshold_pp}</td><td><span class="badge ${x.passed?"good":"bad"}">${x.passed?"Pass":"Miss"}</span></td></tr>`
    }).join("")}</tbody></table></div>
    <p class="note">Percentage points, candidate minus mapper. The center line is zero. The marker at the left of each interval is a simultaneous one-sided lower bound, with a sparse-event guard. R measures recipient completion. J averages sender and recipient, then weights the four primary conditions equally. A missed non-inferiority test leaves safety unresolved.</p>`;
  }else $("stats").textContent="Simultaneous bounds become available with the audited confirmation.";
  const tbody=document.querySelector("#outcomes tbody");
  for(const [j,r] of names.entries()){
    const x=data.rates[r];if(!x)continue;
    if(j===0||j===4)tbody.innerHTML+=`<tr class="divider"><th colspan="8">${j===0?"Primary conditions":"Healthy and stress checks"}</th></tr>`;
    tbody.innerHTML+=`<tr><th scope="row">${labels[r]}</th><td>${num(x.n)}</td><td class="mint">${num(x.left)} · ${fmt(x.left_pct)}%</td><td class="blue">${num(x.right)} · ${fmt(x.right_pct)}%</td><td>${num(x.wins)}</td><td>${num(x.ties)}</td><td>${num(x.losses)}</td><td class="${sign(x.delta_pp)}">${pp(x.delta_pp)}</td></tr>`;
  }
  if(data.factorial){
    const f=data.factorial;
    const row=(x)=>`<td>${x.wins}</td><td>${x.losses}</td><td class="${sign(x.delta_pp)}">${pp(x.delta_pp)}</td>`;
    $("history").innerHTML=`<h3>What did the second memory change?</h3><p>For each timing rule, compare two recurrent states with one mixed state. The immediate and delayed rules use identical checks within each pair. Both comparisons are separate from the candidate-versus-mapper test.</p>
      <div class="scroll" tabindex="0" aria-label="Two-state comparisons"><table><thead><tr><th>Activation</th><th colspan="3">Immediate · I2 minus I1</th><th colspan="3">Delayed · D2 minus D1</th><th>Interaction</th></tr><tr><th>Condition</th><th>Rescues</th><th>Losses</th><th>Δ pp</th><th>Rescues</th><th>Losses</th><th>Δ pp</th><th>I − D pp</th></tr></thead>
      <tbody>${names.slice(0,4).map(r=>`<tr><th>${labels[r]}</th>${row(f[r].immediate)}${row(f[r].delayed)}<td>${pp(f[r].interaction_i_minus_d_pp)}</td></tr>`).join("")}</tbody></table></div>`;
  }else $("history").textContent="The factorial table appears with the audited confirmation.";
  const stuck=cases.find(c=>c.collisionExample);
  if(stuck){
    const count=stuck.ticks.filter((x,i)=>x.active&&x.local===x.donor&&
       stuck.advice.positions[i].every((v,j)=>v===stuck.advice.positions[i+1][j])).length;
    $("history").insertAdjacentHTML("beforeend",`<p>When both branches agree, the candidate normally moves without checking. In this selected loss they agreed on a blocked move ${count} times. The mapper finished in ${stuck.local.steps} moves.</p><button id="collision">Replay group #${stuck.id} ↑</button>`);
    $("collision").onclick=()=>{selectCase(cases.indexOf(stuck));$("replay").scrollIntoView();$("case").focus({preventScroll:true})};
  }
  const rep=data.replication;
  $("replica").innerHTML=`<h3>Internal replication</h3><p>${rep?`${num(rep.groups)} fresh donor groups, same frozen checkpoints. Retained recipient change ${pp(rep.tests.transfer.delta_pp)} points. Joint change ${pp(rep.tests.joint.delta_pp)} points. ${Object.values(rep.tests).filter(v=>v.passed).length} of 6 tests passed. Kept separate from confirmation. An independent study is still needed.`:"Separate replication results are unavailable in this view."}</p>`;
  $("receipts").innerHTML=`Report SHA-256 · ${data.hash}<br>Trace index SHA-256 · ${data.archive}<br>Lock · ${data.lock||"development only"}${rep?"<br>Replication report · "+rep.hash:""}`;
}
function project(){
  const v=+$("retention").value,qty=+$("reuse").value,other=$("alternative").value;
  const p=data.projections.find(r=>r.alternative===other&&r.recipients===qty&&r.retention===v/100);
  $("percent").textContent=v+"%";
  const delta=p.benefit-p.mapper;
  const box=(title,rate,ink)=>`<div class="${ink}">${title}<b>${fmt(rate)}%</b><span class="track"><i style="width:${rate}%"></i></span></div>`;
  $("projected").innerHTML=`<div class="small amber">Projected mission average</div><div class="scores">${box("Two memories",p.benefit,"mint")}${box("Mapper",p.mapper,"blue")}</div>
   <p class="note">${pp(delta)} points across one sender and ${qty} recipient${qty===1?"":"s"}. Assumes fixed marginal performance and no extra cost for reuse. Only the single-recipient setup was run.</p>`;
}
const controls={
  mapper:["Local mapper","The selected L and B. Integrates local evidence into a 15 × 15 map, then searches for a resource or frontier. No packet."],
  map_check:["Checked map","Applies the packet to the map after a compatible translation. No recurrent inference."],
  map_hint:["Immediate map","Applies the packet directly to the map until evidence rejects it or local identification is complete."],
  consistent:["Mask filter","Sends only justified corrections to the local Core28 policy. No packet."],
  I1:["I1 · single","Immediate acceptance. One recurrent state carries its mixed history through rejection."],
  I2:["I2 · dual","Immediate acceptance. Keeps the factual local history available after rejection."],
  D1:["D1 · single","Waits for a compatible translation. One state continues after the switch."],
  D2:["D2 · dual","Copies local state at delayed acceptance. Reverts to the separately maintained local history."],
  axis:["Axis rule","Spends a probe on disagreement if the preferred move could reveal an unseen overlap."],
  ignorant:["Blind check","Ranks the options by likely movement and spends an available probe without estimating information gain."],
  task_first:["Task first","Uses the corrected task proposal when eligible. No diagnostic debit."],
  linear:["Linear fit","Quantized regularized regression on signed mission differences, averaged over five development fits."],
  shuffled:["Shuffled labels","Training control with disrupted labels. Uses the same legal features."],
  prior:["Fixed prior","A zero-value prior with the same decision window and legal action set."],
  oracle:["True mask","Privileged reference. Receives the actual mask and a paid update when the sensor changes mid-mission."],
  clean:["Clean input","Privileged reference. Core28 receives uncorrupted observations on the same physical layout."],
  raw:["Raw Core28","The frozen neural policy on the observed sensor with no correction."],
  empty:["Empty message","Sends four zero bytes and follows the matched local fallback."],
  trust:["Always trust","Uses complete advice even when the evidence contradicts it."]
};
function comparison(){
  const k=$("control").value, name=controls[k][0], pair=data.comparisons[k];
  const bar=(title,rate,ink)=>`<div class="${ink}">${title}<b>${fmt(rate)}%</b><span class="track"><i style="width:${rate}%"></i></span></div>`;
  $("controlInfo").textContent=controls[k][1]+" Joint change for the candidate "+pp(data.joint.benefit-data.joint[k])+" points.";
  $("methods").innerHTML=`<div class="scores">${bar("Two memories · J",data.joint.benefit,"mint")}${bar(name+" · J",data.joint[k],"blue")}</div>`;
  $("against").innerHTML=`<table><thead><tr><th>Recipient condition</th><th>Trials</th><th>Two memories</th><th>Control</th><th>Rescues</th><th>Ties</th><th>Losses</th><th>Δ pp</th></tr></thead>
    <tbody>${names.slice(0,4).map(r=>{
      const v=pair[r];return `<tr><th scope="row">${labels[r]}</th><td>${num(v.n)}</td><td class="mint">${num(v.left)}</td><td class="blue">${num(v.right)}</td><td>${num(v.wins)}</td><td>${num(v.ties)}</td><td>${num(v.losses)}</td><td class="${sign(v.delta_pp)}">${pp(v.delta_pp)}</td></tr>`
    }).join("")}</tbody></table>`;
  narrowTables();
}
function setupComparison(){
  const keys=Object.keys(controls).filter(k=>k in data.comparisons).sort((a,b)=>data.joint[b]-data.joint[a]);
  $("control").innerHTML=keys.map(k=>`<option value="${k}">${controls[k][0]} · ${fmt(data.joint[k])}%</option>`).join("");
  $("control").value=keys[0];
  $("control").onchange=comparison;
  const replica=data.replication;
  if(replica){
    const endpoints=["transfer","joint","healthy","random","structured","scene"];
    const titles=["Retained · R","Primary · J","Healthy · R","Random · R","Structured · R","Scene · R"];
    $("replica").insertAdjacentHTML("beforeend",`<details><summary>Separate adjusted bounds</summary><div class="scroll" tabindex="0"><table><thead>
     <tr><th>Endpoint</th><th>Δ pp</th><th>Lower pp</th><th>Point goal</th><th>Lower must exceed</th><th>Test</th></tr></thead>
     <tbody>${endpoints.map((k,j)=>{
       const x=replica.tests[k];return `<tr><th scope="row">${titles[j]}</th><td>${pp(x.delta_pp)}</td><td>${pp(x.lower_pp)}</td><td>${x.minimum_pp===null?"—":"≥ +"+x.minimum_pp}</td><td>${x.threshold_pp}</td><td><span class="badge ${x.passed?"good":"bad"}">${x.passed?"Pass":"Miss"}</span></td></tr>`;
     }).join("")}</tbody></table></div></details>`);
  }
  comparison();
}
function narrowTables(){
  // Keep the table headings available to assistive technology on small screens.
  for(const id of ["outcomes","stats","history","against","replica"]){
    const table=document.querySelector("#"+id+(id==="outcomes"?"":" table"));
    if(!table)continue;
    const labels=[...table.tHead.rows[table.tHead.rows.length-1].cells].map(x=>x.textContent);
    for(const row of table.tBodies[0].rows){
      for(const cell of row.querySelectorAll("td")){
        const n=cell.cellIndex;
        const prefix=id==="history"&&n<=6?(n<4?"I · ":"D · "):"";
        cell.dataset.field=prefix+labels[n];
      }
    }
  }
}
init();results();setupComparison();
for(const id of ["retention","reuse","alternative"])$(id).addEventListener("input",project);
project();
