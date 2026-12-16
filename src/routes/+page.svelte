<script lang="ts">
 import {onMount} from 'svelte';
 import September11Spatial from './september11-spatial-glyph/+page.svelte';
 import FinancialSpatial from './financial-crisis-spatial-glyph/+page.svelte';
 import CovidSpatial from './covid-spatial-glyph/+page.svelte';
 import CrowdStrikeSpatial from './crowdstrike-spatial-glyph/+page.svelte';
 import Bubbles from '#lib/flight-events/Bubbles.svelte';
 import StoryMode from '#lib/flight-events/StoryMode.svelte';

 const chapters=[
  {id:'opening',number:'00',label:'The question',title:'One network. Four shocks. Uneven recovery.'},
   {id:'story-mode',number:'01',label:'Story mode',title:'One timeline. Four disruptions. Uneven recovery.'},
   {id:'september11',number:'02',label:'9/11 attacks',title:'When reopening became a local story.'},
   {id:'financial',number:'03',label:'Financial crisis',title:'When service shrank without a cancellation spike.'},
  {id:'covid',number:'04',label:'COVID-19',title:'When the schedule collapsed everywhere—then returned unevenly.'},
   {id:'crowdstrike',number:'05',label:'CrowdStrike outage',title:'When one day exposed different airport vulnerabilities.'},
   {id:'bubbles',number:'06',label:'Airport explorer',title:'Do fewer delays mean better service?'},
   {id:'synthesis',number:'07',label:'What recovery means',title:'Recovery is not one line going back up.'}
 ];
 let active=$state('opening');
 let observer:IntersectionObserver|undefined;
 function goTo(id:string){active=id;document.getElementById(id)?.scrollIntoView({behavior:'smooth',block:'start'});}
 onMount(()=>{
  observer=new IntersectionObserver(entries=>{
   const visible=entries.filter(entry=>entry.isIntersecting).sort((a,b)=>Math.abs(a.boundingClientRect.top-window.innerHeight*.25)-Math.abs(b.boundingClientRect.top-window.innerHeight*.25));
   if(visible[0])active=visible[0].target.id;
  },{rootMargin:'-12% 0px -68% 0px',threshold:[0,.2,.6]});
  document.querySelectorAll<HTMLElement>('[data-story-chapter]').forEach(section=>observer?.observe(section));
  return()=>observer?.disconnect();
 });
</script>

<svelte:head>
 <title>U.S. flights / one network, four shocks</title>
 <meta name="description" content="A single scrollytelling narrative about how major disruptions changed U.S. airline service across airports, airlines and time." />
</svelte:head>

