<script lang="ts">
 import sep from '../../../data-preprocess/processed_data/september11_spatial.json';
 import fin from '../../../data-preprocess/processed_data/financial_crisis_spatial.json';
 import covid from '../../../data-preprocess/processed_data/covid_spatial.json';
 import july from '../../../data-preprocess/processed_data/crowdstrike_spatial.json';
 const events=[
  {name:'9/11',data:sep,n:30,start:10,key:12,base:10,ref:'Sep 1–10, 2001',code:'ORD',hint:'Watch every airport lose its delay reading on September 12.'},
  {name:'Financial crisis',data:fin,n:60,start:2006,key:37,base:12,ref:'2006',code:'PHX',hint:'Watch the cancellation scale. A shrinking schedule can still have few cancellations.'},
  {name:'COVID-19',data:covid,n:36,start:2019,key:16,base:12,ref:'2019',code:'LAX',hint:'In April 2020, look for airports with high cancellations and early arrivals.'},
  {name:'CrowdStrike',data:july,n:31,start:18,key:19,base:18,ref:'Jul 1–18, 2024',code:'ATL',hint:'Follow Atlanta from July 19 onward. How quickly do delays and cancellations fall?'}
 ];
 let event=$state(3),day=$state(19),carrier=$state('ALL'),pin=$state('ATL'),hover=$state(''),playing=$state(false),speed=$state(1);
 const e=$derived(events[event]), focus=$derived(hover||pin);
 const dates=$derived(Array.from({length:e.n},(_,i)=>i+1));
 function date(d:number){
  return e.start<100?(event===0?'Sep ':'Jul ')+d+', '+(event===0?2001:2024):new Date(e.start,d-1,1).toLocaleString('en-US',{month:'short',year:'numeric'});
 }
 const series=$derived.by(()=>{
  const rows=new Map(sep.airports.map(a=>[a.code,dates.map(()=>({n:0,c:0,s:0,v:0}))]));
  for(const r of e.data.rows){
   if(carrier!=='ALL'&&carrier!==r.airline)continue;
   const t=rows.get(r.airport)?.[r.day-1];if(!t)continue;
   t.n+=r.flights;t.c+=r.cancelled;t.v+=r.arrival_count;t.s+=r.arrival_sum;
  }
  return sep.airports.map(a=>{
   const values=rows.get(a.code)!;
   const volume=values.slice(0,e.base).reduce((s,r)=>s+r.n,0)/(e.start>100?365:e.base);
   return {...a,volume,points:values.map(t=>({...t,rate:t.n?100*t.c/t.n:null,delay:t.v>=5?t.s/t.v:null}))}
  }).sort((a,b)=>b.volume-a.volume)
 });
 const all=$derived(series.flatMap(a=>a.points));
 const top=$derived([5,10,20,40,60,80,100].find(t=>all.every(p=>(p.rate??0)<=t))??100);
 const left=$derived(Math.min(-20,...all.map(p=>Math.floor((p.delay??0)/20)*20)));
 const right=$derived(Math.max(40,...all.map(p=>Math.ceil((p.delay??0)/20)*20)));
 const x=(v:number)=>66+(v-left)*640/(right-left);
 const y=(v:number)=>338-300*v/top;
 const color=(v:number)=>v<0?'#61e2ce':v<30?'#ffc675':'#ff806e';
 const selected=$derived(series.find(a=>a.code===focus)!);
 const current=$derived(selected.points[day-1]);
 const shown=$derived(series.filter(a=>a.points[day-1].delay!==null));
 const missing=$derived(series.filter(a=>a.points[day-1].n&&a.points[day-1].delay===null));
 const history=$derived(selected.points.slice(Math.max(0,day-6),day));
 const pct=(n:number|null)=>n===null?'N/A':n.toFixed(1)+'%';
 function jump(d:number){playing=false;day=d;hover=''}
 function switchEvent(i:number){event=i;pin=events[i].code;jump(events[i].key)}
 $effect(()=>{
  if(!playing)return;
  const timer=setInterval(()=>{if(day<e.n)day++;if(day===e.n)playing=false},900/speed);
  return ()=>clearInterval(timer)
 });
</script>

