<script lang="ts">
 import {resolve} from '$app/paths';
 import type {Snippet} from 'svelte';
 let {endOfCharts}:{endOfCharts?:Snippet}=$props();
 import source from '../../../data-preprocess/processed_data/crowdstrike_daily.json';
 type Row=typeof source.rows[number];
 const rows=source.rows;
 const codes=['WN','DL','AA','OO','UA'];
 const names:Record<string,string>={WN:'Southwest',DL:'Delta',AA:'American',OO:'SkyWest',UA:'United'};
 const days=Array.from({length:31},(_,i)=>i+1);
 let selected=$state('DL'),day=$state(19),baselineStart=$state(1),tolerance=$state(1),streak=$state(3);
 let windowStart=$state(19),windowEnd=$state(23);
 let detailSvg:SVGSVGElement;
 let cursorPosition=$state<number|null>(null);
 let cursorDrag=$state<{pointerId:number;offset:number}|null>(null);
 const cursorDay=$derived(cursorPosition??day);
 function pointerDay(e:PointerEvent){
   const matrix=detailSvg.getScreenCTM();
   if(!matrix)return day;
   const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix.inverse());
   return (p.x-60)/26+1;
 }
 function startCursor(e:PointerEvent){
   if(e.button!==0||!e.isPrimary)return;
   e.preventDefault();
   const p=pointerDay(e);
   const offset=Math.abs(p-day)<.55?p-day:0;
   cursorDrag={pointerId:e.pointerId,offset};
   cursorPosition=Math.max(1,Math.min(31,p-offset));
   day=Math.round(cursorPosition);
   detailSvg.setPointerCapture(e.pointerId);
 }
 function moveCursor(e:PointerEvent){
   if(!cursorDrag||e.pointerId!==cursorDrag.pointerId)return;
   cursorPosition=Math.max(1,Math.min(31,pointerDay(e)-cursorDrag.offset));
   day=Math.round(cursorPosition);
 }
 function finishCursor(e:PointerEvent){
   if(!cursorDrag||e.pointerId!==cursorDrag.pointerId)return;
   moveCursor(e);cursorDrag=null;cursorPosition=null;
   if(detailSvg.hasPointerCapture(e.pointerId))detailSvg.releasePointerCapture(e.pointerId);
 }
 function cancelCursor(){cursorDrag=null;cursorPosition=null;}
 function cursorKey(e:KeyboardEvent){
   if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;
   e.preventDefault();
   day=e.key==='Home'?1:e.key==='End'?31:Math.max(1,Math.min(31,day+(e.key==='ArrowRight'?1:-1)));
 }
 const num=(v:number)=>new Intl.NumberFormat('en-US').format(v);
 const n=(r:Row)=>Number(r.date.slice(-2));
 const get=(code:string,d:number)=>rows.find(r=>r.airline===code&&n(r)===d)!;
 const pct=(r:Row)=>100*r.cancellations/r.flights;
 const sum=(rs:Row[],key:'flights'|'cancellations'|'operated'|'arrival_delay_sum'|'arrival_delay_count')=>rs.reduce((s,r)=>s+r[key],0);
 function baseline(code:string){const rs=rows.filter(r=>r.airline===code&&n(r)>=baselineStart&&n(r)<=18);return 100*sum(rs,'cancellations')/sum(rs,'flights')}
 function recovery(code:string){
   const threshold=baseline(code)+tolerance;
   const first=days.find(d=>d>=19&&d<=25&&pct(get(code,d))>threshold);
   if(first===undefined)return {date:null,confirmed:null,elapsed:null,status:'No breach Jul 19–25',threshold};
   for(let d=first+1;d<=32-streak;d++)if(Array.from({length:streak},(_,i)=>get(code,d+i)).every(r=>pct(r)<=threshold))return {date:d,confirmed:d+streak-1,elapsed:d-19,status:'First sustained return',threshold};
   return {date:null,confirmed:null,elapsed:null,status:'Not observed by Jul 31',threshold};
 }
 const stats=$derived(codes.map(code=>{
   const rs=rows.filter(r=>r.airline===code&&n(r)>=windowStart&&n(r)<=windowEnd);
   const post=rows.filter(r=>r.airline===code&&n(r)>=19&&n(r)<=25);
   const peak=post.reduce((a,b)=>pct(a)>pct(b)?a:b);
   return {code,count:sum(rs,'flights'),cancel:sum(rs,'cancellations'),rate:100*sum(rs,'cancellations')/sum(rs,'flights'),peak,baseline:baseline(code),recovery:recovery(code)};
 }));
 const detail=$derived(rows.filter(r=>r.airline===selected));
 const current=$derived(get(selected,day));
 const summary=$derived(stats.find(s=>s.code===selected)!);
 const peakMax=$derived(Math.max(...stats.map(s=>s.rate),5)*1.1);
 const X=(d:number)=>60+(d-1)*26;
 const CY=(v:number)=>182-v/55*125;
 const delayMax=$derived(Math.max(60,...detail.map(r=>r.avg_arrival_delay??0))*1.1);
 const DY=(v:number)=>365-(v+20)/(delayMax+20)*115;
 const line=(value:(r:Row)=>number|null,y:(v:number)=>number)=>{let p='',gap=true;for(const r of detail){const v=value(r);if(v===null){gap=true;continue}p+=`${gap?'M':'L'}${X(n(r))},${y(v)} `;gap=false}return p};
 const heat=(v:number)=>v<.5?'#edf2eb':v<2?'#c9dfd3':v<10?'#efc686':v<30?'#dc8456':'#a83e35';
 function choose(code:string,d?:number){selected=code;if(d!==undefined)day=d}
 function cellKey(e:KeyboardEvent,code:string,d:number){if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(code,d)}}
 function reset(){selected='DL';day=19;baselineStart=1;tolerance=1;streak=3;windowStart=19;windowEnd=23}
 function changeWindowStart(v:number){windowStart=v;windowEnd=Math.max(v,windowEnd)}
 function changeWindowEnd(v:number){windowEnd=v;windowStart=Math.min(v,windowStart)}
