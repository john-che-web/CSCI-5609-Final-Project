<script lang="ts">
 import {resolve} from '$app/paths';
 import source from '../../../data-preprocess/processed_data/september11_browser.json';
 type Daily=typeof source.daily[number];
 type Monthly={month:string;code:string;flights:number;cancellations:number;diversions:number;avg_arrival_delay:number|null};
 const codes=source.metadata.codes;
 const names:Record<string,string>={ALL:'All reporting airlines',WN:'Southwest',DL:'Delta',UA:'United',US:'US Airways',AA:'American'};
 const days=Array.from({length:30},(_,i)=>i+1);
 const months=Array.from({length:48},(_,i)=>`${2000+Math.floor(i/12)}-${String(i%12+1).padStart(2,'0')}`);
 let selected=$state('ALL'),day=$state(11),monthIndex=$state(20),from=$state(11),to=$state(17);
 let monthlyMetric=$state('index'),matched=$state(true);
 let dailySvg:SVGSVGElement,monthlySvg:SVGSVGElement;
 let drag=$state<{kind:'daily'|'monthly';id:number;offset:number}|null>(null);
 let preview=$state<number|null>(null);
 const X=(index:number,total:number)=>72+index/(total-1)*856;
 const rate=(r:{flights:number;cancellations:number})=>100*r.cancellations/r.flights;
 const noncancel=(r:Daily)=>r.flights-r.cancellations;
 const fmt=(n:number)=>new Intl.NumberFormat('en-US').format(Math.round(n));
 const date=(s:string)=>new Date(s+'-02T12:00:00').toLocaleDateString('en-US',{month:'short',year:'numeric'});
 const get=(code:string,d:number)=>source.daily.find(r=>r.code===code&&Number(r.date.slice(-2))===d)!;
 const series=$derived(source.daily.filter(r=>r.code===selected));
 const current=$derived(get(selected,day));
 const monthlyName=$derived(selected==='ALL'&&matched?'Same five reporting airlines':names[selected]);
 const monthRows:Monthly[]=$derived(selected==='ALL'&&matched?months.flatMap(month=>{
   const rs=source.monthly.filter(r=>r.month===month&&codes.includes(r.code));
   if(rs.length!==codes.length)return [];
   return [{month,code:'ALL',flights:rs.reduce((s,r)=>s+r.flights,0),cancellations:rs.reduce((s,r)=>s+r.cancellations,0),diversions:rs.reduce((s,r)=>s+r.diversions,0),avg_arrival_delay:null}];
 }):source.monthly.filter(r=>r.code===selected));
 const currentMonth=$derived(monthRows.find(r=>r.month===months[monthIndex]));
 const baseline=(r:Monthly)=>monthRows.find(b=>b.month==='2000-'+r.month.slice(-2));
 const index=(r:Monthly)=>{const b=baseline(r);return b?100*(r.flights-r.cancellations)/(b.flights-b.cancellations):null};
 const volumeMax=$derived(Math.ceil(Math.max(...series.map(noncancel))/5000)*5000);
 const volumeY=(n:number)=>174-n/volumeMax*125;
 const rateY=(n:number)=>359-n/100*125;
 const monthMax=$derived(monthlyMetric==='index'?Math.max(120,Math.ceil(Math.max(...monthRows.map(r=>index(r)??0))/20)*20):Math.ceil(Math.max(...monthRows.map(r=>monthlyMetric==='count'?r.flights-r.cancellations:r.flights))/100000)*100000);
 const monthY=(n:number)=>281-n/monthMax*220;
 function dailyPath(value:(r:Daily)=>number,y:(n:number)=>number){return series.map((r,i)=>`${i?'L':'M'}${X(Number(r.date.slice(-2))-1,30)},${y(value(r))}`).join(' ')}
 function monthlyPath(){let path='',gap=true;for(let i=0;i<48;i++){const r=monthRows.find(r=>r.month===months[i]);const v=r?(monthlyMetric==='index'?index(r):monthlyMetric==='count'?r.flights-r.cancellations:r.flights):null;if(v===null){gap=true;continue}path+=`${gap?'M':'L'}${X(i,48)},${monthY(v)} `;gap=false}return path}
 const stats=$derived(codes.map(code=>{
   const rs=source.daily.filter(r=>r.code===code&&Number(r.date.slice(-2))>=from&&Number(r.date.slice(-2))<=to);
   const flights=rs.reduce((a,r)=>a+r.flights,0),cancelled=rs.reduce((a,r)=>a+r.cancellations,0);
   return {code,flights,cancelled,rate:100*cancelled/flights};
 }).sort((a,b)=>b.rate-a.rate));
 const heat=(v:number)=>v<2?'#eaf0e8':v<10?'#c4d9cc':v<30?'#e6c386':v<70?'#da885e':'#a93e35';
 function reset(){selected='ALL';day=11;monthIndex=20;from=11;to=17;monthlyMetric='index';matched=true}
 function coordinate(e:PointerEvent,kind:'daily'|'monthly'){
   const matrix=(kind==='daily'?dailySvg:monthlySvg).getScreenCTM();if(!matrix)return 0;
   const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix.inverse());
   return (p.x-72)/856*(kind==='daily'?29:47);
 }
 function begin(e:PointerEvent,kind:'daily'|'monthly'){
   if(e.button!==0||!e.isPrimary)return;e.preventDefault();
   const p=coordinate(e,kind),current=kind==='daily'?day-1:monthIndex;
   drag={kind,id:e.pointerId,offset:Math.abs(p-current)<.5?p-current:0};
   (kind==='daily'?dailySvg:monthlySvg).setPointerCapture(e.pointerId);move(e);
 }
 function move(e:PointerEvent){if(!drag||drag.id!==e.pointerId)return;preview=Math.max(0,Math.min(drag.kind==='daily'?29:47,coordinate(e,drag.kind)-drag.offset));if(drag.kind==='daily')day=Math.round(preview)+1;else monthIndex=Math.round(preview)}
 function finish(e:PointerEvent){if(!drag||drag.id!==e.pointerId)return;const svg=drag.kind==='daily'?dailySvg:monthlySvg;move(e);drag=null;preview=null;if(svg.hasPointerCapture(e.pointerId))svg.releasePointerCapture(e.pointerId)}
 function cancel(){drag=null;preview=null}
 function key(e:KeyboardEvent,kind:'daily'|'monthly'){
   if(!['ArrowLeft','ArrowRight','Home','End'].includes(e.key))return;e.preventDefault();
   const old=kind==='daily'?day-1:monthIndex,max=kind==='daily'?29:47;
   const next=e.key==='Home'?0:e.key==='End'?max:Math.max(0,Math.min(max,old+(e.key==='ArrowRight'?1:-1)));
   if(kind==='daily')day=next+1;else monthIndex=next;
 }
 const cursorX=$derived(X(drag?.kind==='daily'&&preview!==null?preview:day-1,30));
 const monthCursorX=$derived(X(drag?.kind==='monthly'&&preview!==null?preview:monthIndex,48));
