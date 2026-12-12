<script lang="ts">
 import AirportCaseNav from "#lib/flight-events/AirportCaseNav.svelte";
 import {untrack} from 'svelte';
 import {resolve} from '$app/paths';
 import {geoAlbersUsa,geoPath} from 'd3-geo';
 import {feature} from 'topojson-client';
 import topology from '../../../data-preprocess/spatial_reference/states-10m.json';
 import cohort from '../../../data-preprocess/spatial_reference/fp1-airport-cohort.json';
 type DataRow={airport:string;airline:string;day:number;month:string;days:number;flights:number;cancelled:number;diverted:number;arrival_sum:number;arrival_count:number};
 type SpatialData={meta:{periods:string[];baseline_year:number;baseline_days:number;context:string[];raw_source:string;coordinate_source:string;geometry_source:string;validation:string};airports:{code:string;name:string;city:string;state:string;lon:number;lat:number}[];rows:DataRow[];all_airport_rows:DataRow[]};
 type Config={title:string;eyebrow:string;description:string;question:string;defaultMonth:number;eventStart:number;eventEnd:number;original:'/covid'|'/financial-crisis'};
 let {source,config}:{source:SpatialData;config:Config}=$props();
 type Row=typeof source.rows[number];
 type Airport=typeof source.airports[number];
 type Stats={flights:number;cancelled:number;arrival_sum:number;arrival_count:number};
 const names:Record<string,string>={ALL:'Five operators combined',DL:'Delta (DL)',WN:'Southwest (WN)',AA:'American (AA)',OO:'SkyWest (OO)',UA:'United (UA)'};
 const airportSet=new Set(cohort.codes);
 const airports=$derived(source.airports.filter(a=>airportSet.has(a.code)));
 const codes=['ALL','DL','WN','AA','OO','UA'];
 const projection=geoAlbersUsa().translate([450,245]).scale(1120);
 const path=geoPath(projection);
 // Map geometry contains no flight data. Alaska and Hawaii use geographic insets.
 const states=feature(topology as never,topology.objects.states as never) as unknown as {features:Parameters<typeof path>[0][]};
 const statePaths=states.features.map(s=>path(s)??'');
 let airline=$state('ALL'),day=$state(untrack(()=>config.defaultMonth)),airport=$state('ATL'),metric=$state('cancel');
 let hover=$state<string|null>(null),svg:SVGSVGElement,dragging=$state(false),cursor=$state<number|null>(null);
 const days=$derived(source.meta.periods.map((_,i)=>i+1));
 const count=$derived(days.length);
 function label(i:number){const ym=source.meta.periods[i-1];if(!ym)return '';return new Date(Number(ym.slice(0,4)),Number(ym.slice(5))-1,1).toLocaleDateString('en-US',{month:'short',year:'numeric'});}
 function monthDays(i:number){const ym=source.meta.periods[i-1];return new Date(Number(ym.slice(0,4)),Number(ym.slice(5)),0).getDate();}
 const baselineDays=$derived(source.meta.baseline_days);
 const baselineName=$derived(String(source.meta.baseline_year));
 const contextLabel=$derived(`${label(config.eventStart)}–${label(config.eventEnd)}`);
 function sum(rs:Row[]):Stats{return rs.reduce((s,r)=>({flights:s.flights+r.flights,cancelled:s.cancelled+r.cancelled,arrival_sum:s.arrival_sum+r.arrival_sum,arrival_count:s.arrival_count+r.arrival_count}),{flights:0,cancelled:0,arrival_sum:0,arrival_count:0});}
 function rate(s:Stats){return s.flights?s.cancelled/s.flights*100:null;}
 function delay(s:Stats){return s.arrival_count?s.arrival_sum/s.arrival_count:null;}
 const filtered=$derived(source.rows.filter(r=>airline==='ALL'||r.airline===airline));
 const base=$derived.by(()=>{const m=new Map<string,Stats>();for(const a of airports)m.set(a.code,sum(filtered.filter(r=>r.airport===a.code&&r.month.startsWith(baselineName+'-'))));return m;});
 const current=$derived.by(()=>{const m=new Map<string,Stats>();for(const a of airports)m.set(a.code,sum(filtered.filter(r=>r.airport===a.code&&r.day===day)));return m;});
 function value(a:string){const b=base.get(a)!,c=current.get(a)!;if(!b.flights||!c.flights)return null;if(metric==='cancel')return rate(c)!;if(metric==='volume')return (c.flights/monthDays(day)/(b.flights/baselineDays)-1)*100;return delay(c);}
 function eligible(a:string){return (base.get(a)?.flights??0)/baselineDays>=5&&(current.get(a)?.flights??0)/monthDays(day)>=5;}
 function mapValue(a:string,kind:string){const r=current.get(a)!;return kind==='cancel'?rate(r):delay(r);}
 function mapEligible(a:string,kind:string){return eligible(a)&&(kind==='cancel'||(current.get(a)?.arrival_count??0)>=5);}
 function mapColor(a:string,kind:string){const v=mapValue(a,kind);if(v===null||!mapEligible(a,kind))return '#aebaba';const t=Math.min(1,Math.abs(v)/(kind==='cancel'?60:180));return v>=0?`rgb(${Math.round(241-55*t)},${Math.round(232-164*t)},${Math.round(220-167*t)})`:`rgb(${Math.round(229-205*t)},${Math.round(239-110*t)},${Math.round(234-113*t)})`;}
 function radius(a:string){return Math.max(3,Math.sqrt((base.get(a)?.flights??0)/baselineDays)*.85);}
 function position(a:Airport){return a.lon!==null&&a.lat!==null?projection([a.lon,a.lat]):null;}
 const plotted=$derived(airports.filter(a=>position(a)).sort((a,b)=>radius(b.code)-radius(a.code)));
 function ringRadius(code:string){return radius(code)+4;}
 const unmapped=$derived(airports.filter(a=>!position(a)&&(base.get(a.code)?.flights??0)>0));
 const active=$derived(airports.find(a=>a.code===(hover??airport))!);
 const selected=$derived(airports.find(a=>a.code===airport)!);
 const c=$derived(current.get(active.code)!);const b=$derived(base.get(active.code)!);
 const ranking=$derived(airports.filter(a=>eligible(a.code)&&(metric!=='delay'||mapEligible(a.code,'delay'))&&value(a.code)!==null).sort((a,b)=>value(b.code)!-value(a.code)!).slice(0,10));
 const series=$derived(days.map(d=>({day:d,...sum(filtered.filter(r=>r.airport===airport&&r.day===d))})));
 const baseline=$derived(base.get(airport)!);
 const maxDelay=$derived(Math.max(60,...series.map(r=>delay(r)??0)));
 const minDelay=$derived(Math.min(-15,...series.map(r=>delay(r)??0)));
 const x=(d:number)=>65+(d-1)*720/(count-1);
 const yc=(v:number)=>190-v*1.35;
 const yd=(v:number)=>405-(v-minDelay)/(maxDelay-minDelay)*125;
 function line(kind:'cancel'|'delay'){let out='',gap=true;for(const r of series){const v=kind==='cancel'?rate(r):delay(r);if(v===null){gap=true;continue;}out+=(gap?'M':'L')+x(r.day)+','+(kind==='cancel'?yc(v):yd(v));gap=false;}return out;}
 function pointer(e:PointerEvent){const m=svg.getScreenCTM();if(!m)return;const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(m.inverse());cursor=Math.max(1,Math.min(count,(p.x-65)*(count-1)/720+1));day=Math.round(cursor);}
 function down(e:PointerEvent){if(e.button!==0)return;e.preventDefault();dragging=true;svg.setPointerCapture(e.pointerId);pointer(e);}
 function move(e:PointerEvent){if(dragging)pointer(e);}
 function up(e:PointerEvent){if(!dragging)return;pointer(e);dragging=false;cursor=null;if(svg.hasPointerCapture(e.pointerId))svg.releasePointerCapture(e.pointerId);}
 function key(e:KeyboardEvent){if(['ArrowLeft','ArrowRight','Home','End'].includes(e.key)){e.preventDefault();day=e.key==='Home'?1:e.key==='End'?count:Math.max(1,Math.min(count,day+(e.key==='ArrowRight'?1:-1)));}}
 const metricLabel=$derived(metric==='cancel'?'Cancellation rate':metric==='delay'?'Mean arrival delay':'Flight-record volume change');
 const unit=$derived(metric==='cancel'?'%':metric==='delay'?'min':'%');
 const fmt=(v:number|null,d=1)=>v===null?'N/A':v.toLocaleString('en-US',{maximumFractionDigits:d,minimumFractionDigits:d});
 const signed=(v:number|null)=>v===null?'N/A':(v>=0?'+':'')+fmt(v);
 const totals=$derived(sum(source.all_airport_rows.filter(r=>r.day===day&&(airline==='ALL'||r.airline===airline))));
 const cohortTotals=$derived(sum(filtered.filter(r=>r.day===day&&airportSet.has(r.airport))));
 const now=$derived(series[day-1]);
 const evidencePhase=$derived(day<config.eventStart?'Baseline':day<=config.eventEnd?'Impact window':'Recovery context');
 const cancellationDelta=$derived(rate(now)===null||rate(baseline)===null?null:rate(now)!-rate(baseline)!);
 const delayDelta=$derived(delay(now)===null||delay(baseline)===null?null:delay(now)!-delay(baseline)!);
 const volumeDelta=$derived(!baseline.flights?null:(now.flights/monthDays(day))/(baseline.flights/baselineDays)*100-100);
 const maxVolume=$derived(Math.max(1,...series.map(r=>r.flights)));
 const yv=(v:number)=>675-v/maxVolume*150;
 function volumeLine(){let result='',gap=true;for(const r of series){if(!r.flights){gap=true;continue;}result+=(gap?'M':'L')+x(r.day)+','+yv(r.flights);gap=false;}return result;}