<div class="deck">
 <header><div class="tabs">{#each events as item,i}<button class:on={event===i} onclick={()=>switchEvent(i)}>{item.name}</button>{/each}</div>
 <select aria-label="Reporting airline" bind:value={carrier} onchange={()=>jump(day)}><option value="ALL">Five operators combined</option>{#each [['DL','Delta'],['AA','American'],['UA','United'],['WN','Southwest'],['OO','SkyWest']] as a}<option value={a[0]}>{a[1]}</option>{/each}</select></header>
 <div class="stage">
 <div class="chart">
 <div class="key"><b>Cancellation rate ↑</b><span>● Early</span><span>● 0 to &lt;30 min</span><span>● 30+ min late</span></div>
 <svg viewBox="0 0 760 404" aria-label="Airport cancellations versus mean arrival delay">
 {#each [0,1,2,3,4,5] as i}
 <path d={'M60 '+y(i*top/5)+' H730'} stroke="#31505a"/><text x="49" y={y(i*top/5)+5} text-anchor="end">{i*top/5}%</text>
 {/each}
 <path d={'M'+x(0)+' 22 V351'} stroke="#88bfb9" stroke-dasharray="4 5"/>
 {#each Array.from({length:6},(_,i)=>left+i*(right-left)/5) as v}
 <path d={'M'+x(v)+' 22 V351'} stroke={v===0?'#88bfb9':'#31505a'} stroke-dasharray="4 5"/><text x={x(v)} y="372" text-anchor="middle">{v}</text>
 {/each}
 <text x="400" y="399" text-anchor="middle">Mean arrival delay (minutes) →</text>
 {#if !shown.length}
 <rect x="134" y="141" width="500" height="88" rx="9" fill="#102e39" stroke="#63828a"/>
 <text x="384" y="177" text-anchor="middle" style="font:23px Georgia;fill:#fff">{missing.length ? 'No reliable arrival delays' : 'No departure records'}</text>
 <text x="384" y="204" text-anchor="middle">{missing.length ? 'See cancellation rates below the chart.' : 'Choose another airline or date.'}</text>
 {/if}
 {#each history as p,i}
 {@const prev=history[i-1]}
 {#if p.delay!==null && prev && prev.delay!==null}
 <line x1={x(prev.delay)} y1={y(prev.rate!)} x2={x(p.delay)} y2={y(p.rate!)} stroke="white" stroke-width="2" opacity={i/7}/>
 <circle cx={x(prev.delay)} cy={y(prev.rate!)} r="3" fill="white" opacity={i/6}/>
 {/if}{/each}
 {#each shown as a (a.code)}
 {@const p=a.points[day-1]}
 {@const r=Math.max(4,Math.sqrt(a.volume)*.78)}
 <g role="button" tabindex="0" aria-label={a.code+' '+a.city} style:transform={'translate('+x(p.delay!)+'px,'+y(p.rate!)+'px)'} class="bubble" onmouseenter={()=>hover=a.code} onmouseleave={()=>hover=''} onfocus={(ev)=>{if(ev.currentTarget.matches(':focus-visible'))hover=a.code}} onblur={()=>hover=''} onclick={()=>pin=a.code} onkeydown={ev=>{if(ev.key==='Enter')pin=a.code}}>
 <circle {r} stroke={color(p.delay!)} fill={color(p.delay!)} fill-opacity={focus===a.code ? .93 : .42} stroke-width="1.4"><title>{a.code} · {a.city} · {pct(p.rate)} cancelled · {p.delay?.toFixed(1)} min</title></circle>
 </g>{/each}
 {#if current.delay!==null}
 <g class="target" style:transform={'translate('+x(current.delay)+'px,'+y(current.rate!)+'px)'}>
 <circle r={Math.max(4,Math.sqrt(selected.volume)*.78)+5} fill="none" stroke="white" stroke-width="2"/>
 <text y="-30" text-anchor="middle" style="font-weight:bold;fill:white;paint-order:stroke;stroke:#102e39;stroke-width:4">{focus}</text></g>
 {/if}
 </svg>
 <small>{shown.length} of 40 plotted · {40-shown.length-missing.length} without records · Bubble area ∝ daily departures in {e.ref} · minimum radius 4 px · axes vary by selection</small>
 {#if missing.length}<div class="na">Delay unavailable · fewer than 5 valid arrivals
 {#each missing as a}<button class:on={pin===a.code} onclick={()=>pin=a.code}>{a.code} {pct(a.points[day-1].rate)}</button>{/each}</div>{/if}
 </div>
 <aside>
 <div class="date">{date(day)}</div>
 <label>TRACK AN AIRPORT<select bind:value={pin} aria-label="Track an airport">{#each sep.airports as a}<option value={a.code}>{a.code} · {a.city}</option>{/each}</select></label>
 <h3>{focus} · {selected.city}</h3>
 <strong>{pct(current.rate)}</strong> cancelled
 <small>{current.c.toLocaleString()} of {current.n.toLocaleString()} departures</small>
 <strong>{current.delay===null?'N/A':current.delay.toFixed(1)}</strong> min
 <small>Mean delay · {current.v.toLocaleString()} valid arrivals</small>
 <p>{carrier==='ALL'?e.hint:'Only records for the selected operator are shown.'}</p>
 </aside></div>
 <footer>
 <button class="play" onclick={()=>{if(day===e.n)day=1;playing=!playing}}>{playing?'Ⅱ Pause':'▶ Play'}</button>
 <button aria-label="Previous" disabled={day===1} onclick={()=>jump(day-1)}>‹</button>
 <input aria-label="Date" type="range" min="1" max={e.n} bind:value={day} oninput={()=>playing=false}/>
 <button aria-label="Next" disabled={day===e.n} onclick={()=>jump(day+1)}>›</button>
 <button onclick={()=>speed=speed===1?2:speed===2 ? .5 : 1}>{speed}×</button>
 <button onclick={()=>jump(e.key)}>Key date</button>
 </footer>
</div>
<style>
 .deck{background:radial-gradient(ellipse at 24% 35%,#163e49,#0b2430 74%);color:#d7eeeb;border-radius:16px;padding:20px;box-shadow:0 14px 30px #102c3824;font:14px Arial,sans-serif}
 header,footer,.tabs,.key{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
 header{justify-content:space-between;border-bottom:1px solid #34505a;padding-bottom:15px}
 button,select{border:1px solid #42616a;color:#def4f1;background:#163642;padding:10px;border-radius:7px;cursor:pointer;font:inherit;max-width:100%}
 button:hover,select:hover{border-color:#6adfcd}
 .on,.play{background:#7be4d0;color:#082732;font-weight:bold}
 .stage{display:grid;grid-template-columns:minmax(0,1fr) 235px;gap:18px;padding:20px 0}
 aside{border-left:1px solid #34505a;padding-left:18px;line-height:1.45}
 .date{font:26px Georgia;color:#fff;margin-bottom:18px}
 label{font-size:10px;letter-spacing:1.5px;color:#9dbfca}
 aside select{display:block;margin:6px 0 17px;font-size:13px;width:100%}
 h3{font-size:16px;margin:0}
 strong{display:inline-block;font:32px Georgia;color:#fff;margin-top:12px}
 small{display:block;color:#a8c8cf;line-height:1.5;font-size:12px}
 p{color:#ffda9c;border-top:1px solid #34505a;padding-top:12px;margin-bottom:0}
 .key{font-size:12px;gap:13px}.key b{margin-right:auto}.key span{color:#61e2ce}.key span:nth-child(3){color:#ffc675}.key span:last-child{color:#ff806e}
 svg{display:block;width:100%;margin:10px 0;overflow:visible}
 text{fill:#c1dae0;font:15px Arial}
 .bubble,.target{transition:transform .42s cubic-bezier(.25,.7,.28,1);cursor:pointer}
 .target{pointer-events:none;filter:drop-shadow(0 0 5px #8de8d9)}
 .bubble:hover{filter:drop-shadow(0 0 7px #ffeabb)}
 footer{border-top:1px solid #34505a;padding-top:15px}
 input{flex:1;min-width:90px;accent-color:#76e4ce}
 .play{width:88px}
 .na{margin-top:10px;font-size:12px}.na button{padding:4px;margin:2px}
 @media(max-width:1150px){.stage{grid-template-columns:1fr}aside{border:0;padding:0;display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:5px}aside>*{margin:0}aside p,h3{grid-column:1/-1}}
 @media(max-width:600px){.deck{padding:10px;font-size:12px}.chart{overflow:auto}svg{min-width:560px}}
 @media(prefers-reduced-motion:reduce){.bubble,.target{transition:none}}
</style>
