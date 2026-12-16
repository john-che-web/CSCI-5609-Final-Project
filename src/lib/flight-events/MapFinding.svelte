<script lang="ts">
 const notes = {
  shutdown: { title:'ORD · Chicago · Sep 13, 2001', first:'At O’Hare, 98.6% of flights were cancelled,', second:'compared with 79.3% in Atlanta.', x:236, y:19 },
  crisis: { title:'PHX · Phoenix · Jan 2009', first:'10.5% fewer departures than in Jan 2006.', second:'Cancellations rose from 1.0% to 1.7%.', x:93, y:362 },
  pandemic: { title:'LAX · Los Angeles · Apr 2020', first:'Cancellations rose from 1.5% to 39.3%.', second:'Non-cancelled flights fell 73% vs. Apr 2019.', x:93, y:362 },
  outage: { title:'ATL · Atlanta · Jul 21, 2024', first:'Two days after the outage, Delta still', second:'cancelled 370 of 718 departures (51.5%).', x:302, y:271 }
 };
 let { kind, point, radius }: {kind:keyof typeof notes; point:number[]; radius:number} = $props();
 const note=$derived(notes[kind]);
 const anchorX=$derived(Math.max(note.x+24,Math.min(note.x+276,point[0])));
 const anchorY=$derived(Math.max(note.y,Math.min(note.y+78,point[1])));
 const angle=$derived(Math.atan2(anchorY-point[1],anchorX-point[0]));
</script>

<g class="finding" pointer-events="none" role="img" aria-label={note.title+' '+note.first+' '+note.second}>
 <circle cx={point[0]} cy={point[1]} r={radius+8} fill="none" stroke="#965515" stroke-width="2" stroke-dasharray="4 3"/>
 <line x1={anchorX} y1={anchorY} x2={point[0]+(radius+8)*Math.cos(angle)} y2={point[1]+(radius+8)*Math.sin(angle)} stroke="#965515" stroke-width="1.6"/>
 <g transform={'translate('+note.x+' '+note.y+')'}>
  <rect width="300" height="78" rx="6" fill="#fffdf8" stroke="#c6ae8b"/>
  <rect width="4" height="68" y="5" rx="2" fill="#b96a21"/>
  <text x="14" y="21" fill="#914810" font-weight="bold" font-size="14">{note.title}</text>
  <text x="14" y="44" fill="#203f4b" font-size="13.5">{note.first}</text>
  <text x="14" y="63" fill="#203f4b" font-size="13.5">{note.second}</text>
 </g>
</g>
<style>
 @media(prefers-reduced-motion:no-preference){.finding{animation:appear .35s ease-out}}
 @keyframes appear{from{opacity:0}to{opacity:1}}
</style>