</script>

<svelte:head><title>{config.title} — monthly airport glyphs</title><meta name="description" content="Explore monthly airport cancellation, delay and flight-volume patterns."/></svelte:head>
<main>
 <header><a href={resolve('/airport-glyphs')}>← Airport case studies</a><span>LOCAL MONTHLY RESEARCH DRAFT</span></header>
 <AirportCaseNav current={config.original==='/covid'?'/covid-spatial-glyph':'/financial-crisis-spatial-glyph'}/>
 <div class="intro"><div><p class="eyebrow">{config.eyebrow}</p><h1>{config.title}</h1><p class="lead">{config.description}</p></div><aside><strong>What this adds</strong><p>{config.question}</p><p>These are descriptive patterns, not isolated causal effects. National or airline-wide averages can hide differences between airports.</p></aside></div>
 <section class="controls" aria-label="Exploration controls">
  <label>Reporting airline<select bind:value={airline} aria-label="Reporting airline">{#each codes as code}<option value={code}>{names[code]}</option>{/each}</select></label>
  <label>Rank airports by<select bind:value={metric} aria-label="Rank airports by"><option value="cancel">Cancellation rate · actual monthly percent</option><option value="delay">Mean arrival delay · actual minutes</option><option value="volume">Records/day · change from reference year</option></select></label>
  <label>Inspect month<select bind:value={day} aria-label="Inspect month">{#each days as d}<option value={d}>{label(d)}</option>{/each}</select></label>
  <button onclick={()=>{airline='ALL';day=config.defaultMonth;airport='ATL';metric='cancel';hover=null;}}>Reset</button>
 </section>
 <div class="date-control"><button aria-label="Previous month" disabled={day===1} onclick={()=>day--}>←</button><input aria-label="Drag to inspect month" type="range" min="1" max={count} step="1" bind:value={day}/><button aria-label="Next month" disabled={day===count} onclick={()=>day++}>→</button><strong>{label(day)}</strong></div>
 <div class="presets"><span>Jump to:</span>{#each [1,config.eventStart,config.defaultMonth,config.eventEnd,count].filter((v,i,a)=>a.indexOf(v)===i).sort((a,b)=>a-b) as d}<button class:chosen={day===d} onclick={()=>day=d}>{label(d)}</button>{/each}</div>
 <p class="scope"><strong>All-airport summary · </strong><strong>{names[airline]}</strong> · {label(day)}: {totals.flights.toLocaleString()} records · {fmt(rate(totals))}% cancelled. This summary retains all departure airports for the selected operator(s); it is not the 40-airport map total. The combined option includes only these five operators, not the national total. Fixed comparison group: Southwest (WN), Delta (DL), American (AA), SkyWest (OO), United (UA), selected by 2019 record volume. It is not the historical top five for every year; reporting operators are not merged brand networks.</p>
 <p class="cohort-note"><strong>Map, airport selector and ranking: fixed FP1 list of 40 airports.</strong> Selected by full-year 2025 arrival + departure record volume, not the event-era top 40. All event-period airport values are calculated from the original BTS records. This sample does not represent all airports or support conclusions about smaller airports. <strong>{label(day)}, selected 40:</strong> {cohortTotals.flights.toLocaleString()} records · {fmt(rate(cohortTotals))}% cancelled.</p>
 <section class="panel">
  <div class="section-heading"><div><p class="eyebrow">01 / ONE AIRPORT, THREE VISUAL CHANNELS</p><h2>Cancellations around the edge. Delay at the center.</h2></div><span>{names[airline]} · {label(day)}</span></div>
  <p>The dark outer arc shows the percentage of recorded departures cancelled in the month, filling clockwise from the top. Inner-circle color shows mean arrival delay among valid records; negative delay means early arrival. Inner-circle area shows mean daily records during {baselineName}, fixed while you change dates.</p>
  <p class="map-story-link"><a href={resolve(`/?storyMonth=${source.meta.periods[day - 1]}#story-mode-chart`)}>Return to Story Mode at {label(day)} →</a></p><p class="help"><strong>Try it:</strong> Click an airport glyph to select its timeline. Hover or focus for exact values. Change the date or airline to update the map and readout together. Hover or focus an airport to highlight it and fade the others. Move away to restore all airports. Clicking only selects the timeline airport. Other cases: <a href={resolve('/airport-glyphs')}>airport glyph studies</a>.</p>
  <div class="glyph-key">
   <div><h3>Outer arc = monthly cancellation rate</h3><div class="ring-examples">{#each [0,25,50,100] as pct}<div><svg viewBox="0 0 48 48" width="48" height="48" role="img" aria-label={`${pct}% cancellation example`}><circle cx="24" cy="24" r="13" fill="#e9e4d5"/><circle cx="24" cy="24" r="18" fill="none" stroke="#d4dfdc" stroke-width="3"/><circle cx="24" cy="24" r="18" fill="none" stroke="#173e4c" stroke-width="3" stroke-dasharray={`${2*Math.PI*18*pct/100} ${2*Math.PI*18}`} transform="rotate(-90 24 24)"/></svg><span>{pct}%</span></div>{/each}</div></div>
   <div><h3>Inner color = mean arrival delay</h3><div class="color-ramp"></div><div class="ramp-labels"><span>−180 min or earlier</span><span>0</span><span>180+ min late</span></div><p class="small">Gray center: fewer than 5 valid arrival-delay records, fewer than 5 recorded departures/day this month, low reference traffic, or unavailable data. A full ring with a gray center can mean all flights were cancelled.</p></div>
   <div><h3>Inner area = reference-year traffic</h3><p class="small">More records per day → larger inner circle. Scale stays the same across dates and airlines; minimum visible radius 3 px. A dashed gray ring indicates insufficient cancellation-rate data, not 0% cancellation.</p></div>
  </div>
  <div class="glyph-map-scroll"><svg class="glyph-map" viewBox="0 0 900 510" role="group" aria-label="Airport glyph map: outer arcs show cancellation rate and inner colors show arrival delay">
   <rect width="900" height="510" fill="#edf3f2"/>
   {#each statePaths as d}<path {d} fill="#fcfcf8" stroke="#bdcecc" stroke-width=".7"/>{/each}
   {#each plotted as a}{@const p=position(a)!}{@const r=radius(a.code)}{@const outer=ringRadius(a.code)}{@const circumference=2*Math.PI*outer}{@const cancel=rate(current.get(a.code)!)}
    <g class="airport-glyph" class:dimmed={hover!==null&&a.code!==hover} class:highlighted={a.code===hover} data-airport={a.code} role="button" tabindex="0" aria-label={`${a.code}: ${a.city}. ${fmt(cancel)}% cancelled; ${fmt(delay(current.get(a.code)!))} minutes mean arrival delay. Select airport`} onclick={()=>{airport=a.code;hover=null;}} onkeydown={(e)=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();airport=a.code;hover=null;}}} onmouseenter={()=>hover=a.code} onmouseleave={()=>hover=null} onfocus={()=>hover=a.code} onblur={()=>hover=null}>
     <title>{a.code} · {a.city}: {fmt(cancel)}% cancelled · {fmt(delay(current.get(a.code)!))} min arrival delay · {fmt(base.get(a.code)!.flights/baselineDays)} reference-year records/day</title>
     <circle class="glyph-hit" cx={p[0]} cy={p[1]} r={outer+4} fill="transparent"/>
     {#if a.code===airport||a.code===hover}<circle class="selection-halo" cx={p[0]} cy={p[1]} r={outer+4} fill="none" stroke="#087e7a" stroke-width="1.6" stroke-dasharray={a.code===airport?'none':'2 2'}/>{/if}
     <circle class="delay-center" cx={p[0]} cy={p[1]} {r} fill={mapColor(a.code,'delay')} stroke="#7b9397" stroke-width=".6"/>
     <circle class="ring-track" cx={p[0]} cy={p[1]} r={outer} fill="none" stroke="#cad7d3" stroke-width="3" stroke-dasharray={eligible(a.code)?'none':'2 2'}/>
     {#if cancel!==null&&eligible(a.code)}<circle class="cancellation-arc" data-rate={cancel} cx={p[0]} cy={p[1]} r={outer} fill="none" stroke="#173e4c" stroke-width="3" stroke-linecap="butt" stroke-dasharray={`${circumference*cancel/100} ${circumference}`} transform={`rotate(-90 ${p[0]} ${p[1]})`}/>{/if}
    </g>
   {/each}
   {#each plotted.filter(a=>a.code===airport||a.code===hover) as a}{@const p=position(a)!}<text x={p[0]+ringRadius(a.code)+7} y={p[1]-5} class="airport-label">{a.code}</text>{/each}
   <text x="30" y="490" class="map-note">Fixed FP1 airport list · Hawaii shown as an inset</text>
  </svg></div>
  <p class="small">Cancellation rate uses all recorded departures; mean arrival delay uses valid arrival-delay records only. A low delay does not mean cancelled journeys experienced good service. Ring angle is a percentage, not the absolute number of cancellations. Color is fixed at −180 to +180 minutes, with values outside that range saturated.</p>
  <aside class="airport-card" aria-live="polite"><div><p class="eyebrow">{hover?'GLYPH PREVIEW':'SELECTED AIRPORT'}</p><h3>{active.code} · {active.city||active.name}</h3><p>{active.name}</p><p class="small">Timeline selection: {airport}. Reference-year records/day: {fmt(b.flights/baselineDays)}.</p></div><div class="measure-card"><span>Outer arc · cancellation rate</span><div class="big">{fmt(rate(c))}<small>%</small></div><p>{c.cancelled.toLocaleString()} cancelled / {c.flights.toLocaleString()} records<br/>{baselineName} reference: {fmt(rate(b))}%</p></div><div class="measure-card"><span>Inner color · mean arrival delay</span><div class="big delay-number">{fmt(delay(c))} <small>min</small></div><p>{c.arrival_count.toLocaleString()} valid arrival-delay records<br/>{baselineName} reference: {fmt(delay(b))} min</p></div></aside>
  {#if unmapped.length}<details><summary>{unmapped.length} airports outside the map projection — still included in totals</summary><div class="presets">{#each unmapped as a}<button onclick={()=>{airport=a.code;hover=null;}}>{a.code} · {a.city}</button>{/each}</div></details>{/if}
 </section>
 <section class="evidence-strip" aria-label="Baseline, impact and recovery context">
  <div><span class="eyebrow">CURRENT PHASE</span><strong>{evidencePhase}</strong><small>{label(day)} within {contextLabel}</small></div>
  <div><span>Cancellation change</span><strong>{signed(cancellationDelta)} pp</strong><small>Current versus {baselineName} reference</small></div>
  <div><span>Delay change</span><strong>{signed(delayDelta)} min</strong><small>Valid arrival-delay records only</small></div>
  <div><span>Volume change</span><strong>{signed(volumeDelta)}%</strong><small>Records/day versus reference</small></div>
 </section>
 <section class="panel">
  <div class="section-heading"><div><p class="eyebrow">02 / FOLLOW THE SAME AIRPORT THROUGH TIME</p><h2>{airport} · {selected.city||selected.name}</h2></div><label>Airport<select bind:value={airport} aria-label="Timeline airport">{#each airports as a}<option value={a.code}>{a.code} · {a.city||a.name}</option>{/each}</select></label></div>
  <p>The three aligned charts show cancellation rate, mean arrival delay among valid records, and recorded flight volume. Lower cancellation or delay does not by itself establish restored service volume. Cancelled flights generally have no arrival-delay value.</p><p class="help"><strong>Try it:</strong> Press and drag anywhere in the plot to inspect a month. Use Left/Right arrow keys when the plot is focused. The date control, map colors and readout stay synchronized.</p>
  <div class="chart-scroll"><svg bind:this={svg} class="timeline" viewBox="0 0 830 730" role="slider" aria-label="Linked monthly airport timeline cursor" aria-valuemin="1" aria-valuemax={count} aria-valuenow={day} aria-valuetext={label(day)} tabindex="0" onpointerdown={down} onpointermove={move} onpointerup={up} onpointercancel={()=>{dragging=false;cursor=null;}} onkeydown={key}>
   <rect x={x(config.eventStart)-720/(count-1)/2} y="42" width={(config.eventEnd-config.eventStart+1)*720/(count-1)} height="638" fill="#f4e4d4"/><text x={x(config.eventStart)} y="25" class="axis">Event context</text>
   <text x="65" y="48" class="axis-title">Cancelled / recorded departures (%)</text>
   {#each [0,25,50,75,100] as v}<line x1="65" x2="785" y1={yc(v)} y2={yc(v)} stroke="#dae2df"/><text x="53" y={yc(v)+4} text-anchor="end" class="axis">{v}%</text>{/each}
   {#if rate(baseline)!==null}<line x1="65" x2="785" y1={yc(rate(baseline)!)} y2={yc(rate(baseline)!)} stroke="#167e78" stroke-dasharray="6 4"/>{/if}
   <path d={line('cancel')} fill="none" stroke="#bd5038" stroke-width="2.8"/>
   {#each series.filter(r=>rate(r)!==null) as r}<circle cx={x(r.day)} cy={yc(rate(r)!)} r="2.5" fill="#bd5038"/>{/each}
   <text x="65" y="255" class="axis-title">Mean arrival delay (minutes; valid records only)</text>
   {#each [minDelay,0,maxDelay] as v}<line x1="65" x2="785" y1={yd(v)} y2={yd(v)} stroke="#dae2df"/><text x="53" y={yd(v)+4} text-anchor="end" class="axis">{Math.round(v)}</text>{/each}
   <path d={line('delay')} fill="none" stroke="#167e78" stroke-width="2.8"/>
   <text x="65" y="495" class="axis-title">Recorded departures (includes cancellations)</text>
   {#each [0,maxVolume/2,maxVolume] as v}<line x1="65" x2="785" y1={yv(v)} y2={yv(v)} stroke="#dae2df"/><text x="53" y={yv(v)+4} text-anchor="end" class="axis">{Math.round(v).toLocaleString()}</text>{/each}
   <path d={volumeLine()} fill="none" stroke="#305d78" stroke-width="2.8"/>
   {#each [1,Math.round(count/4),Math.round(count/2),Math.round(3*count/4),count] as d}<text x={x(d)} y="709" text-anchor="middle" class="axis">{label(d)}</text>{/each}
   <line x1={x(cursor??day)} x2={x(cursor??day)} y1="42" y2="680" stroke="#183f4b" stroke-width="1.5"/>
   <rect x={x(cursor??day)-8} y="34" width="16" height="14" rx="3" fill="white" stroke="#183f4b"/>
   {#if rate(now)!==null}<circle cx={x(day)} cy={yc(rate(now)!)} r="5" fill="#bd5038" stroke="white"/>{/if}
   {#if delay(now)!==null}<circle cx={x(day)} cy={yd(delay(now)!)} r="5" fill="#167e78" stroke="white"/>{/if}{#if now.flights>0}<circle cx={x(day)} cy={yv(now.flights)} r="5" fill="#305d78" stroke="white"/>{/if}
  </svg></div>
  <div class="readout" aria-live="polite">{#if now.flights===0}<span><strong>No records for this airport/operator/month.</strong> Cancellation rate and delay are unavailable; this is not evidence of zero disruption.</span>{/if}<strong>{airport} · {label(day)} · {names[airline]}</strong><span>{now.flights.toLocaleString()} records · {now.cancelled.toLocaleString()} cancelled · {fmt(rate(now))}% cancellation rate · {fmt(delay(now))} min mean arrival delay · {fmt(now.flights/monthDays(day))} records/day</span></div>
  <p class="small">Dashed teal line: pooled {baselineName} cancellation rate. This is a reference, not a recovery threshold. Peach band: {contextLabel} context window, not proof of event attribution. Timeline scales depend on the selected airport; cancellation scale stays 0–100%.</p>
 </section>
 <section class="panel"><p class="eyebrow">03 / CHECK THE AIRPORTS BEHIND THE COLORS</p><h2>FP1 airport comparison</h2><p>Top 10 eligible airports from the fixed FP1 list, sorted by {metricLabel.toLowerCase()} on {label(day)}. The ranking selector changes this table only; glyph encodings remain unchanged. This compares rates, mean delays or changes, not total affected passengers. Airports require at least 5 records/day this month and 5/day in the reference year; delay rankings also require 5 valid arrival-delay records this month.</p><div class="table-scroll"><table><thead><tr><th>Airport</th><th>Month's records</th><th>Cancelled</th><th>{metric==='cancel'?'Cancellation rate (%)':metric==='delay'?'Mean delay (min)':`Change (${unit})`}</th><th>Reference records/day</th></tr></thead><tbody>{#each ranking as a}<tr class:selected={airport===a.code}><td><button onclick={()=>{airport=a.code;hover=null;}}>{a.code} · {a.city}</button></td><td>{current.get(a.code)!.flights.toLocaleString()}</td><td>{fmt(rate(current.get(a.code)!))}%</td><td>{(metric==='cancel'?fmt(value(a.code)):signed(value(a.code)))}</td><td>{fmt(base.get(a.code)!.flights/baselineDays)}</td></tr>{/each}</tbody></table></div>{#if ranking.length===0}<p>No airports meet the sample criteria for this selection.</p>{/if}</section>
 <details class="panel"><summary>Data, comparison choices and limitations</summary><p>Airport sample: the exact 40-airport list used in FP1, selected by 2025 full-year arrivals + departures. This is a retrospective fixed sample, not an event-era ranking or a representative sample of small airports. Map, airport dropdown and ranking use this same list. The top all-airport summary intentionally retains all airports. Flight data: official BTS monthly reporting-carrier files, downloaded and aggregated locally. Each record is assigned once to its scheduled origin airport. The five reporting operators are WN, DL, AA, OO and UA; affiliates are not merged into brand networks. Missing records are not zero-delay flights.</p><p>Reference: pooled {baselineName} cancellation and delay statistics; circle size uses reference-year records per day. The volume-change ranking compares records/day with the reference-year daily average. This is not seasonally adjusted. Weekday mix, holidays, weather and schedule differences are not adjusted. A map hotspot is a descriptive pattern, not a statistical clustering test or causal estimate. A large circle means more baseline records, not more passengers or more airport capacity.</p><p>Arrival means use sums and valid counts, never averages of averages. Selecting a departure airport describes the arrival outcomes of flights scheduled to leave it; it does not describe all flights arriving at that airport. Non-cancelled counts include diversions.</p><p>Coordinates are current reference locations joined by IATA code; historic relocation is not analyzed. Airports outside the Albers USA projection remain in the dropdown, tables and totals. No raw individual-flight records are sent to the browser.</p><p>Validation: {source.meta.validation}. Missing operator-months remain gaps; counts and valid-delay sums/counts are retained for exact aggregation.</p><p><a href={source.meta.raw_source}>BTS flight source</a> · <a href={source.meta.coordinate_source}>Airport coordinate reference</a> · <a href={source.meta.geometry_source}>US state geometry</a> · <a href={resolve(config.original)}>Original event case</a></p></details>
 <footer>Local spatial-analysis draft · Existing four-event website preserved · No deployment</footer>
</main>

<style>
 :global(body){margin:0;background:#f5f3ed;color:#203f4b;font-family:Arial,sans-serif}main{max-width:1320px;margin:auto;padding:28px 36px 50px}header{display:flex;justify-content:space-between;font-size:12px;border-bottom:1px solid #d2dcd5;padding-bottom:20px}a{color:#117b7b}header span,.eyebrow{letter-spacing:1.6px;font-size:11px;font-weight:700;color:#527079}.intro{display:grid;grid-template-columns:2fr 1fr;gap:70px;margin:44px 0 28px}.intro aside{border-left:1px solid #cad8d1;padding:20px 0 0 30px;font-size:15px;line-height:1.7}h1{font-family:Georgia,serif;font-weight:400;font-size:52px;line-height:1.08;margin:16px 0 20px}.lead{font-size:18px;line-height:1.65;max-width:760px}.controls{display:flex;gap:18px;align-items:end;flex-wrap:wrap;background:#e8eee6;padding:20px}label{display:flex;flex-direction:column;gap:8px;font-size:13px}select,button{font:inherit;color:#203f4b;background:#fffef9;border:1px solid #b9cbc4;padding:11px 13px;border-radius:3px}button{cursor:pointer}button:hover,.chosen{background:#dcebe5}button:disabled{opacity:.4;cursor:default}select{max-width:100%}.date-control{display:flex;align-items:center;gap:18px;margin:24px 0 14px}.date-control input{flex:1;accent-color:#167e78;min-width:60px}.date-control strong{min-width:130px}.presets{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:12px}.scope{font-size:13px;line-height:1.6}.panel{margin-top:28px;padding:28px;background:#fffefb;border:1px solid #d5ddd3}.section-heading{display:flex;justify-content:space-between;align-items:center;gap:24px}.section-heading>span{font-size:13px;color:#167e78}h2{font-size:26px;font-weight:600;margin:8px 0 14px}p{line-height:1.6;font-size:15px}.help{font-size:13px;color:#526e75}.airport-label{font-size:15px;font-weight:700;paint-order:stroke;stroke:white;stroke-width:3px;fill:#173e4a}.map-note{font-size:11px;fill:#4e6d76}.map-story-link{margin:0 0 12px;font-size:13px}.map-story-link a{color:#147d79;font-weight:600}.airport-card{background:#eef3ed;padding:20px}.airport-card h3{font-size:22px;margin:12px 0}.airport-card p{font-size:12px}.big{font-family:Georgia,serif;font-size:40px;color:#a54430}.big small{font-size:20px}.cohort-note{background:#e7eee5;padding:16px;font-size:13px;line-height:1.7}.small{font-size:12px;color:#5b7278}.timeline{width:100%;min-width:620px;display:block;touch-action:none;cursor:ew-resize}.timeline:focus-visible{outline:2px solid #167e78;outline-offset:4px}.axis{font:11px Arial;fill:#55727b}.axis-title{font:bold 12px Arial;fill:#203f4b}.chart-scroll,.table-scroll{overflow-x:auto}.readout{display:flex;flex-direction:column;gap:9px;background:#eaf0e8;padding:18px;font-size:14px}table{width:100%;border-collapse:collapse;font-size:13px;text-align:left}th,td{padding:12px;border-bottom:1px solid #dde5df}th{font-size:12px}td button{padding:5px 8px;border:0;background:transparent;text-align:left}.selected{background:#e4eee7}summary{cursor:pointer;font-weight:600}footer{font-size:12px;color:#667b80;margin-top:28px}@media(max-width:900px){.intro{gap:25px}h1{font-size:40px}.evidence-strip{grid-template-columns:1fr 1fr}.airport-card{display:block}}@media(max-width:600px){main{padding:20px 14px}.intro{grid-template-columns:1fr;margin-top:25px}.intro aside{padding:0;border:0}h1{font-size:36px}.controls{padding:15px;gap:14px}.controls label{width:100%}.panel{padding:17px}.section-heading{align-items:start;flex-direction:column;gap:4px}header span{display:none}.date-control{gap:8px}.date-control strong{min-width:90px;font-size:12px}.date-control button{padding:8px}h2{font-size:23px}}

 .evidence-strip{display:grid;grid-template-columns:1.2fr repeat(3,1fr);gap:16px;margin-top:28px;padding:18px 20px;background:#e8eee6;border:1px solid #d5ddd3}.evidence-strip>div{display:grid;gap:5px}.evidence-strip span{font-size:12px;color:#526e75}.evidence-strip strong{font:22px Georgia,serif;font-weight:400}.evidence-strip small{font-size:11px;color:#627371;line-height:1.4} .airport-card{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:24px;margin-top:20px}.measure-card{border-left:1px solid #c9d8cf;padding-left:22px;font-size:13px}.measure-card .big{margin:12px 0}.delay-number{color:#126f70}
 @media(max-width:760px){.airport-card{grid-template-columns:1fr}.measure-card{border-left:0;border-top:1px solid #c9d8cf;padding:16px 0 0}}

 .glyph-map{display:block;width:100%;min-width:660px}.glyph-map-scroll{overflow-x:auto}.airport-glyph{cursor:pointer}.airport-glyph:focus{outline:none}.airport-glyph:focus-visible .ring-track{stroke:#087e7a;stroke-width:5}.airport-glyph circle:not(.glyph-hit){pointer-events:none}.airport-label{pointer-events:none}.glyph-key{display:grid;grid-template-columns:1fr 1.3fr 1fr;gap:28px;margin:24px 0;background:#f2f4ee;padding:20px}.glyph-key h3{font-size:14px;margin:0 0 14px}.ring-examples{display:flex;justify-content:space-between;gap:8px}.ring-examples>div{display:flex;flex-direction:column;align-items:center;font-size:12px;gap:5px}.color-ramp{height:15px;background:linear-gradient(to right,#188179,#e5efea 48%,#f1e8dc 50%,#ba4435)}.ramp-labels{display:flex;justify-content:space-between;font-size:10px;margin-top:8px}.glyph-key .small{font-size:11px;line-height:1.6}@media(max-width:850px){.glyph-key{grid-template-columns:1fr;gap:20px}.ring-examples{justify-content:start;gap:25px}}

 .airport-glyph{opacity:1;transition:opacity 220ms ease}.airport-glyph.dimmed{opacity:.28}.airport-glyph.highlighted{opacity:1}.delay-center{transition:fill 260ms ease,r 260ms ease}.cancellation-arc{transition:stroke-dasharray 260ms ease,r 260ms ease}.ring-track{transition:r 260ms ease,stroke 180ms ease}.selection-halo{animation:selection-appear 240ms ease-out}.airport-card .big{animation:readout-appear 220ms ease-out}
 @keyframes selection-appear{from{opacity:0;stroke-width:4}to{opacity:1;stroke-width:1.6}}
 @keyframes readout-appear{from{opacity:.3}to{opacity:1}}
 @media(prefers-reduced-motion:reduce){.airport-glyph,.delay-center,.cancellation-arc,.ring-track{transition:none}.selection-halo,.airport-card .big{animation:none}}
</style>
