<script lang="ts">
 import type {Snippet} from 'svelte';
 let {endOfCharts}:{endOfCharts?:Snippet}=$props();
 import { untrack } from 'svelte';
 import monthlySource from '../../../data-preprocess/processed_data/monthly_stats.json';
 import airlineSource from '../../../data-preprocess/processed_data/airline_stats.json';
 type Row = {YearMonth:string; flights:number; cancellations:number; diversions:number; avg_arrival_delay:number|null; Reporting_Airline?:string};
 const months = (monthlySource as Row[]).filter(d=>d.YearMonth>='2019-01' && d.YearMonth<='2021-12');
 const airlines = (airlineSource as Row[]).filter(d=>d.YearMonth>='2019-01' && d.YearMonth<='2021-12');
 const names:Record<string,string> = {'9E':'Endeavor Air',AA:'American',AS:'Alaska',B6:'JetBlue',DL:'Delta',EV:'ExpressJet',F9:'Frontier',G4:'Allegiant',HA:'Hawaiian',MQ:'Envoy',NK:'Spirit',OH:'PSA',OO:'SkyWest',UA:'United',WN:'Southwest',YV:'Mesa',YX:'Republic'};
 const totals = new Map<string,number>();
 for(const d of airlines.filter(d=>d.YearMonth.startsWith('2019'))) totals.set(d.Reporting_Airline!, (totals.get(d.Reporting_Airline!)??0)+d.flights);
 const codes = [...totals.keys()].sort((a,b)=>totals.get(b)!-totals.get(a)!);
 const topCodes = codes.slice(0,5);
 let start = $state(14), end = $state(16), selected = $state('ALL'), focus = $state('2020-04');
 let hover = $state<{row:Row;label:string}|null>(null);
 type DragMode = 'move' | 'left' | 'right' | 'new';
 let drag = $state<{mode:DragMode; anchor:number; lo:number; hi:number; pointerId:number}|null>(null);
 let previewLo = $state<number|null>(null), previewHi = $state<number|null>(null);
 let rangeSvg:SVGSVGElement;
 const W=1000, LEFT=70, RIGHT=970;
 const colors={volume:'#264d67',cancel:'#c84e3a',delay:'#177f79'};
 const x=(i:number)=>LEFT+i*(RIGHT-LEFT)/35;
 const rate=(d:Row)=>100*d.cancellations/d.flights;
 const date=(s:string)=>new Date(s+'-02T12:00:00').toLocaleDateString('en-US',{month:'short',year:'numeric'});
 const fmt=(n:number)=>new Intl.NumberFormat('en-US').format(Math.round(n));
 const base=(d:Row)=>d.Reporting_Airline ? airlines.find(b=>b.Reporting_Airline===d.Reporting_Airline && b.YearMonth==='2019-'+d.YearMonth.slice(5)) : months.find(b=>b.YearMonth==='2019-'+d.YearMonth.slice(5));
 const volumeIndex=(d:Row)=>{const b=base(d);return b&&b.flights?100*d.flights/b.flights:null};
 const inRange=(d:Row)=>d.YearMonth>=months[start].YearMonth && d.YearMonth<=months[end].YearMonth;
 const series=$derived(selected==='ALL'?months:airlines.filter(d=>d.Reporting_Airline===selected));
 const focusRow=$derived(series.find(d=>d.YearMonth===focus));
 const rangeRows=$derived(series.filter(inRange));
 const sumFlights=$derived(rangeRows.reduce((s,d)=>s+d.flights,0));
 const sumCancelled=$derived(rangeRows.reduce((s,d)=>s+d.cancellations,0));
 const comparison=$derived(topCodes.map(code=>{
   const rows=airlines.filter(d=>d.Reporting_Airline===code && inRange(d));
   const flights=rows.reduce((s,d)=>s+d.flights,0), cancelled=rows.reduce((s,d)=>s+d.cancellations,0);
   const refs=airlines.filter(d=>d.Reporting_Airline===code && d.YearMonth.startsWith('2019') && new Set(rows.map(r=>r.YearMonth.slice(5))).has(d.YearMonth.slice(5)));
   const bf=refs.reduce((s,d)=>s+d.flights,0),bc=refs.reduce((s,d)=>s+d.cancellations,0);
   return {code,flights,value:flights?100*cancelled/flights:0,baseline:bf?100*bc/bf:0};
 }).filter(d=>d.flights>0).sort((a,b)=>b.value-a.value));
 const points=$derived(airlines.filter(d=>inRange(d)&&topCodes.includes(d.Reporting_Airline!)&&volumeIndex(d)!==null));
 const maxRate=$derived(Math.max(10,...comparison.map(d=>d.value))*1.1);
 const scatterMaxX=$derived(Math.max(120,...points.map(d=>volumeIndex(d)??0))*1.05);
 const scatterMaxY=$derived(Math.max(10,...points.map(rate))*1.12);
 const sx=(n:number)=>65+n/scatterMaxX*460;
 const sy=(n:number)=>315-n/scatterMaxY*275;
 function delayColor(n:number|null){if(n===null)return '#8a9496';return n<0?'#218b84':n<10?'#a5b9a6':n<20?'#d49b5a':'#b54436'}
 function path(rows:Row[],value:(d:Row)=>number|null,y:(n:number)=>number){let p='',gap=true;for(const d of months){const r=rows.find(r=>r.YearMonth===d.YearMonth);const v=r?value(r):null;if(v===null){gap=true;continue}p+=`${gap?'M':'L'}${x(months.indexOf(d))},${y(v)} `;gap=false}return p}
 const volY=(n:number)=>159-n/850000*108;
 const canY=(n:number)=>336-n/60*112;
 const delY=(n:number)=>503-(n+20)/60*112;
 function preset(a:number,b:number){start=a;end=b;focus=months[Math.floor((a+b)/2)].YearMonth}
 function reset(){selected='ALL';preset(14,16)}
 const brushX=(boundary:number)=>LEFT+boundary*(RIGHT-LEFT)/36;
 const brushLo=$derived(previewLo??start), brushHi=$derived(previewHi??end+1);
 const selectedLeft=$derived(Math.max(LEFT,x(brushLo-0.5)));
 const selectedRight=$derived(Math.min(RIGHT,x(brushHi-0.5)));
 $effect(()=>{
   const first=months[start].YearMonth,last=months[end].YearMonth;
   untrack(()=>{if(focus<first)focus=first;else if(focus>last)focus=last;});
 });
 const clamp=(n:number,lo:number,hi:number)=>Math.max(lo,Math.min(hi,n));
 // Use the SVG transform, including any viewBox letterboxing, rather than CSS width.
 function boundaryAt(e:PointerEvent){
   const matrix=rangeSvg.getScreenCTM();
   if(!matrix)return 0;
   const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(matrix.inverse());
   return clamp((p.x-LEFT)/(RIGHT-LEFT)*36,0,36);
 }
 function applyRange(lo:number,hi:number){
   start=clamp(Math.round(lo),0,35);
   end=clamp(Math.round(hi)-1,start,35);
 }
 function begin(e:PointerEvent,mode:DragMode){
   if(e.button!==0||!e.isPrimary)return;
   e.preventDefault();
   const anchor=boundaryAt(e);
   drag={mode,anchor,lo:start,hi:end+1,pointerId:e.pointerId};
   previewLo=start;previewHi=end+1;
   if(mode==='new'){
     previewLo=clamp(anchor,0,35);previewHi=previewLo+1;
     applyRange(previewLo,previewHi);
   }
   rangeSvg.setPointerCapture(e.pointerId);
 }
 function move(e:PointerEvent){
   if(!drag||e.pointerId!==drag.pointerId)return;
   const p=boundaryAt(e),d=drag;
   let lo=d.lo,hi=d.hi;
   if(d.mode==='move'){
     const delta=clamp(p-d.anchor,-d.lo,36-d.hi);
     lo=d.lo+delta;hi=d.hi+delta;
   }else if(d.mode==='left')lo=clamp(p,0,d.hi-1);
   else if(d.mode==='right')hi=clamp(p,d.lo+1,36);
   else{
     lo=Math.min(d.anchor,p);hi=Math.max(d.anchor,p);
     if(hi-lo<1){lo=clamp(lo,0,35);hi=lo+1;}
   }
   previewLo=lo;previewHi=hi;
   // Charts update only at month boundaries; the selector follows every pointer move.
   applyRange(lo,hi);
 }
 function finish(e:PointerEvent){
   if(!drag||drag.pointerId!==e.pointerId)return;
   move(e);
   drag=null;previewLo=null;previewHi=null;
   if(rangeSvg.hasPointerCapture(e.pointerId))rangeSvg.releasePointerCapture(e.pointerId);
 }
 function cancelDrag(){drag=null;previewLo=null;previewHi=null;}
 function brushKey(e:KeyboardEvent,mode:'move'|'left'|'right'){
   if(e.key!=='ArrowLeft'&&e.key!=='ArrowRight')return;
   e.preventDefault();
   const delta=e.key==='ArrowLeft'?-1:1;
   if(mode==='left')start=clamp(start+delta,0,end);
   else if(mode==='right')end=clamp(end+delta,start,35);
   else {const step=clamp(delta,-start,35-end);start+=step;end+=step;}
 }
 const ticks=[0,6,12,18,24,30,35];