</script>


<main>
 <header><div class="kicker">HISTORICAL DISRUPTIONS / JULY 2024</div><p class="draft">FP2 local prototype · <a href={resolve('/covid')}>COVID case study</a></p><h1>One outage.<br/>Different recovery paths.</h1><p class="intro">On July 19, a faulty CrowdStrike update disrupted Windows systems worldwide. Daily flight records show how differently five reporting airlines performed during the following days.</p><p class="scope">Fixed comparison: Southwest (WN), Delta (DL), American (AA), SkyWest (OO), United (UA). Selected by 2019 domestic flight-record count; operating carriers, not combined brand networks.</p></header>
 <section class="finding"><strong>47.4%</strong><p>of Delta's recorded flights were cancelled on <b>July 21</b>, two days after the outage.<br/>The five airlines did not show the same pattern. Inspect the days below, then test how the recovery definition changes the comparison.</p></section>
 <section class="panel"><div class="section-head"><div><div class="kicker">01 / FIND THE DISRUPTION</div><h2>Daily Cancellation Rates by Airline</h2></div><button onclick={reset}>Reset all</button></div><p class="instruction">Each square shows the percentage of an airline’s recorded flights cancelled on one day in July 2024. Darker squares mean higher cancellation rates. Compare rows to see whether airlines experienced disruption on the same dates.</p><p class="chart-help"><strong>Try it:</strong> Click a square to select its airline and day. The daily detail charts and readout update together.</p>
 <div class="legend"><b>Cancellation rate</b>{#each [['#edf2eb','<0.5%'],['#c9dfd3','0.5–2%'],['#efc686','2–10%'],['#dc8456','10–30%'],['#a83e35','≥30%']] as [color,label]}<span><i style:background={color}></i>{label}</span>{/each}</div>
 <div class="wide"><svg viewBox="0 0 1000 310" role="img" aria-label="Daily cancellation heatmap for five airlines in July 2024">
 {#each days as d}<text x={154+(d-1)*26+11} y="25" text-anchor="middle">{d}</text>{/each}
 <text x="154" y="9" class="tiny">JULY 2024 · DAY OF MONTH</text>
 {#each codes as code,i}<text x="141" y={67+i*43} text-anchor="end" class:selected-label={code===selected}>{names[code]} ({code})</text>{#each days as d}{@const r=get(code,d)}<rect x={154+(d-1)*26} y={45+i*43} width="23" height="32" rx="2" fill={heat(pct(r))} stroke={code===selected&&d===day?'#173e4c':'none'} stroke-width="3" role="button" tabindex="0" aria-label={`${names[code]} July ${d}: ${pct(r).toFixed(2)} percent cancelled`} onclick={()=>choose(code,d)} onkeydown={e=>cellKey(e,code,d)}><title>{names[code]} · Jul {d}: {r.cancellations} / {r.flights} cancelled ({pct(r).toFixed(2)}%)</title></rect>{/each}{/each}
 <line x1={154+18*26-2} x2={154+18*26-2} y1="33" y2="263" stroke="#173e4c" stroke-dasharray="4 4"/><text x={154+18*26} y="286" class="event">Jul 19 · outage begins</text>
 </svg></div>
 <div class="readout" aria-live="polite"><strong>{names[selected]} ({selected}) · July {day}</strong><span>{num(current.cancellations)} cancelled / {num(current.flights)} records = <b>{pct(current).toFixed(2)}%</b></span><span>{num(current.operated)} non-cancelled · {current.avg_arrival_delay?.toFixed(1)??'N/A'} min mean arrival delay</span></div></section>
 <div class="columns"><section class="panel"><div class="kicker">02 / MEASURE THE IMPACT</div><h2>Cancellation Rates in the Selected Period</h2><p class="instruction">Bars compare airlines over the same dates, using total cancellations divided by total recorded flights. The table shows the counts behind each rate. These are all observed cancellations in the window, not cancellations individually attributed to CrowdStrike.</p><p class="chart-help"><strong>Try it:</strong> Change From and To to update the comparison. Click a bar to select an airline in the daily charts. This date window does not change the recovery calculation below.</p><div class="controls"><label>From <select value={windowStart} onchange={e=>changeWindowStart(Number(e.currentTarget.value))}>{#each days as d}<option value={d}>Jul {d}</option>{/each}</select></label><label>To <select value={windowEnd} onchange={e=>changeWindowEnd(Number(e.currentTarget.value))}>{#each days as d}<option value={d}>Jul {d}</option>{/each}</select></label></div>
 <svg viewBox="0 0 570 275" role="img" aria-label="Cancellation rates over the selected comparison window">
 {#each [0,.25,.5,.75,1] as f}<line x1={135+f*330} x2={135+f*330} y1="28" y2="244" class="grid"/><text x={135+f*330} y="20" text-anchor="middle">{(peakMax*f).toFixed(0)}%</text>{/each}
 {#each stats as s,i}<g role="button" tabindex="0" aria-label={`Select ${names[s.code]} comparison`} onclick={()=>choose(s.code)} onkeydown={e=>{if(e.key==='Enter')choose(s.code)}}><text x="123" y={59+i*43} text-anchor="end" class:selected-label={s.code===selected}>{names[s.code]}</text><rect x="135" y={43+i*43} width={s.rate/peakMax*330} height="25" rx="2" fill={s.code===selected?'#234d61':'#b8cbc3'}/><text x={143+s.rate/peakMax*330} y={60+i*43}>{s.rate.toFixed(1)}%</text><title>{names[s.code]}: {num(s.cancel)} cancellations / {num(s.count)} records</title></g>{/each}
 </svg><table><caption>July {windowStart}–{windowEnd}, 2024 · reporting operators</caption><thead><tr><th>Airline</th><th>Records</th><th>Cancelled</th><th>Rate</th></tr></thead><tbody>{#each stats as s}<tr class:chosen={s.code===selected}><th>{s.code}</th><td>{num(s.count)}</td><td>{num(s.cancel)}</td><td>{s.rate.toFixed(2)}%</td></tr>{/each}</tbody></table></section>
 <section class="panel"><div class="kicker">03 / EXAMINE ONE AIRLINE</div><h2>{names[selected]}: Daily Cancellations and Delay</h2><p class="instruction">The upper chart shows the selected airline’s daily cancellation rate; the lower chart shows mean arrival delay among valid records. Negative delay means early arrival. The dashed teal line is the chosen cancellation threshold, and the peach band marks July 19–25 as event context.</p><p class="chart-help"><strong>Try it:</strong> Drag the date cursor across either chart, click a date, or choose Day. The charts and readout follow the same date. Keyboard: focus the chart and use Left/Right.</p><div class="controls"><label>Airline <select bind:value={selected}>{#each codes as c}<option value={c}>{names[c]} ({c})</option>{/each}</select></label><label>Day <select bind:value={day}>{#each days as d}<option value={d}>Jul {d}</option>{/each}</select></label></div>
 <div class="wide"><svg bind:this={detailSvg} class="detail-chart" class:cursor-dragging={cursorDrag!==null} viewBox="0 0 880 415" role="group" aria-label="Selected airline daily cancellation and arrival delay" onpointermove={moveCursor} onpointerup={finishCursor} onpointercancel={cancelCursor} onlostpointercapture={cancelCursor}>
 <rect x={X(19)-13} y="41" width={X(25)-X(19)+26} height="330" fill="#f7eadb"/>
 <text x="60" y="27" class="axis-title">Cancellation rate (%)</text>{#each [0,10,30,50] as t}<line x1="60" x2="840" y1={CY(t)} y2={CY(t)} class="grid"/><text x="48" y={CY(t)+4} text-anchor="end">{t}</text>{/each}
 <line x1="60" x2="840" y1={CY(summary.recovery.threshold)} y2={CY(summary.recovery.threshold)} stroke="#177b74" stroke-dasharray="5 4"/><path d={line(pct,CY)} class="line" stroke="#bf503d"/>
 <text x="60" y="233" class="axis-title">Mean arrival delay (minutes; valid records)</text>{#each [-20,0,delayMax/2,delayMax] as t}<line x1="60" x2="840" y1={DY(t)} y2={DY(t)} class="grid"/><text x="48" y={DY(t)+4} text-anchor="end">{t.toFixed(0)}</text>{/each}<path d={line(r=>r.avg_arrival_delay,DY)} class="line" stroke="#177b74"/>
 {#each days as d}<circle cx={X(d)} cy={CY(pct(get(selected,d)))} r={day===d?5:2.5} fill="#bf503d" pointer-events="none"/>{/each}
 <line x1={X(19)} x2={X(19)} y1="41" y2="371" stroke="#233f4b" stroke-dasharray="3 4" pointer-events="none"/>
 <rect class="day-scrubber" data-testid="day-scrubber" x="48" y="30" width="804" height="344" fill="transparent" role="slider" tabindex="0" aria-label="Drag selected day" aria-valuemin="1" aria-valuemax="31" aria-valuenow={day} aria-valuetext={`July ${day}, ${names[selected]}`} onpointerdown={startCursor} onkeydown={cursorKey}/>
 <g class="date-cursor" pointer-events="none"><line x1={X(cursorDay)} x2={X(cursorDay)} y1="41" y2="371" stroke="#234d61" stroke-width="1.8"/><rect class="cursor-handle" x={X(cursorDay)-9} y="33" width="18" height="14" rx="4" fill="#fffefa" stroke="#234d61" stroke-width="1.8"/><line x1={X(cursorDay)-3} x2={X(cursorDay)-3} y1="37" y2="43" stroke="#234d61"/><line x1={X(cursorDay)+3} x2={X(cursorDay)+3} y1="37" y2="43" stroke="#234d61"/></g>
 {#each [1,5,10,15,19,23,27,31] as d}<text x={X(d)} y="393" text-anchor="middle">Jul {d}</text>{/each}
 </svg></div><div class="detail-note"><b>July {day}</b><span>{pct(current).toFixed(2)}% cancelled · {current.avg_arrival_delay?.toFixed(1)??'N/A'} min mean delay</span><span>Threshold: {summary.recovery.threshold.toFixed(2)}% · peach band: Jul 19–25 event context</span></div></section></div>
 <section class="panel recovery"><div class="kicker">04 / DEFINE RECOVERY BEFORE RANKING IT</div><h2>Return Below the Cancellation Threshold</h2><p class="instruction">The table reports the start of the first run of consecutive days below a chosen cancellation-rate threshold, after a breach during July 19–25. This is a return under a specific rule, not proof of full service recovery. A return beyond July 31 cannot be observed in these data.</p><p class="chart-help"><strong>Try it:</strong> Change the pre-event dates, threshold margin or required consecutive days to see whether return dates change.</p>
 <div class="controls"><label>Pre-event baseline <select bind:value={baselineStart}><option value={1}>Jul 1–18 (18 days)</option><option value={8}>Jul 8–18 (11 days)</option><option value={12}>Jul 12–18 (7 days)</option></select></label><label>Threshold allowance <select bind:value={tolerance}>{#each [.5,1,2,3] as t}<option value={t}>Baseline + {t} percentage points</option>{/each}</select></label><label>Consecutive days <select bind:value={streak}>{#each [2,3,5] as t}<option value={t}>{t} days</option>{/each}</select></label></div>
 <p class="rule">Baseline = total cancellations / total records in the chosen pre-event window, calculated separately for each airline. A run starting on July 25 with 3 days is confirmed only after July 27. “Days after outage” = return date − July 19.</p>
 <div class="table-scroll"><table><caption>Cancellation-rate recovery only · observation ends July 31</caption><thead><tr><th>Reporting airline</th><th>Baseline</th><th>Threshold</th><th>First sustained return</th><th>Days after outage</th><th>Confirmed through</th></tr></thead><tbody>{#each stats as s}<tr class:chosen={s.code===selected}><th><button class="text-button" onclick={()=>choose(s.code)}>{names[s.code]} ({s.code})</button></th><td>{s.baseline.toFixed(2)}%</td><td>{s.recovery.threshold.toFixed(2)}%</td><td>{s.recovery.date?`Jul ${s.recovery.date}`:s.recovery.status}</td><td>{s.recovery.elapsed??'—'}</td><td>{s.recovery.confirmed?`Jul ${s.recovery.confirmed}`:'—'}</td></tr>{/each}</tbody></table></div>
 <p class="note"><b>A metric, not a verdict.</b> No breach means no observed cancellation-rate threshold breach in Jul 19–25, not “unaffected.” A first sustained return can be followed by later disruption. This rule does not test delay, passenger rebooking, baggage recovery or schedule cuts. Pre-event days include holidays and weather; try another baseline and threshold.</p></section>
 {@render endOfCharts?.()}
 <section class="methods" id="case-data-notes"><h2>Data, scope and interpretation</h2><div class="columns"><div><h3>What was downloaded</h3><p>Official BTS July 2024 Reporting Carrier On-Time Performance ZIP. We aggregate by scheduled FlightDate and reporting operator, retaining sums and valid counts. All 155 airline-day rows are present. Daily flight, cancellation and diversion totals exactly match the teammate's July aggregates for all five operators.</p><p>Records include cancelled and diverted flights. Non-cancelled counts include diversions. Average arrival delay uses valid ArrDelay records and can be negative. Neither cancelled flights nor missing arrival records are assigned zero delay.</p></div><div><h3>What we can conclude</h3><p>The charts describe timing, magnitude and differences in observed disruption. They do not identify a causal share attributable to CrowdStrike. Reporting operator DL is not the full Delta Connection network; SkyWest operates for several brands. Rates are more comparable than raw cancellation counts, but route mix and exposure still differ.</p><p>Only July is downloaded for this draft: 18 pre-event days and 13 days starting with Jul 19. Recovery beyond Jul 31 is unobserved. The five companies are fixed using 2019 volume so the COVID and CrowdStrike cases use the same comparison group.</p></div></div><p class="sources"><a href={source.metadata.source_url}>Download official BTS raw ZIP</a> · <a href="https://www.crowdstrike.com/en-us/blog/to-our-customers-and-partners/" target="_blank" rel="noreferrer">CrowdStrike incident statement</a> · <a href="https://www.bts.gov/topics/airlines-and-airports/understanding-reporting-causes-flight-delays-and-cancellations" target="_blank" rel="noreferrer">BTS reporting definitions</a></p></section><footer>Daily data prototype · July 2024 · Linked selection, common-scale comparison and explicit recovery assumptions</footer>
</main>

<style>
 :global(body){margin:0;background:#f5f3ed;color:#233d46;font-family:Arial,Helvetica,sans-serif}:global(*){box-sizing:border-box}main{max-width:1360px;margin:auto;padding:46px 44px 24px}.kicker{font-size:11px;letter-spacing:1.7px;font-weight:700;color:#65756f}.draft{font-size:12px;color:#647771;margin:12px 0}h1{font-family:Georgia,serif;font-size:clamp(46px,6vw,76px);font-weight:400;line-height:1.04;letter-spacing:-1.8px;margin:22px 0}.intro{font-size:18px;line-height:1.65;max-width:820px}.scope{font-size:12px;line-height:1.7;color:#647771;max-width:900px}.finding{display:flex;gap:30px;align-items:center;padding:24px 0;border-block:1px solid #cbd4cb;margin:30px 0}.finding>strong{font:58px Georgia,serif;color:#ad4939}.finding p{font-size:14px;line-height:1.7;max-width:820px}.panel{background:#fffefa;border:1px solid #d9e0d6;padding:25px;margin-bottom:22px}.section-head{display:flex;justify-content:space-between;align-items:center}h2{font:29px Georgia,serif;margin:10px 0 12px;line-height:1.25}.instruction,.rule{font-size:13px;line-height:1.7;color:#5b6f70;margin:10px 0 18px}.legend{display:flex;gap:18px;flex-wrap:wrap;font-size:12px;align-items:center;margin:20px 0}.legend span{display:flex;align-items:center;gap:5px}.legend i{width:18px;height:12px;display:block}.legend b{font-weight:400}.wide{overflow-x:auto}.wide svg{min-width:690px}svg{display:block;width:100%}svg text{font-size:13px;fill:#586f70;font-family:Arial,sans-serif}.tiny{font-size:10px}.selected-label{fill:#173d4c;font-weight:bold}.event{fill:#9b503c}.grid{stroke:#e5e8e0;stroke-width:1}.axis-title{font-weight:bold;fill:#233d46}.line{fill:none;stroke-width:2.4;stroke-linejoin:round;stroke-linecap:round}svg [role=button]{cursor:pointer}svg [role=button]:focus-visible{outline:2px solid #234d61}.readout{display:flex;flex-wrap:wrap;gap:12px 25px;background:#edf2eb;padding:15px;font-size:13px}.readout strong{color:#173d4c}.columns{display:grid;grid-template-columns:1fr 1fr;gap:22px}.columns>.panel{min-width:0}.controls{display:flex;flex-wrap:wrap;align-items:center;gap:14px;margin:16px 0 20px}label{font-size:12px;display:flex;gap:8px;align-items:center}select,button{font:inherit;font-size:12px;padding:8px 10px;border:1px solid #bac9c1;border-radius:3px;background:#fffefa;color:#233d46}button{cursor:pointer}button:hover{background:#e5eee7}button:focus-visible,select:focus-visible{outline:2px solid #c17b3f;outline-offset:2px}table{border-collapse:collapse;width:100%;font-size:12px;text-align:right}caption{text-align:left;font-size:12px;color:#607371;margin-bottom:12px}th,td{padding:11px 9px;border-bottom:1px solid #e1e6dc}th:first-child{text-align:left}thead th{font-weight:600;color:#607371;background:#f1f4ed}.chosen{background:#eaf1ed}.note{font-size:12px;color:#607371;line-height:1.8;border-top:1px solid #dfe5da;padding-top:15px;margin:20px 0 0}.detail-note{padding:14px;background:#edf2eb;display:flex;flex-direction:column;gap:9px;font-size:12px}.text-button{padding:0;border:0;background:none;text-align:left;font-size:12px;font-weight:600}.table-scroll{overflow-x:auto}.recovery{margin-top:2px}.recovery table{min-width:800px}.methods{padding:22px 0}.methods h3{font-size:14px}.methods p{font-size:12px;color:#607371;line-height:1.8}.sources{padding-top:16px;border-top:1px solid #cbd4cb}a{color:#177b74}footer{font-size:11px;color:#73857e;border-top:1px solid #cbd4cb;padding:18px 0}@media(max-width:1050px){.columns{grid-template-columns:1fr}.methods .columns{gap:5px}}@media(max-width:600px){main{padding:25px 16px}h1{font-size:47px}.intro{font-size:16px}.panel{padding:20px 13px}.finding{gap:16px;align-items:flex-start;flex-direction:column}.finding>strong{font-size:49px}.legend{gap:10px}h2{font-size:25px}.section-head{align-items:flex-start;gap:10px}.readout{font-size:12px}.controls label{flex-wrap:wrap}.recovery table{font-size:11px}}
 .detail-chart{touch-action:pan-y;user-select:none}.day-scrubber{cursor:ew-resize;touch-action:none;outline:none}.day-scrubber:focus{outline:none}.cursor-dragging .day-scrubber{cursor:grabbing}.detail-chart:has(.day-scrubber:focus-visible) .cursor-handle{stroke:#bf7834;stroke-width:3}.date-cursor{user-select:none}
</style>
