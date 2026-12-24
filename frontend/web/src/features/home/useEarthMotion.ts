import { useEffect, type RefObject } from 'react';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';

export function useEarthMotion(root: RefObject<HTMLElement>, paused: boolean, smooth: boolean) {
  useEffect(() => {
    const node = root.current;
    if (!node || paused || !window.matchMedia) return;
    const media = window.matchMedia('(prefers-reduced-motion: reduce)');
    let cleanup = () => {};
    function configure() {
      cleanup();
      cleanup = () => {};
      if (!node || media.matches) return;
      gsap.registerPlugin(ScrollTrigger);
      const context = gsap.context(() => {
        gsap.from('.living-earth__eyebrow, .living-earth h1, .living-earth__copy > p, .living-earth__cta', {
          y: 18, opacity: 0, duration: .7, stagger: .09, ease: 'power2.out',
          clearProps: 'transform,opacity', overwrite: 'auto',
        });
        gsap.to('.living-earth__planet', {
          y: -40, ease: 'none',
          scrollTrigger: { trigger: node, start: 'top top', end: 'bottom top', scrub: true },
        });
      }, node);
      const lenis = smooth && window.matchMedia('(pointer: fine)').matches
        ? new Lenis({ autoRaf: false, smoothWheel: true, syncTouch: false }) : null;
      const tick = (seconds: number) => lenis?.raf(seconds * 1000);
      if (lenis) {
        lenis.on('scroll', ScrollTrigger.update);
        gsap.ticker.add(tick);
      }
      cleanup = () => {
        gsap.ticker.remove(tick);
        lenis?.destroy();
        context.revert();
      };
    }
    configure();
    media.addEventListener('change', configure);
    return () => {
      media.removeEventListener('change', configure);
      cleanup();
    };
  }, [root, paused, smooth]);
}