</script>

<svelte:head><title>September 11 and U.S. flights · FP2 draft</title><meta name="description" content="Explore daily September 2001 flight cancellations, reporting-airline differences, and monthly traffic after September 11."/></svelte:head>
<main>
 <header><div class="kicker">HISTORICAL DISRUPTIONS / SEPTEMBER 2001</div><h1>Flights restarted.<br/>Service took longer.</h1><p class="intro">September 11 brought an abrupt shutdown of U.S. commercial aviation. Explore the immediate disruption, differences between airlines, and flight-record volumes in the following months.</p><p class="scope">Domestic BTS reporting-carrier records. National totals include all reporting airlines. Company comparisons use the five largest operators by 2000 flight-record count: Southwest, Delta, United, US Airways and American.</p></header>
 <section class="finding"><div><strong>85.48%</strong><span>of recorded flights cancelled<br/>September 11, 2001</span></div><div><strong>91.77%</strong><span>cancelled on September 13<br/>reopening did not mean normal service</span></div><p>Commercial flights began to resume on September 13 at airports meeting new security requirements. The monthly view asks a separate question: did the volume of recorded service return?</p></section>
 <div class="toolbar"><label>Reporting airline <select bind:value={selected}><option value="ALL">All reporting airlines</option>{#each codes as c}<option value={c}>{names[c]} ({c})</option>{/each}</select></label><button onclick={reset}>Reset exploration</button></div>
 <section class="panel"><div class="kicker">01 / THE IMMEDIATE SHOCK</div><div class="heading"><h2>What happened day by day?</h2><span>{names[selected]}</span></div><p class="instruction">Drag the date cursor across either chart or choose a day below. The cursor, highlighted heatmap cell and readouts move together. Keyboard: focus the chart and use Left/Right. The peach band marks September 11–13, not the full disruption.</p>
 <div class="wide"><svg bind:this={dailySvg} viewBox="0 0 1000 420" class="scrub-chart" role="group" aria-label="Daily September 2001 non-cancelled records and cancellation rate" onpointermove={move} onpointerup={finish} onpointercancel={cancel} onlostpointercapture={cancel}>
 <rect x={X(10,30)-14} y="32" width={X(12,30)-X(10,30)+28} height="333" fill="#f7e6d7"/><text x={X(10,30)-12} y="20" class="event">Sep 11–13 · shutdown / initial reopening</text>
 <text x="72" y="44" class="axis-title">Non-cancelled flight records (includes diversions)</text>
 {#each [0,volumeMax/2,volumeMax] as t}<line x1="72" x2="928" y1={volumeY(t)} y2={volumeY(t)} class="grid"/><text x="60" y={volumeY(t)+4} text-anchor="end">{fmt(t)}</text>{/each}
 <path d={dailyPath(noncancel,volumeY)} class="line" stroke="#264d67"/>
 <text x="72" y="222" class="axis-title">Cancelled / recorded flights (%)</text>
 {#each [0,25,50,75,100] as t}<line x1="72" x2="928" y1={rateY(t)} y2={rateY(t)} class="grid"/><text x="60" y={rateY(t)+4} text-anchor="end">{t}%</text>{/each}<path d={dailyPath(rate,rateY)} class="line" stroke="#c14e39"/>
 {#each [1,5,10,15,20,25,30] as d}<text x={X(d-1,30)} y="390" text-anchor="middle">Sep {d}</text>{/each}
 <circle cx={X(day-1,30)} cy={volumeY(noncancel(current))} r="5" fill="#264d67"/><circle cx={X(day-1,30)} cy={rateY(rate(current))} r="5" fill="#c14e39"/>
 <rect class="scrubber" data-testid="daily-cursor" x="60" y="30" width="880" height="339" fill="transparent" role="slider" tabindex="0" aria-label="Inspect September day" aria-valuemin="1" aria-valuemax="30" aria-valuenow={day} aria-valuetext={`September ${day}, ${names[selected]}`} onpointerdown={e=>begin(e,'daily')} onkeydown={e=>key(e,'daily')}/>
 <g pointer-events="none"><line x1={cursorX} x2={cursorX} y1="32" y2="365" stroke="#177b74" stroke-width="1.5"/><rect class="cursor-handle" x={cursorX-8} y="28" width="16" height="13" rx="3" fill="#fffefa" stroke="#177b74" stroke-width="2"/></g>
 </svg></div>
 <div class="controls"><label>Day <select bind:value={day}>{#each days as d}<option value={d}>September {d}</option>{/each}</select></label><button onclick={()=>day=10}>Before · Sep 10</button><button onclick={()=>day=11}>Sep 11</button><button onclick={()=>day=12}>Sep 12</button><button onclick={()=>day=13}>Initial reopening · Sep 13</button></div>
 <div class="readout" aria-live="polite"><strong>{names[selected]} · September {day}</strong><span>{fmt(current.cancellations)} cancelled / {fmt(current.flights)} records = <b>{rate(current).toFixed(2)}%</b></span><span>{fmt(noncancel(current))} non-cancelled records · {current.avg_arrival_delay?.toFixed(1)??'N/A'} min mean arrival delay</span></div>
 <p class="note"><b>Read the denominator.</b> Cancelled flights remain in the record count. Arrival delay describes only flights with valid arrival-delay values. Scheduled FlightDate is not proof of actual movement on that calendar day. The current download has one non-cancelled record on September 12; the historical BTS table reports zero actual flights. We preserve and flag that discrepancy.</p>
 </section>
 <section class="panel"><div class="kicker">02 / COMPARE AIRLINES</div><h2>Did airlines follow the same path?</h2><p class="instruction">Each square is an airline-day; darker means a higher cancellation rate. Click a square to select its airline and day. The bar chart compares summed cancellations / summed records for the date window you choose.</p>
 <div class="legend"><b>Cancellation rate</b>{#each [['#eaf0e8','<2%'],['#c4d9cc','2–10%'],['#e6c386','10–30%'],['#da885e','30–70%'],['#a93e35','≥70%']] as [color,label]}<span><i style:background={color}></i>{label}</span>{/each}</div>
 <div class="wide"><svg viewBox="0 0 1000 280" role="img" aria-label="Five airlines daily September cancellation heatmap">
 {#each days as d}<text x={165+(d-1)*25+11} y="23" text-anchor="middle">{d}</text>{/each}
 {#each codes as c,i}<text x="151" y={57+i*40} text-anchor="end">{names[c]} ({c})</text>{#each days as d}{@const r=get(c,d)}<rect x={165+(d-1)*25} y={37+i*40} width="23" height="29" rx="2" fill={heat(rate(r))} stroke={selected===c&&day===d?'#173c4a':'none'} stroke-width="3" role="button" tabindex="0" aria-label={`${names[c]}, September ${d}, ${rate(r).toFixed(2)} percent cancelled`} onclick={()=>{selected=c;day=d}} onkeydown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();selected=c;day=d}}}><title>{names[c]} · September {d}: {rate(r).toFixed(2)}% cancelled</title></rect>{/each}{/each}<line x1="413" x2="413" y1="29" y2="239" stroke="#264d67" stroke-dasharray="4 4"/><text x="416" y="262" class="event">September 11</text>
 </svg></div>
 <div class="controls"><label>From <select value={from} onchange={e=>{from=Number(e.currentTarget.value);to=Math.max(from,to)}}>{#each days as d}<option value={d}>Sep {d}</option>{/each}</select></label><label>To <select value={to} onchange={e=>{to=Number(e.currentTarget.value);from=Math.min(from,to)}}>{#each days as d}<option value={d}>Sep {d}</option>{/each}</select></label><button onclick={()=>{from=11;to=17}}>Sep 11–17</button><button onclick={()=>{from=1;to=10}}>Before · Sep 1–10</button></div>
 <div class="comparison"><svg viewBox="0 0 620 275" role="img" aria-label="Airline cancellation rate in selected September window">
 {#each [0,25,50,75,100] as t}<line x1={145+t*3.7} x2={145+t*3.7} y1="30" y2="251" class="grid"/><text x={145+t*3.7} y="20" text-anchor="middle">{t}%</text>{/each}
 {#each stats as s,i}<g role="button" tabindex="0" aria-label={`Select ${names[s.code]}`} onclick={()=>selected=s.code} onkeydown={e=>{if(e.key==='Enter')selected=s.code}}><text x="133" y={61+i*43} text-anchor="end">{names[s.code]}</text><rect x="145" y={44+i*43} width={s.rate*3.7} height="24" fill={selected===s.code?'#264d67':'#bd6a52'} rx="2"/><text x="601" y={61+i*43} text-anchor="end">{s.rate.toFixed(1)}%</text><title>{fmt(s.cancelled)} cancellations / {fmt(s.flights)} records</title></g>{/each}
 </svg><div><h3>September {from}–{to}</h3><p>Same window, same percentage scale. Bars are ordered by cancellation rate, not company size.</p><p>Click a bar to follow that airline in both timelines. The date window changes this comparison; it does not crop the full September context above.</p><p><b>Different meanings of recovery.</b> Reopening, lower cancellation rates and restored flight volume are different outcomes.</p></div></div>
 </section>
 <section class="panel"><div class="kicker">03 / THE LONGER VIEW</div><div class="heading"><h2>Did recorded service return?</h2><span>{monthlyName}</span></div><p class="instruction">Drag the month cursor or choose a month below. The default index compares non-cancelled records with the same calendar month in 2000: 100% means equal counts. Cancelled flights are excluded from this service-volume index. This removes the direct comparison of different seasons, but is not formal seasonal adjustment.</p>
 <div class="controls"><label>Measure <select bind:value={monthlyMetric}><option value="index">Non-cancelled records / same month in 2000 (%)</option><option value="count">Non-cancelled records</option><option value="records">All records (includes cancellations)</option></select></label>{#if selected==='ALL'}<label><input type="checkbox" bind:checked={matched}/> Keep the same five airlines across years</label>{/if}<label>Month <select bind:value={monthIndex}>{#each months as m,i}<option value={i}>{date(m)}</option>{/each}</select></label></div>
 <div class="wide"><svg bind:this={monthlySvg} viewBox="0 0 1000 350" class="scrub-chart" role="group" aria-label="Complete monthly flight records from 2000 through 2003" onpointermove={move} onpointerup={finish} onpointercancel={cancel} onlostpointercapture={cancel}>
 <text x="72" y="28" class="axis-title">{monthlyMetric==='index'?'Non-cancelled records / same month in 2000 (%)':monthlyMetric==='count'?'Non-cancelled records (includes diversions)':'All records (includes cancellations)'}</text>
 {#each [0,.25,.5,.75,1] as f}<line x1="72" x2="928" y1={monthY(monthMax*f)} y2={monthY(monthMax*f)} class="grid"/><text x="59" y={monthY(monthMax*f)+4} text-anchor="end">{monthlyMetric==='index'?`${(monthMax*f).toFixed(0)}%`:fmt(monthMax*f)}</text>{/each}

 {#if monthlyMetric==='index'}<line x1="72" x2="928" y1={monthY(100)} y2={monthY(100)} stroke="#728781" stroke-dasharray="5 4"/>{/if}
 <line x1={X(20,48)} x2={X(20,48)} y1="49" y2="281" stroke="#b45940" stroke-dasharray="4 4"/><text x={X(20,48)-5} y="60" text-anchor="end" class="event">Sep 2001</text><path d={monthlyPath()} class="line" stroke="#264d67"/>
 {#each [0,12,20,30,36,47] as i}<text x={X(i,48)} y="309" text-anchor="middle">{date(months[i])}</text>{/each}
 <rect class="scrubber" data-testid="monthly-cursor" x="60" y="48" width="880" height="234" fill="transparent" role="slider" tabindex="0" aria-label="Inspect month" aria-valuemin="0" aria-valuemax="47" aria-valuenow={monthIndex} aria-valuetext={date(months[monthIndex])} onpointerdown={e=>begin(e,'monthly')} onkeydown={e=>key(e,'monthly')}/>
 <g pointer-events="none"><line x1={monthCursorX} x2={monthCursorX} y1="49" y2="281" stroke="#177b74" stroke-width="1.5"/><rect class="cursor-handle" x={monthCursorX-8} y="44" width="16" height="13" rx="3" fill="#fffefa" stroke="#177b74" stroke-width="2"/></g>
 </svg></div>
 <div class="readout" aria-live="polite"><strong>{monthlyName} · {date(months[monthIndex])}</strong>{#if currentMonth}<span>{fmt(currentMonth.flights-currentMonth.cancellations)} non-cancelled / {fmt(currentMonth.flights)} records · {index(currentMonth)?.toFixed(1)}% of 2000 same-month non-cancelled level</span><span>{rate(currentMonth).toFixed(2)}% cancelled · {currentMonth.avg_arrival_delay?.toFixed(1)??'N/A'} min mean arrival delay</span>{:else}<span>No data in the supplied monthly files. This is a gap, not zero flights.</span>{/if}</div>
 <p class="note"><b>A separate recovery question.</b> A fall in cancellations does not establish a return to the earlier service volume. The default index excludes cancellations but includes diversions; switch the measure to see all recorded flights. The default combined view keeps the same five airlines across years; unchecking the control shows changing national reporting coverage. Neither view alone establishes industry-wide recovery. Routes removed from schedules early may not appear as cancelled flights. Economic conditions and airline changes also affect these monthly trends. This plot cannot isolate their effects or measure passenger demand.</p>
 </section>
 <section class="methods"><h2>Data and limits</h2><div class="comparison"><div><h3>What is included</h3><p>September daily data come from the official BTS September 2001 ZIP, downloaded and aggregated locally. Official 2001 data and January–February 2002 data were added to the teammate's aggregates. This page has all 48 months from January 2000 through December 2003. </p><p>Company selection is fixed using 2000 record volume, before the event. This is not the modern five-company group. Reporting carriers are individual operators, not merged brand networks. The monthly combined view defaults to a fixed five-operator sample to avoid adding newly reporting carriers midway through the plot. This sample is not the entire industry. A combined mean arrival delay is unavailable because valid-delay counts are not retained in the earlier monthly files.</p></div><div><h3>What the charts establish</h3><p>They show the timing and magnitude of recorded disruption and subsequent service volumes. They do not assign every cancellation to the attack, nor demonstrate that later trends were caused solely by it. Monthly mean delays are never averaged into a period mean.</p><p>The current BTS download and the historical published table differ by one non-cancelled record on September 11 and 12. No correction was imposed. “Non-cancelled” includes diversions and should not be equated with a verified completed flight on that calendar day.</p></div></div><p class="sources"><a href="https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2001_9.zip">Official September 2001 raw ZIP</a> · <a href="https://www.bts.gov/archive/publications/transportation_statistics_annual_report/2003/appendix_b/table_059">Historical BTS daily table</a> · <a href="https://www.9-11commission.gov/report/911Report.pdf">9/11 Commission report</a> · <a href="https://www.bts.gov/data-spotlight/twenty-years-later-how-does-post-911-air-travel-compare-disruptions-covid-19">BTS longer-term context</a></p></section>
 <footer><a href={resolve('/covid')}>COVID</a> · <a href={resolve('/crowdstrike')}>CrowdStrike</a> · <a href={resolve('/financial-crisis')}>Financial crisis</a> · Local FP2 working draft</footer>
</main>

<style>
 :global(body){margin:0;background:#f5f3ed;color:#233d46;font-family:Arial,Helvetica,sans-serif}:global(*){box-sizing:border-box}main{max-width:1320px;margin:auto;padding:44px 42px 24px}.kicker{font-size:11px;letter-spacing:1.7px;font-weight:700;color:#65756f}h1{font:clamp(46px,6vw,76px)/1.04 Georgia,serif;letter-spacing:-1.8px;margin:23px 0}.intro{font-size:18px;line-height:1.65;max-width:850px}.scope{font-size:12px;line-height:1.8;color:#607371;max-width:970px}.finding{display:flex;gap:35px;align-items:center;padding:24px 0;border-block:1px solid #cbd4cb;margin:30px 0}.finding>div{flex-shrink:0}.finding strong{font:51px Georgia,serif;color:#ad4939;display:block}.finding span{display:block;font-size:12px;line-height:1.7;margin-top:8px}.finding p{font-size:13px;line-height:1.8;max-width:440px}.toolbar,.heading{display:flex;justify-content:space-between;align-items:center;gap:15px}.toolbar{margin:25px 0}.heading span{font-size:13px;color:#177b74}.panel{background:#fffefa;border:1px solid #d9e0d6;padding:25px;margin-bottom:23px}h2{font:29px/1.25 Georgia,serif;margin:11px 0}h3{font-size:14px}.instruction{font-size:13px;line-height:1.75;color:#5b6f70;margin:12px 0 20px}.wide{overflow-x:auto}.wide svg{min-width:760px}svg{display:block;width:100%}svg text{font:12px Arial,sans-serif;fill:#586f70}.event{fill:#99513b;font-size:11px}.axis-title{font-weight:700;fill:#233d46}.grid{stroke:#e1e7de}.line{fill:none;stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round}.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:15px 0}label{font-size:12px;display:flex;gap:8px;align-items:center}select,button{font:inherit;font-size:12px;padding:9px 11px;border:1px solid #bac9c1;border-radius:3px;background:#fffefa;color:#233d46}button{cursor:pointer}button:hover{background:#e5eee7}button:focus-visible,select:focus-visible{outline:2px solid #c17b3f;outline-offset:2px}.readout{display:flex;gap:12px 22px;flex-wrap:wrap;background:#edf2eb;padding:15px;font-size:12px;line-height:1.6}.note{font-size:12px;line-height:1.8;color:#607371;border-top:1px solid #dfe5da;padding-top:15px;margin:19px 0 0}.legend{display:flex;flex-wrap:wrap;gap:17px;font-size:12px;align-items:center;margin:18px 0}.legend b{font-weight:400}.legend span{display:flex;gap:6px;align-items:center}.legend i{display:block;width:18px;height:12px}.comparison{display:grid;grid-template-columns:1.3fr 1fr;gap:30px;align-items:center}.comparison p{font-size:12px;color:#607371;line-height:1.8}svg [role=button]{cursor:pointer}svg [role=button]:focus-visible{outline:2px solid #264d67}.scrub-chart{user-select:none;touch-action:pan-y}.scrubber{cursor:ew-resize;touch-action:none;outline:none}.scrubber:focus{outline:none}.scrub-chart:has(.scrubber:focus-visible) .cursor-handle{stroke:#c17b3f;stroke-width:3}.methods{padding:15px 0}.methods .comparison{align-items:start}.sources{font-size:12px;line-height:1.9;border-top:1px solid #cbd4cb;padding-top:15px}a{color:#177b74}footer{font-size:12px;color:#73857e;border-top:1px solid #cbd4cb;padding:18px 0}@media(max-width:850px){.comparison{grid-template-columns:1fr;gap:10px}.finding{flex-wrap:wrap}.finding p{max-width:none}.heading{align-items:flex-start}.heading span{margin-top:14px}}@media(max-width:550px){main{padding:26px 16px}h1{font-size:47px}.intro{font-size:16px}.panel{padding:20px 13px}.finding{gap:23px}.finding strong{font-size:41px}.finding span{font-size:11px}.toolbar{align-items:flex-start}.toolbar label{flex-wrap:wrap}h2{font-size:25px}.heading{display:block}.heading span{display:block;margin:0 0 10px}}
</style>
