<script lang="ts">
 import { onMount } from 'svelte';
 let { days, show }: { days: number[]; show: (step: number, active: boolean) => void } = $props();
 let button: HTMLButtonElement;
 let mode = $state<'idle' | 'playing' | 'paused'>('idle');
 let index = 0;
 let timer: number | undefined;

 function stop(paused = false) {
  window.clearTimeout(timer);
  if (mode === 'playing') show(days[index], false);
  mode = paused ? 'paused' : 'idle';
 }

 function tick() {
  show(days[index], true);
  if (index === days.length - 1) {
   stop();
   return;
  }
  timer = window.setTimeout(() => {
   index++;
   tick();
  }, 650 / 2);
 }

 function toggle() {
  if (mode === 'playing') return stop(true);
  if (mode === 'idle') index = 0;
  mode = 'playing';
  tick();
 }

 onMount(() => {
  const section = button.closest('.event-section') ?? button.closest('main');
  const interrupt = (event: Event) => {
   if (event.target !== button && mode !== 'idle') stop();
  };
  const events = ['pointerdown', 'keydown', 'input', 'change', 'click'];
  for (const event of events) section?.addEventListener(event, interrupt, true);
  return () => {
   window.clearTimeout(timer);
   for (const event of events) section?.removeEventListener(event, interrupt, true);
  };
 });
</script>

<button type="button" bind:this={button} onclick={toggle}>
 {mode === 'playing' ? 'Ⅱ Pause' : mode === 'paused' ? '▶ Resume' : '▶ Play all'}
</button>

<style>
 button{background:#146e68;color:white;border:1px solid #146e68;border-radius:4px;padding:6px 12px;min-height:32px;font:600 13px Arial,sans-serif;cursor:pointer}
 button:hover{background:#105953}
</style>
