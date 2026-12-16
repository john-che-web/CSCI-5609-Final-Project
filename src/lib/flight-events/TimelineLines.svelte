<svelte:options namespace="svg" />
<script lang="ts">
 import {onMount,untrack} from 'svelte';
 type Row={day:number;flights:number;cancelled:number;arrival_count:number;arrival_sum:number};
 type Frame={values:(number|null)[][]; scales:number[]; base:number|null};
 let {series,day,cursor,airport,airline,reference,rateTop,minDelay,maxDelay,volume=0,start,end,label,preview=$bindable(null)}:
 {series:Row[];day:number;cursor:number|null;airport:string;airline:string;reference:number|null;rateTop:number;minDelay:number;maxDelay:number;volume?:number;start:number;end:number;label:(d:number)=>string;preview:number|null}=$props();
 const uid=$props.id();
 const colors=['#bd5038','#107e77','#305d78'];
 const titles=['Cancellation rate','Mean arrival delay · valid arrivals only','Recorded departures · includes cancellations'];
 const n=$derived(series.length);
 const x=(d:number)=>65+(d-1)*720/(n-1);
 const target=$derived<Frame>({
  values:[series.map(r=>r.flights?100*r.cancelled/r.flights:null),series.map(r=>r.arrival_count?r.arrival_sum/r.arrival_count:null),...(volume?[series.map(r=>r.flights||null)]:[])],
  scales:[rateTop,minDelay,maxDelay,volume],base:reference
 });
 let frame=$state.raw<Frame|null>(null),progress=$state(1),running=$state(false),hold=$state(false),fade=$state(1);
 const shown=$derived(frame??target);
 const bottom=$derived(volume?680:411);
 function y(k:number,v:number){
  const [top,lo,hi,vol]=shown.scales;
  return k===0?190-v/top*135:k===1?405-(v-lo)/(hi-lo)*125:675-v/vol*150;
 }
 const ticks=$derived([Array.from({length:5},(_,i)=>shown.scales[0]*i/4),[shown.scales[1],0,shown.scales[2]],[0,shown.scales[3]/2,shown.scales[3]]]);
 const peak=$derived.by(()=>{
  let best=start;
  for(let d=start;d<=end;d++)if((target.values[0][d-1]??-1)>(target.values[0][best-1]??-1))best=d;
  return best;
 });
 let group:SVGGElement,draw=0,morph=0,seen=false;
 const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
 export function finish(){
  seen=true;cancelAnimationFrame(draw);running=false;hold=false;progress=1;preview=null;
 }
 export function replay(){
  finish();cancelAnimationFrame(morph);frame=target;fade=1;
  if(reduced()){preview=null;return}
  running=true;progress=0;preview=1;
  const began=performance.now(),stop=(peak-1)/(n-1),duration=3600,pause=target.values[0][peak-1]===null?0:1550;
  function animate(now:number){
   const elapsed=Math.max(0,now-began-200);
   hold=elapsed>=stop*duration&&elapsed<stop*duration+pause;
   progress=hold?stop:(elapsed-(elapsed>=stop*duration+pause?pause:0))/duration;
   if(progress>=1){finish();return}
   preview=1+Math.round(progress*(n-1));draw=requestAnimationFrame(animate);
  }
  draw=requestAnimationFrame(animate);
 }
 onMount(()=>{
  const observer=new IntersectionObserver(([entry])=>{
   if(entry.isIntersecting&&!seen&&!reduced()){seen=true;replay()}
   else if(!entry.isIntersecting&&running)finish();
  },{rootMargin:'0px 0px -18% 0px'});
  observer.observe(group.ownerSVGElement!);
  return ()=>{observer.disconnect();cancelAnimationFrame(draw);cancelAnimationFrame(morph)};
 });
 $effect(()=>{
  const next=target;
  const prev=untrack(()=>frame);
  if(!prev){frame=next;return}
  cancelAnimationFrame(morph);
  if(untrack(()=>running))finish();
  if(reduced()){frame=next;return}
  const began=performance.now();
  function tween(now:number){
   const f=Math.min(1,(now-began)/760),t=f*f*(3-2*f);
   const mix=(a:number,b:number)=>a+(b-a)*t;
   const blend=(a:number|null,b:number|null)=>a===null||b===null?(t<.5?a:b):mix(a,b);
   const before=prev!;
   frame={scales:next.scales.map((v,i)=>mix(before.scales[i],v)),base:blend(before.base,next.base),
    values:next.values.map((row,k)=>row.map((v,i)=>blend(before.values[k][i],v)))};
   fade=Math.abs(2*t-1);
   if(f<1)morph=requestAnimationFrame(tween);else frame=next;
  }
  morph=requestAnimationFrame(tween);
 });
 $effect(()=>{day; if(untrack(()=>running))finish()});
 const at=$derived(running?1+progress*(n-1):day);
 const cx=$derived(x(running?at:cursor??day));
 function tip(values:(number|null)[]){
  const i=Math.floor(at)-1,a=values[i],b=values[i+1];
  if(!running||at%1<.00001)return a;
  return a==null||b==null?null:a+(b-a)*(at%1);
 }
 function paths(row:(number|null)[],k:number){
  const segments:{line:string;area:string}[]=[];
  let line='',first=0,last=0;
  for(let i=0;i<=row.length;i++){
   const v=row[i];
   if(v==null){
    if(line)segments.push({line,area:line+'L'+last+','+y(k,0)+'L'+first+','+y(k,0)+'Z'});
    line='';continue;
   }
   last=x(i+1);if(!line)first=last;
   line+=(line?'L':'M')+last+','+y(k,v);
  }
  return segments;
 }
 const sample=$derived(series[(preview??day)-1]);
 const noteX=$derived(cx>500?cx-243:cx+15);
