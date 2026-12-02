import React, {useMemo} from 'react';
import {useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {useKit, SANS, spr, limparMarcacao} from '../lib';

/**
 * Legenda estilo TikTok/Reels: páginas curtas (até 3 palavras / 18 letras),
 * palavra falada em destaque, dentro da área segura.
 */
export const Legendas = ({palavras}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, A, u} = useKit();
  const paginas = useMemo(() => {
    const ps = [];
    let cur = [];
    const fecha = () => cur.length && (ps.push(cur), (cur = []));
    palavras.forEach((p, i) => {
      const w = limparMarcacao(p.w);
      const anterior = palavras[i - 1];
      if (anterior && p.s - anterior.e > 0.45) fecha();
      const chars = cur.reduce((a, x) => a + x.w.length + 1, 0);
      if (cur.length >= 3 || chars + w.length > 18) fecha();
      cur.push({...p, w});
      if (/[.!?…:;]$/.test(w)) fecha();
    });
    fecha();
    return ps.map((pg, i) => ({pal: pg, s: pg[0].s, e: Math.max(pg[pg.length - 1].e, (ps[i + 1]?.[0].s ?? 1e9) - 0.02)}));
  }, [palavras]);
  const t = f / fps;
  const pg = paginas.find((p) => t >= p.s - 0.05 && t < Math.min(p.e, p.pal[p.pal.length - 1].e + 0.5));
  if (!pg) return null;
  const entrada = spr(f, fps, Math.round(pg.s * fps) - 2, {damping: 15, stiffness: 220});
  return (
    <div style={{position: 'absolute', left: A.left, right: A.right, top: A.legendaY, transform: 'translateY(-50%)',
      textAlign: 'center', fontFamily: SANS, fontWeight: 800, fontSize: 66 * u, lineHeight: 1.15, letterSpacing: -0.5}}>
      <span style={{display: 'inline-block', transform: `scale(${interpolate(entrada, [0, 1], [0.86, 1])})`, opacity: entrada}}>
        {pg.pal.map((p, i) => {
          const ativa = t >= p.s - 0.03 && t < (pg.pal[i + 1]?.s ?? pg.e);
          return (
            <span key={i} style={{display: 'inline-block', margin: `0 ${0.14}em`, color: ativa ? tema.destaque : tema.texto,
              transform: `scale(${ativa ? 1.07 : 1})`, WebkitTextStroke: `${10 * u}px rgba(0,0,0,.85)`, paintOrder: 'stroke fill',
              textShadow: '0 6px 24px rgba(0,0,0,.5)'}}>
              {p.w}
            </span>
          );
        })}
      </span>
    </div>
  );
};