</script>



<main>
 <header><div class="eyebrow">FLIGHT RELIABILITY / 2019–2021</div><div class="draft">FP2 · Local working draft</div>
 <h1>Earlier arrivals.<br />A bigger disruption.</h1>
 <p class="intro">During the COVID-19 disruption, flights with recorded arrivals could arrive earlier while many other flights were cancelled. Explore why one metric cannot tell the whole story.</p>
 </header>
 <section class="opening" aria-label="Initial observation">
 <div><span class="number">41.5<span>%</span></span><p>of recorded flights cancelled<br /><strong>April 2020</strong></p></div>
 <div><span class="number teal">−13.6<span> min</span></span><p>average arrival delay among<br />flights with valid delay records</p></div>
 <p class="opening-note">These describe different populations. Cancelled flights generally have no arrival delay value. Negative delay means an early arrival, not a negative disruption.</p>
 </section>
 <div class="toolbar"><label>Reporting airline <select bind:value={selected}><option value="ALL">All reporting airlines</option>{#each topCodes as code}<option value={code}>{names[code]??code} ({code})</option>{/each}</select></label><button onclick={reset}>Reset exploration</button></div>
 <section class="panel timeline">
 <div class="section-head"><div><div class="eyebrow">01 / SEE THE WHOLE PICTURE</div><h2>Monthly Flights, Cancellations and Delay</h2></div><span class="selection">{selected==='ALL'?'All reporting airlines':`${names[selected]} (${selected})`}</span></div>
 <p class="instruction">The three charts show recorded flight counts, cancellation rates and mean arrival delay for the selected airline or national total. Counts include cancelled flights; delay uses only valid arrival-delay records. The peach band marks March–May 2020; teal dashed lines mark your selected range.</p><p class="chart-help"><strong>Try it:</strong> Move or resize the green range below, or drag on the gray track to choose a new one. Selected months stay vivid and other months fade; the two comparison charts update together. Click a month for exact values.</p>
 <div class="legend"><span><i style:background={colors.volume}></i>Records including cancellations</span><span><i style:background={colors.cancel}></i>Cancellation rate</span><span><i style:background={colors.delay}></i>Mean arrival delay</span><span><i class="event-key"></i>March–May 2020 context window</span></div>
 <div class="chart-scroll"><svg class="timeline-svg" viewBox="0 0 1000 575" role="img" aria-label="Aligned monthly flight volume, cancellation rate and average arrival delay charts">
 <defs><clipPath id="selected-months-clip"><rect x={selectedLeft} y="48" width={Math.max(0,selectedRight-selectedLeft)} height="462"/></clipPath></defs>
 <rect x={x(14)-12} y="33" width={x(16)-x(14)+24} height="477" fill="#f8e7da" />
 <text x={x(14)-8} y="20" class="event-label">COVID-19 disruption · context window</text>
 <text x="70" y="45" class="axis-title">Flight records (includes cancelled flights)</text>
 {#each [0,400000,800000] as t}<line x1={LEFT} x2={RIGHT} y1={volY(t)} y2={volY(t)} class="grid"/><text x="58" y={volY(t)+4} text-anchor="end">{t/1000}k</text>{/each}
 <path d={path(series,d=>d.flights,volY)} stroke={colors.volume} class="series" opacity=".2" />
 <path d={path(series,d=>d.flights,volY)} stroke={colors.volume} class="series" clip-path="url(#selected-months-clip)" />
 <text x="70" y="215" class="axis-title">Cancelled / recorded flights (%)</text>
 {#each [0,20,40,60] as t}<line x1={LEFT} x2={RIGHT} y1={canY(t)} y2={canY(t)} class="grid"/><text x="58" y={canY(t)+4} text-anchor="end">{t}%</text>{/each}
 <path d={path(series,rate,canY)} stroke={colors.cancel} class="series" opacity=".2" />
 <path d={path(series,rate,canY)} stroke={colors.cancel} class="series" clip-path="url(#selected-months-clip)" />
 <text x="70" y="382" class="axis-title">Average arrival delay (minutes; valid records only)</text>
 {#each [-20,0,20,40] as t}<line x1={LEFT} x2={RIGHT} y1={delY(t)} y2={delY(t)} class:zero={t===0} class="grid"/><text x="58" y={delY(t)+4} text-anchor="end">{t}</text>{/each}
 <path d={path(series,d=>d.avg_arrival_delay,delY)} stroke={colors.delay} class="series" opacity=".2" />
 <path d={path(series,d=>d.avg_arrival_delay,delY)} stroke={colors.delay} class="series" clip-path="url(#selected-months-clip)" />
 {#each ticks as i}<text x={x(i)} y="535" text-anchor="middle">{date(months[i].YearMonth)}</text>{/each}
 {#each series as d}<g role="button" tabindex="0" aria-label={`Inspect ${date(d.YearMonth)}`} onclick={()=>focus=d.YearMonth} onkeydown={e=>{if(e.key==='Enter')focus=d.YearMonth}}><rect x={x(months.findIndex(m=>m.YearMonth===d.YearMonth))-12} y="48" width="24" height="462" fill="transparent"/><circle cx={x(months.findIndex(m=>m.YearMonth===d.YearMonth))} cy={canY(rate(d))} r={focus===d.YearMonth?5:2.5} fill={colors.cancel} opacity={inRange(d)?1:.2}/></g>{/each}
 <g pointer-events="none" aria-label="Selected range boundaries"><line x1={selectedLeft} x2={selectedLeft} y1="48" y2="510" stroke="#177f79" stroke-width="1.5" stroke-dasharray="6 4"/><line x1={selectedRight} x2={selectedRight} y1="48" y2="510" stroke="#177f79" stroke-width="1.5" stroke-dasharray="6 4"/><text x="70" y="562" class="selected-caption">Selected range: {date(months[start].YearMonth)} – {date(months[end].YearMonth)} · Outside range faded</text></g>
 <line x1={x(months.findIndex(d=>d.YearMonth===focus))} x2={x(months.findIndex(d=>d.YearMonth===focus))} y1="48" y2="510" stroke="#283c43" stroke-dasharray="3 4" opacity=".5"/>
 </svg></div>
 <p class="brush-help">Drag the green area to move the range. Drag either handle to resize. Drag on the gray track to select a new range. Release to snap to whole months.</p>
 <svg bind:this={rangeSvg} class="brush" class:dragging={drag!==null} viewBox="0 0 1000 58" preserveAspectRatio="none" onpointermove={move} onpointerup={finish} onpointercancel={cancelDrag} onlostpointercapture={cancelDrag} role="group" aria-label="Interactive month range selector">
   <rect class="brush-track" data-testid="brush-track" x="70" y="8" width="900" height="40" rx="4" fill="#e9edeb" onpointerdown={e=>begin(e,'new')} role="presentation"/>
   {#each [0,12,24,36] as b}<line x1={brushX(b)} x2={brushX(b)} y1="9" y2="47" stroke="#c9d2cd" pointer-events="none"/>{/each}
   <rect class="brush-selection" data-testid="brush-selection" x={brushX(brushLo)} y="8" width={brushX(brushHi)-brushX(brushLo)} height="40" rx="3" fill="#c9ded9" stroke="#177f79" onpointerdown={e=>begin(e,'move')} role="slider" tabindex="0" aria-label="Move selected month range" aria-valuemin="0" aria-valuemax="35" aria-valuenow={start} aria-valuetext={`${date(months[start].YearMonth)} through ${date(months[end].YearMonth)}`} onkeydown={e=>brushKey(e,'move')}/>
   <text x="520" y="33" text-anchor="middle" pointer-events="none">{date(months[start].YearMonth)} – {date(months[end].YearMonth)}</text>
   {#each ['left','right'] as side}<g class="brush-handle" data-testid={`brush-${side}`} role="slider" tabindex="0" aria-label={side==='left'?'Adjust start month':'Adjust end month'} aria-valuemin={side==='left'?0:start} aria-valuemax={side==='left'?end:35} aria-valuenow={side==='left'?start:end} aria-valuetext={date(months[side==='left'?start:end].YearMonth)} onpointerdown={e=>begin(e,side as 'left'|'right')} onkeydown={e=>brushKey(e,side as 'left'|'right')}>
     <rect x={brushX(side==='left'?brushLo:brushHi)-10} y="3" width="20" height="50" rx="4" fill="#fffefa" stroke="#177f79" stroke-width="2"/>
     <line x1={brushX(side==='left'?brushLo:brushHi)-2} x2={brushX(side==='left'?brushLo:brushHi)-2} y1="18" y2="38" stroke="#177f79" pointer-events="none"/>
     <line x1={brushX(side==='left'?brushLo:brushHi)+2} x2={brushX(side==='left'?brushLo:brushHi)+2} y1="18" y2="38" stroke="#177f79" pointer-events="none"/>
   </g>{/each}
 </svg>
 <div class="range-controls"><label>From <select value={start} onchange={e=>{start=Number(e.currentTarget.value);end=Math.max(end,start)}}>{#each months as d,i}<option value={i}>{date(d.YearMonth)}</option>{/each}</select></label><label>To <select value={end} onchange={e=>{end=Number(e.currentTarget.value);start=Math.min(start,end)}}>{#each months as d,i}<option value={i}>{date(d.YearMonth)}</option>{/each}</select></label><button onclick={()=>preset(14,16)}>Mar–May 2020</button><button onclick={()=>preset(12,23)}>All 2020</button><button onclick={()=>preset(0,35)}>Full period</button></div>
 {#if focusRow}<div class="readout"><strong>{date(focus)}</strong><span>{fmt(focusRow.flights)} records</span><span>{rate(focusRow).toFixed(2)}% cancelled</span><span>{focusRow.avg_arrival_delay?.toFixed(2)??'N/A'} min mean arrival delay</span></div>{/if}
 <p class="interpretation"><strong>Read these together.</strong> The cancellation spike and falling arrival delay occur together in spring 2020. Delay describes flights with a valid arrival record; it does not measure the experience of cancelled journeys. This comparison shows an association, not an isolated causal effect of COVID-19.</p>
 </section>
 <div class="range-summary"><strong>Selected: {date(months[start].YearMonth)} – {date(months[end].YearMonth)}</strong><span>{fmt(sumFlights)} records · {sumFlights?(100*sumCancelled/sumFlights).toFixed(2):'0'}% cancelled · {selected==='ALL'?'all airlines':selected}</span></div>
 <div class="two-views">
 <section class="panel"><div class="eyebrow">02 / COMPARE AIRLINES</div><h2>Cancellation Rates by Airline</h2><p class="instruction">Each bar shows the percentage of recorded flights cancelled by an airline during your selected period. Hollow diamonds show its 2019 rate for the same calendar months. Rates use total cancellations divided by total records, so longer bars mean a higher cancellation rate, not a larger airline.</p><p class="chart-help"><strong>Try it:</strong> Click a bar to follow that airline in the timeline and scatterplot. Click it again to return to all airlines.</p>
 <p class="check">Five largest reporting airlines by 2019 flight records. Bars are sorted by cancellation rate, not airline size.</p>
 <svg viewBox={`0 0 570 ${comparison.length*36+65}`} role="img" aria-label="Airline cancellation rates with 2019 reference markers">
 {#each [0,.25,.5,.75,1] as f}<line x1={145+f*330} x2={145+f*330} y1="22" y2={comparison.length*36+30} class="grid"/><text x={145+f*330} y="15" text-anchor="middle">{(maxRate*f).toFixed(0)}%</text>{/each}
 {#each comparison as d,i}<g role="button" tabindex="0" aria-label={`${names[d.code]} cancellation rate ${d.value.toFixed(2)} percent, 2019 reference ${d.baseline.toFixed(2)} percent`} onclick={()=>selected=selected===d.code?'ALL':d.code} onkeydown={e=>{if(e.key==='Enter')selected=selected===d.code?'ALL':d.code}} opacity={selected==='ALL'||selected===d.code?1:.28}><text x="133" y={49+i*36} text-anchor="end" class="airline-label">{names[d.code]??d.code} ({d.code})</text><rect x="145" y={35+i*36} width={d.value/maxRate*330} height="20" fill={selected===d.code?'#264d67':'#c84e3a'} rx="2"/><path d={`M${145+d.baseline/maxRate*330},${39+i*36} l6,6 l-6,6 l-6,-6 Z`} fill="white" stroke="#1d3a44" stroke-width="1.5"/><text x={Math.min(528,155+d.value/maxRate*330)} y={49+i*36}>{d.value.toFixed(1)}%</text><title>{names[d.code]}: {fmt(d.flights)} recorded flights in selected period</title></g>{/each}
 </svg></section>
 <section class="panel"><div class="eyebrow">03 / CONNECT THE MEASURES</div><h2>Flight Volume vs. Cancellation Rate</h2><p class="instruction">Each dot represents one airline in one selected month. Its horizontal position shows recorded flights relative to the same month in 2019: 100% means equal counts. Higher dots have higher cancellation rates; color shows mean arrival delay among valid records.</p><p class="chart-help"><strong>Try it:</strong> Hover over a dot, or focus it with the keyboard, for values. Click it to select its airline and month in the timeline.</p>
 <div class="color-legend"><span>Mean arrival delay (min)</span><i></i><span>&lt;0</span><span>0–10</span><span>10–20</span><span>≥20</span></div>
 <svg viewBox="0 0 570 380" role="img" aria-label="Airline month scatterplot, flight records relative to 2019 versus cancellation rate, colored by mean arrival delay">
 {#each [0,.25,.5,.75,1] as f}<line x1="65" x2="525" y1={sy(scatterMaxY*f)} y2={sy(scatterMaxY*f)} class="grid"/><text x="55" y={sy(scatterMaxY*f)+4} text-anchor="end">{(scatterMaxY*f).toFixed(0)}%</text><text x={sx(scatterMaxX*f)} y="336" text-anchor="middle">{(scatterMaxX*f).toFixed(0)}%</text>{/each}
 <line x1={sx(100)} x2={sx(100)} y1="40" y2="315" stroke="#839498" stroke-dasharray="4 4"/><text x={sx(100)-5} y="31" text-anchor="end">2019 same-month level</text>
 <text x="295" y="368" text-anchor="middle" class="axis-title">Recorded flights / same month in 2019 (%)</text><text transform="translate(17 180) rotate(-90)" text-anchor="middle" class="axis-title">Cancellation rate (%)</text>
 {#each points as d}<circle cx={sx(volumeIndex(d)!)} cy={sy(rate(d))} r={selected===d.Reporting_Airline?7:5} fill={delayColor(d.avg_arrival_delay)} fill-opacity={selected==='ALL'||selected===d.Reporting_Airline?.7:.12} stroke={selected===d.Reporting_Airline?'#173640':'white'} stroke-width={selected===d.Reporting_Airline?1.8:1} role="button" tabindex="0" aria-label={`${names[d.Reporting_Airline!]} ${date(d.YearMonth)}, ${rate(d).toFixed(2)} percent cancelled`} onmouseenter={()=>hover={row:d,label:names[d.Reporting_Airline!]??d.Reporting_Airline!}} onmouseleave={()=>hover=null} onfocus={()=>hover={row:d,label:names[d.Reporting_Airline!]??d.Reporting_Airline!}} onblur={()=>hover=null} onclick={()=>{selected=d.Reporting_Airline!;focus=d.YearMonth}} onkeydown={e=>{if(e.key==='Enter'){selected=d.Reporting_Airline!;focus=d.YearMonth}}}><title>{names[d.Reporting_Airline!]} · {date(d.YearMonth)} · {rate(d).toFixed(2)}% cancelled</title></circle>{/each}
 </svg>
 <div class="point-detail" aria-live="polite">{#if hover}<strong>{hover.label} · {date(hover.row.YearMonth)}</strong><span>{fmt(hover.row.flights)} records · {volumeIndex(hover.row)?.toFixed(1)}% of 2019 level</span><span>{rate(hover.row).toFixed(2)}% cancelled · {hover.row.avg_arrival_delay?.toFixed(2)??'N/A'} min mean arrival delay</span>{:else}<strong>Inspect an airline-month</strong><span>Hover a dot or use Tab to read its values.</span><span>The x-axis compares each airline with its own 2019 calendar month.</span>{/if}</div>
 </section></div>
 {@render endOfCharts?.()}
 <section class="methods" id="case-data-notes"><h2>What the numbers mean</h2><div class="method-columns"><div><h3>Scope and denominators</h3><p>U.S. domestic reporting-carrier records, January 2019–December 2021. Records include cancellations and diversions. Cancellation rate = cancellations / all records. An early schedule reduction may never appear as a cancelled record.</p><p>Mean arrival delay is shown only at the original monthly aggregation level. Valid-delay counts were not retained in the supplied JSON, so this page never averages monthly delay averages into a period average.</p></div><div><h3>Event context and limits</h3><p>The shaded March–May 2020 window is an exploratory context window, not an exact COVID start or end date. The pandemic, travel restrictions, demand shifts and schedule changes overlap. A before/after plot cannot separate their causal effects.</p><p>2019 provides a same-calendar-month reference, not a model of what would have happened without the pandemic. Airline reporting coverage and operating structures may change.</p></div></div><p class="sources">Data: teammate's BTS aggregates, repository snapshot 4c4ac58. <a href="https://github.com/wchastek/CSCI-5609-Final-Project/tree/main/data-preprocess" target="_blank" rel="noreferrer">Preprocessing and data</a> · <a href="https://www.bts.gov/data-spotlight/commercial-aviation-2020-downturn-airline-passengers-employment-profits-and-flights" target="_blank" rel="noreferrer">BTS pandemic context</a>. Historical-event dates are contextual annotations and are not treated as causal labels.</p></section>
 <footer>FP2 prototype · Time brush, linked airline selection and details on demand · Prepared for team review</footer>
</main>

<style>
 :global(body){margin:0;background:#f5f3ed;color:#233c45;font-family:Arial,Helvetica,sans-serif} :global(*){box-sizing:border-box}main{max-width:1320px;margin:auto;padding:48px 46px 24px}header{position:relative;max-width:1000px}.eyebrow{font-size:11px;font-weight:750;letter-spacing:1.8px;color:#68766f}.draft{position:absolute;right:0;top:0;color:#6b797c;font-size:12px}h1{font-family:Georgia,serif;font-size:clamp(48px,6vw,78px);line-height:1.02;letter-spacing:-2px;margin:24px 0 20px;font-weight:400} .intro{max-width:740px;font-size:18px;line-height:1.6;color:#5a6d70}.opening{display:flex;align-items:center;gap:55px;border-top:1px solid #cbd1c9;border-bottom:1px solid #cbd1c9;margin:34px 0;padding:26px 0}.opening>div{flex-shrink:0}.number{font-size:53px;color:#c84e3a;font-family:Georgia,serif}.number span{font-size:24px}.teal{color:#177f79}.opening p{font-size:13px;line-height:1.65;margin:8px 0}.opening .opening-note{font-size:14px;color:#657370;max-width:350px;margin-left:auto}.toolbar{display:flex;justify-content:space-between;align-items:center;margin:24px 0;gap:15px}label{font-size:13px}select,button{font:inherit;font-size:13px;padding:9px 12px;border:1px solid #bac7c4;border-radius:3px;background:#fffcf5;color:#233c45}select{margin-left:8px}button{cursor:pointer}button:hover{background:#e4ece7}button:focus-visible,select:focus-visible{outline:3px solid #d49b5a;outline-offset:3px}.panel{background:#fffefa;padding:27px 25px;border:1px solid #dce0d8}h2{font-family:Georgia,serif;font-size:29px;font-weight:400;line-height:1.25;margin:9px 0 12px}.section-head{display:flex;justify-content:space-between;gap:16px;align-items:center}.selection{font-size:13px;color:#177f79}.instruction{font-size:13px;color:#607174;line-height:1.6;max-width:920px;margin:6px 0 18px}.legend{display:flex;gap:20px;flex-wrap:wrap;font-size:11px;color:#596d70;margin-bottom:14px}.legend span{display:flex;align-items:center;gap:6px}.legend i{width:15px;height:3px;display:inline-block}.legend .event-key{height:12px;background:#f8e7da}svg{width:100%;display:block;overflow:visible}svg text{font-family:Arial,sans-serif;font-size:11px;fill:#607174}.axis-title{font-weight:bold;fill:#2c454d}.event-label{fill:#955435;font-size:11px}.grid{stroke:#e4e8e1;stroke-width:1}.grid.zero{stroke:#9aa9a7}.series{fill:none;stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round}svg g[role=button],svg circle[role=button]{cursor:pointer}svg g[role=button]:focus,svg circle[role=button]:focus{outline:2px solid #264d67}.brush{height:46px;touch-action:none;cursor:crosshair}.range-controls{display:flex;flex-wrap:wrap;align-items:center;gap:10px;padding:14px 0}.range-controls select{font-size:12px}.readout{display:flex;gap:20px;flex-wrap:wrap;font-size:12px;background:#f2f5f0;padding:13px;margin:5px 0}.readout strong{color:#233c45}.interpretation{font-size:12px;line-height:1.7;color:#607174;border-top:1px solid #e4e8e1;padding-top:14px;margin:18px 0 0}.interpretation strong{color:#233c45}.range-summary{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:28px 0 14px;font-size:13px}.range-summary span{color:#607174}.two-views{display:grid;grid-template-columns:1fr 1fr;gap:20px}.check{display:flex;align-items:center;gap:7px;font-size:12px;color:#607174;margin:12px 0 22px}.airline-label{font-size:11px;fill:#233c45}.color-legend{display:flex;gap:9px;align-items:center;flex-wrap:wrap;font-size:10px;color:#607174;margin:16px 0 25px}.color-legend i{display:none}.color-legend span:nth-of-type(2){border-bottom:5px solid #218b84}.color-legend span:nth-of-type(3){border-bottom:5px solid #a5b9a6}.color-legend span:nth-of-type(4){border-bottom:5px solid #d49b5a}.color-legend span:nth-of-type(5){border-bottom:5px solid #b54436}.point-detail{min-height:88px;background:#f2f5f0;padding:13px;display:flex;flex-direction:column;gap:7px;font-size:12px}.point-detail span{color:#607174}.methods{padding:30px 0 15px;margin-top:20px}.methods h2{font-size:26px}.method-columns{display:grid;grid-template-columns:1fr 1fr;gap:38px}.methods h3{font-size:13px;margin:12px 0}.methods p{font-size:12px;line-height:1.8;color:#607174}.sources{border-top:1px solid #cbd1c9;padding-top:17px}a{color:#177f79}footer{font-size:11px;color:#788582;padding-top:14px;border-top:1px solid #cbd1c9}@media(max-width:760px){main{padding:28px 18px}.draft{position:static;margin-top:12px}h1{font-size:52px}.intro{font-size:16px}.opening{gap:25px;flex-wrap:wrap}.opening .opening-note{margin:0;max-width:none}.number{font-size:43px}.two-views,.method-columns{grid-template-columns:1fr}.panel{padding:20px 14px}.section-head{display:block}.selection{display:block;margin:10px 0}.toolbar{align-items:flex-start}.toolbar label{display:flex;flex-direction:column;gap:8px}.toolbar select{margin:0;max-width:230px}.chart-scroll{overflow-x:auto}.timeline-svg{min-width:700px}.readout{gap:10px}.range-controls{gap:8px}.range-controls select{margin-left:3px}h2{font-size:25px}}
 svg text{font-size:13px}.airline-label{font-size:14px}.event-label{font-size:12px}.timeline-svg text{font-size:12px}.timeline-svg .axis-title{font-size:13px}
 @media(min-width:761px) and (max-width:1100px){.two-views{grid-template-columns:1fr}.two-views svg{max-width:760px;margin-inline:auto}}
 .brush{height:58px;user-select:none;touch-action:none}.brush-help{font-size:12px;color:#607174;line-height:1.6;margin:10px 0 6px}.brush-track{cursor:crosshair}.brush-selection{cursor:grab}.brush.dragging .brush-selection{cursor:grabbing}.brush-handle{cursor:ew-resize}.brush-selection:focus-visible,.brush-handle:focus-visible{outline:2px solid #264d67;outline-offset:3px}.brush text{font-size:12px;fill:#45605e;user-select:none}
 .timeline-svg .selected-caption{fill:#177f79;font-size:12px;font-weight:bold}
</style>