</script>
<g bind:this={group} pointer-events="none">
 <defs>
  <clipPath id={uid+'clip'}><rect x="58" y="40" width={running?cx-58:740} height={bottom}/></clipPath>
  {#each colors as color,k}
   <linearGradient id={uid+k} x1="0" y1="0" x2="0" y2="1">
    <stop stop-color={color} stop-opacity=".23"/><stop offset="100%" stop-color={color} stop-opacity=".035"/>
   </linearGradient>
  {/each}
 </defs>
 <rect x={x(start)-360/(n-1)} y="42" width={(end-start+1)*720/(n-1)} height={bottom-42} fill="#f4e4d4" opacity={running?Math.min(1,progress*5):1}/>
 <text x="785" y="23" text-anchor="end" fill="#876042" font-size="11">{label(start)} – {label(end)} · event window</text>
 {#each shown.values as row,k}
  {@const color=colors[k]}
  {@const head=[43,253,497][k]}
  <text x="65" y={head} font-size="13" font-weight="bold" fill="#203f4b">{titles[k]}{k===0?' (0–'+Number(shown.scales[0].toFixed(1))+'%)':k===1?' (min)':''}</text>
  {#each ticks[k] as tick}
   <line x1="65" x2="785" y1={y(k,tick)} y2={y(k,tick)} stroke={tick===0?'#acbfbb':'#dae2df'}/>
   <text x="54" y={y(k,tick)+4} text-anchor="end" fill="#536c74" font-size="11">{k===0?Number(tick.toFixed(1))+'%':Math.round(tick).toLocaleString()}</text>
  {/each}
  {#if k===0 && shown.base!==null}
   <line x1="65" x2="785" y1={y(0,shown.base)} y2={y(0,shown.base)} stroke="#167e78" stroke-dasharray="6 4"/>
  {/if}
  <g clip-path={'url(#'+uid+'clip)'} opacity={.66+.34*fade}>
   {#each paths(row,k) as segment}
    <path d={segment.area} fill={'url(#'+uid+k+')'}/>
    <path d={segment.line} fill="none" stroke={color} stroke-width="2.7" stroke-linejoin="round"/>
   {/each}
   {#each row as v,i}
    {#if v!==null && (k===0 || (row[i-1]==null && row[i+1]==null))}
     <circle cx={x(i+1)} cy={y(k,v)} r="2.5" fill={color}/>
    {/if}
   {/each}
  </g>
  {@const value=tip(row)}
  {#if value!=null}
   <circle cx={x(at)} cy={y(k,value)} r={running?10:7} fill={color} opacity=".18"/>
   <circle cx={x(at)} cy={y(k,value)} r="5" fill={color} stroke="white" stroke-width="1.5"/>
  {/if}
 {/each}
 <line x1={cx} x2={cx} y1="54" y2={bottom} stroke="#183f4b" stroke-width="1.2" stroke-dasharray="3 3"/>
 {#if running || (sample.flights && sample.cancelled===sample.flights)}
  {@const pct=sample.flights?100*sample.cancelled/sample.flights:null}
  <g transform={'translate('+noteX+',202)'}>
   <rect width="229" height="34" rx="6" fill="#183f4b"/>
   <text x="12" y="21" font-size="12" fill="white">{label(sample.day)} · {pct===null?'No records':Number(pct.toFixed(1))+'% cancelled'}</text>
  </g>
  {#if hold || (sample.flights && sample.cancelled===sample.flights)}
   <g class="note" transform={'translate('+noteX+',286)'}>
    <rect width="229" height="57" rx="6" fill="#fffaf1" stroke="#ce965d"/>
    <text x="12" y="22" font-size="12" fill="#8c3c23" font-weight="bold">{airport} · {sample.cancelled.toLocaleString()} of {sample.flights.toLocaleString()} cancelled</text>
    <text x="12" y="42" font-size="11.5" fill="#183f4b">{sample.arrival_count?'Mean delay: '+(sample.arrival_sum/sample.arrival_count).toFixed(1)+' min':sample.cancelled===sample.flights?'All cancelled · no arrival delay data':'No valid arrival delay data'}</text>
   </g>
  {/if}
 {/if}
</g>
<style>
 .note{animation:show .25s ease-out}
 @keyframes show{from{opacity:0}to{opacity:1}}
 @media(prefers-reduced-motion:reduce){.note{animation:none}}
</style>
