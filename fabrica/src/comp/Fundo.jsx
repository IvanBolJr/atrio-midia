import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {useKit} from '../lib';

/** Fundo vivo: duas manchas de luz que flutuam devagar, vinheta e grão de filme. */
export const Fundo = () => {
  const f = useCurrentFrame();
  const {width: W, height: H} = useVideoConfig();
  const {tema} = useKit();
  const t = f / 30;
  const x1 = 30 + 12 * Math.sin(t * 0.35), y1 = 25 + 8 * Math.cos(t * 0.27);
  const x2 = 72 + 10 * Math.cos(t * 0.3), y2 = 78 + 9 * Math.sin(t * 0.22);
  return (
    <AbsoluteFill style={{background: tema.fundo}}>
      <AbsoluteFill style={{background: `radial-gradient(circle at ${x1}% ${y1}%, ${tema.destaque}22 0%, transparent 45%),
        radial-gradient(circle at ${x2}% ${y2}%, ${tema.fundo2} 0%, transparent 55%)`}} />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, transparent 55%, rgba(0,0,0,.55) 100%)'}} />
      <svg width={W} height={H} style={{position: 'absolute', opacity: 0.07, mixBlendMode: 'overlay'}}>
        <filter id="grao">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={f % 12} stitchTiles="stitch" />
        </filter>
        <rect width="100%" height="100%" filter="url(#grao)" />
      </svg>
    </AbsoluteFill>
  );
};
