<script lang="ts">
 let {current}:{current:string}=$props();
 import {resolve} from '$app/paths';
 const cases=[
  {path:'/september11-spatial-glyph',name:'9/11 Attacks',period:'2001 · Daily'},
  {path:'/financial-crisis-spatial-glyph',name:'Financial Crisis',period:'2006–2010 · Monthly'},
  {path:'/covid-spatial-glyph',name:'COVID-19',period:'2019–2021 · Monthly'},
  {path:'/crowdstrike-spatial-glyph',name:'CrowdStrike',period:'2024 · Daily'}
 ] as const;
</script>

<nav aria-label="Switch airport event">
 {#each cases as item}
  {@const active=current===item.path}
  <a href={resolve(item.path)} data-sveltekit-reload class:active aria-current={active?'page':undefined}>
   <span>{item.period}</span><strong>{item.name}</strong>
  </a>
 {/each}
</nav>

<style>
 nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin-top:22px;background:#f5f3ed;border:1px solid #cad8d0;position:sticky;top:0;z-index:20}
 a{display:flex;flex-direction:column;gap:8px;padding:16px 20px;color:#264754;text-decoration:none;border-right:1px solid #cad8d0;border-bottom:4px solid transparent;transition:background 160ms ease,border-color 160ms ease}
 a:last-child{border-right:0}a:hover{background:#e9eee5}a.active{background:#e5eee4;border-bottom-color:#147d78}a:focus-visible{outline:2px solid #147d78;outline-offset:-4px}span{font:11px Arial,sans-serif;color:#56717a;letter-spacing:.4px}strong{font:600 17px Arial,sans-serif}
 @media(max-width:650px){a{padding:12px 8px;gap:5px}span{font-size:9px;letter-spacing:0}strong{font-size:12px}}
 @media(prefers-reduced-motion:reduce){a{transition:none}}
</style>