<div class="site">
 <header class="mast">
  <a class="brand" href="#opening">U.S. FLIGHTS / RELIABILITY & RECOVERY</a>
  <span class="mast-note">A spatial story of disruption</span>
 </header>
 <div class="story-shell">
  <aside class="story-rail" aria-label="Story chapters">
   <div class="rail-label">SCROLL THROUGH THE NETWORK</div>
   {#each chapters as chapter}
    <button class:active={active===chapter.id} aria-current={active===chapter.id?'step':undefined} onclick={()=>goTo(chapter.id)}>
     <span>{chapter.number} / {chapter.label}</span><strong>{chapter.title}</strong>
    </button>
   {/each}
  </aside>
  <main class="story">
   <section id="opening" data-story-chapter class="opening story-chapter">
    <div class="opening-copy"><p class="eyebrow">U.S. AIRLINE RELIABILITY / 2000–2025</p><h1>How does an airline network absorb a shock?</h1><p class="lead">The answer changes depending on where you look.</p><p>Across four disruptions, the national average is only the beginning. Scroll from a shutdown, to a slow contraction, to a system-wide collapse, to a one-day technology outage—and watch the geography of impact change with it.</p><button class="primary" onclick={()=>goTo('story-mode')}>Start the story ↓</button></div>
    <aside class="opening-note"><strong>Read the visual language</strong><p>Each spatial view combines airport location, flight volume, cancellation rate and arrival delay. The same map question repeats: which places were hit hardest, and which places regained service first?</p><p class="small">These are descriptive BTS flight records—not passenger counts and not proof that an event alone caused every observed change.</p></aside>
   </section>

   <section id="story-mode" data-story-chapter class="story-chapter story-mode-section">
    <div class="section-intro"><p class="eyebrow">01 / STORY MODE</p><p class="prompt"><strong>Scroll through the timeline:</strong> the plane follows normalized flight-volume recovery while event markers establish the sequence of disruptions.</p></div>
    <StoryMode />
   </section>

   <section id="september11" data-story-chapter class="story-chapter event-section">
    <div class="section-intro"><p class="eyebrow">01 / 9/11 ATTACKS · SEPTEMBER 2001</p><h2>Reopening was a date. Recovery differed by airport.</h2><p>After the national shutdown, airports did not return to the same operating pattern at the same pace. The daily map makes the first lesson concrete: a shared shock creates different local paths back.</p><p class="prompt"><strong>Look for:</strong> the difference between the shutdown day, the reopening window and the airports that continue to show thin service.</p></div>
    <div class="embedded-spatial"><September11Spatial /></div>
   </section>

   <section id="financial" data-story-chapter class="story-chapter event-section">
    <div class="section-intro"><p class="eyebrow">02 / FINANCIAL CRISIS · 2006–2010</p><h2>Service can shrink without a cancellation spike.</h2><p>The next disruption moves more slowly. A gradual contraction can hide in a clean cancellation rate because fewer flights may be scheduled in the first place. Compare airports against their reference year instead of reading cancellations alone.</p><p class="prompt"><strong>Look for:</strong> airports where records per day fall while cancellations remain comparatively ordinary.</p></div>
    <div class="embedded-spatial"><FinancialSpatial /></div>
   </section>

   <section id="covid" data-story-chapter class="story-chapter event-section">
    <div class="section-intro"><p class="eyebrow">03 / COVID-19 · 2019–2021</p><h2>The schedule collapsed—and “better delays” became misleading.</h2><p>COVID-19 is the stress test for the whole network. Cancellation, flight volume and arrival delay move together in ways that make a single recovery line unreliable. The airport glyphs show where the national collapse was deepest and how uneven the return became.</p><p class="prompt"><strong>Look for:</strong> the month when cancellation pressure peaks, then compare the airports that return toward baseline at different speeds.</p></div>
    <div class="embedded-spatial"><CovidSpatial /></div>
   </section>

   <section id="crowdstrike" data-story-chapter class="story-chapter event-section">
    <div class="section-intro"><p class="eyebrow">04 / CROWDSTRIKE OUTAGE · JULY 2024</p><h2>One disruption exposed different airport vulnerabilities.</h2><p>This outage is brief, but its geography is not uniform. Some airports absorb the interruption with little visible cancellation pressure; others show a sharper break and a slower return over the observed days.</p><p class="prompt"><strong>Look for:</strong> how airport size, airline mix and the post-event path separate places that look similar in a national summary.</p></div>
    <div class="embedded-spatial"><CrowdStrikeSpatial /></div>
   </section>

   <section id="bubbles" data-story-chapter class="story-chapter event-section">
    <div class="section-intro"><p class="eyebrow">06 / AIRPORT EXPLORER</p><h2>Do fewer delays mean better service?</h2>
    <p>Each bubble is an airport. Move up for more cancellations, right for longer delays. Select a bubble and press Play to trace its last six dates. Cancelled flights generally have no arrival delay.</p></div>
    <Bubbles />
   </section>
   <section id="synthesis"  data-story-chapter class="story-chapter synthesis">
    <p class="eyebrow">07 / THE TAKEAWAY</p><h2>Recovery has to be measured in more than one way.</h2>
    <div class="takeaway-grid"><article><span>01</span><h3>Capacity</h3><p>Did scheduled service return to the same month or day in the reference period?</p></article><article><span>02</span><h3>Completed journeys</h3><p>Did flights actually operate, or did cancellation pressure remain high?</p></article><article><span>03</span><h3>Place</h3><p>Did the same recovery happen at every airport, or did the network leave some regions behind?</p></article></div>
    <p class="closing">The four events belong in one story because they reveal four different shapes of disruption: a national shutdown, a slow contraction, a global collapse and a concentrated technology failure. The common question is not simply “when did flights recover?” It is “what recovered, where, and for whom?”</p>
    <details id="data-notes" style="margin-top:24px;font-size:12px;color:#71817e">
     <summary style="cursor:pointer">About the data</summary>
     <p>These are BTS flight records for the selected airlines, grouped by scheduled departure airport. Map glyphs show cancellation rate (ring), valid-record mean arrival delay (color), and reference-period traffic (size); the map uses the same fixed sample of 40 airports in every event, while summaries include all airports. Flight counts are not passenger counts. In the timelines, the dashed line marks the pre-event reference and the shaded band marks the event window. These patterns are descriptive, not proof of cause.</p>
    </details>
    <button class="primary" onclick={()=>goTo('opening')}>Back to the beginning ↑</button>
   </section>
  </main>
 </div>
</div>

<style>
 :global(html){scroll-behavior:smooth;scroll-padding-top:76px}:global(body){margin:0;background:#f5f3ed;color:#203f4b;font-family:Arial,Helvetica,sans-serif}:global(*){box-sizing:border-box}
 .site{min-height:100vh}.mast{position:sticky;top:0;z-index:50;display:flex;justify-content:space-between;align-items:center;padding:20px max(24px,calc((100vw - 1480px)/2));background:rgba(245,243,237,.96);border-bottom:1px solid #d5ddd3;backdrop-filter:blur(8px)}.brand{color:#203f4b;text-decoration:none;font-weight:700;font-size:11px;letter-spacing:1.4px}.mast-note{color:#627371;font-size:12px}
 .story-shell{max-width:1480px;margin:auto;display:grid;grid-template-columns:245px minmax(0,1fr);gap:44px;padding:0 28px}.story-rail{position:sticky;top:82px;height:fit-content;padding:34px 0}.rail-label{font-size:10px;font-weight:700;letter-spacing:1.5px;color:#177b74;margin:0 0 16px 14px}.story-rail button{display:grid;gap:8px;width:100%;padding:15px 14px;text-align:left;border:0;border-left:2px solid #d3ddd4;background:transparent;color:#627371;cursor:pointer}.story-rail button:hover{background:#e9eee6}.story-rail button.active{border-left-color:#177b74;background:#e3ede4;color:#203f4b}.story-rail button span{font-size:9px;text-transform:uppercase;letter-spacing:.9px;color:#177b74}.story-rail button strong{font:20px/1.22 Georgia,serif;font-weight:400}.story{min-width:0}.story-chapter{scroll-margin-top:84px}.opening{min-height:calc(100vh - 76px);display:grid;grid-template-columns:1.25fr .75fr;align-items:center;gap:60px;padding:90px 0 100px}.eyebrow{font-size:10px;font-weight:700;letter-spacing:1.5px;color:#177b74}.opening h1{max-width:780px;font:clamp(50px,7vw,88px)/1.03 Georgia,serif;letter-spacing:-2.5px;font-weight:400;margin:20px 0}.lead{font:30px/1.3 Georgia,serif;margin:0 0 16px;color:#31525a}.opening-copy>p:not(.eyebrow):not(.lead){max-width:700px;font-size:17px;line-height:1.8;color:#5a6e70}.opening-note{align-self:end;border-left:2px solid #177b74;padding:18px 0 18px 22px;margin-bottom:30px;color:#5a6e70;line-height:1.7}.opening-note strong{color:#203f4b}.opening-note p{font-size:14px}.small{font-size:12px!important;color:#71817e!important}.primary{border:0;background:#177b74;color:#fff;padding:13px 17px;border-radius:3px;cursor:pointer;font-size:13px}.primary:hover{background:#12665f}
 .event-section{padding:36px 0 54px;border-top:1px solid #d5ddd3}.section-intro{max-width:890px;padding:0 0 22px}.event-section .section-intro>.eyebrow{font-size:14px}.section-intro h2,.synthesis h2{font:clamp(34px,4vw,56px)/1.08 Georgia,serif;font-weight:400;letter-spacing:-1px;margin:14px 0}.section-intro p:not(.eyebrow),.synthesis .closing{font-size:16px;line-height:1.8;color:#5a6e70;max-width:820px}.prompt{border-left:2px solid #d49b5a;padding-left:14px;font-size:14px!important}.prompt strong{color:#203f4b}.embedded-spatial{background:#f5f3ed}.embedded-spatial :global(main){max-width:none!important;margin:0!important;padding:0!important;background:transparent!important}.embedded-spatial :global(main>header),.embedded-spatial :global(main>.intro),.embedded-spatial :global(main>nav){display:none!important}.embedded-spatial :global(main>footer){display:none!important}.embedded-spatial :global(main .panel){margin-top:22px}.embedded-spatial :global(main .methods),.embedded-spatial :global(main details){margin-bottom:20px}
 .synthesis{padding:120px 0 150px}.takeaway-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin:42px 0}.takeaway-grid article{padding:25px;background:#e7eee5;border-top:3px solid #177b74}.takeaway-grid span{color:#177b74;font-weight:700}.takeaway-grid h3{font:28px Georgia,serif;font-weight:400;margin:15px 0}.takeaway-grid p{font-size:14px;line-height:1.7;color:#5a6e70}.closing{margin:42px 0!important;font:27px/1.45 Georgia,serif!important;color:#203f4b!important;max-width:980px!important}
 @media(max-width:1000px){.story-shell{grid-template-columns:190px minmax(0,1fr);gap:24px}.story-rail button strong{font-size:17px}.opening{gap:30px}}
 @media(max-width:700px){.mast{padding:15px 18px;align-items:flex-start;gap:12px}.mast-note{font-size:10px;text-align:right}.story-shell{display:block;padding:0 18px}.story-rail{position:sticky;top:57px;z-index:40;display:flex;overflow-x:auto;gap:7px;padding:10px 0;background:#f5f3ed}.rail-label{display:none}.story-rail button{flex:0 0 160px;border:1px solid #d5ddd3;padding:11px}.story-rail button.active{border-color:#177b74}.story-rail button strong{font-size:15px}.story-rail button span{font-size:8px}.opening{min-height:auto;display:block;padding:70px 0 90px}.opening h1{font-size:52px}.opening-note{margin-top:50px}.event-section{padding:28px 0 40px}.section-intro h2,.synthesis h2{font-size:37px}.takeaway-grid{grid-template-columns:1fr}.embedded-spatial :global(main .panel){padding:18px 13px}.embedded-spatial :global(main .glyph-map-scroll),.embedded-spatial :global(main .chart-scroll),.embedded-spatial :global(main .table-scroll){overflow-x:auto}}
 @media(prefers-reduced-motion:reduce){:global(html){scroll-behavior:auto}}
</style>


