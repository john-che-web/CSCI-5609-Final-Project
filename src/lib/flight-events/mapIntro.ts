export function mapIntro(node: HTMLElement, options: { steps: number[], show: (step: number, active: boolean) => void }) {
 const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
 if (motion.matches || !('IntersectionObserver' in window)) return;
 const section = node.closest('.event-section') ?? node.closest('main') ?? node;
 let timer: number | undefined;
 let started = false;
 let index = 0;
 const { steps, show } = options;
 const events = ['pointerdown', 'keydown', 'input', 'change', 'click'];
 function stop() {
  window.clearTimeout(timer);
  observer.disconnect();
  if (started) show(steps[index], false);
  started = false;
  for (const event of events) section.removeEventListener(event, stop, true);
  motion.removeEventListener('change', stop);
 }
 function advance() {
  show(steps[index], true);
  timer = window.setTimeout(() => {
   if (index === steps.length - 1) stop();
   else { index++; advance(); }
  }, 850);
 }
 const observer = new IntersectionObserver(([entry]) => {
  const visible = entry.intersectionRect.height >= Math.min(entry.boundingClientRect.height, window.innerHeight) * 0.45;
  if (!visible) {
   window.clearTimeout(timer);
   if (started) stop();
  } else if (!started) {
   window.clearTimeout(timer);
   timer = window.setTimeout(() => { started = true; advance(); }, 300);
  }
 }, { threshold: Array.from({length: 21}, (_, i) => i / 20) });
 observer.observe(node);
 for (const event of events) section.addEventListener(event, stop, true);
 motion.addEventListener('change', stop);
 return { destroy: stop };
}
