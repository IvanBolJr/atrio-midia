import React, {createContext, useContext} from 'react';
import {interpolate, spring, Easing, useCurrentFrame, useVideoConfig} from 'remotion';

export const Ctx = createContext(null);
/** tema, formato, escala e áreas seguras do vídeo atual */
export const useKit = () => useContext(Ctx);

export const SERIF = 'DM Serif Display';
export const SANS = 'Inter';

export const ease = (f, a, b, from = 0, to = 1, fn = Easing.out(Easing.cubic)) =>
  interpolate(f, [a, b], [from, to], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: fn});

export const spr = (f, fps, delay = 0, config = {damping: 14, stiffness: 150, mass: 0.9}) =>
  spring({frame: f - delay, fps, config});

/** Áreas seguras (Reels/TikTok/Shorts: topo ~270px, base ~670px e trilho de botões à direita). */
export const areas = (formato, W, H, anuncio = false) => {
  // orgânico: interface cobre ~270px no topo e ~480px na base; anúncio (Meta Ads): ~670px na base
  if (formato === 'vertical' && anuncio) return {top: 300, bottom: H - 1060, left: 80, right: 140, legendaY: 1168};
  if (formato === 'vertical') return {top: 290, bottom: H - 1320, left: 80, right: 80, legendaY: 1392};
  if (formato === 'horizontal') return {top: 110, bottom: 230, left: 140, right: 140, legendaY: H - 120};
  return {top: 90, bottom: 250, left: 80, right: 80, legendaY: H - 140};
};

/** Batida n (1, 2, ...) marcada na fala com {n}; se não existir, usa o padrão. */
export const beat = (beats, n, padrao) => (beats && beats[n - 1] != null ? beats[n - 1] : padrao);

/**
 * Texto com marcação simples:
 *   *palavra*  -> cor de destaque
 *   !palavra!  -> cor de alerta
 *   ~palavra~  -> riscado (o risco é desenhado a partir de `riscoEm`)
 */
export const Rich = ({texto, riscoEm = 0, style}) => {
  const f = useCurrentFrame();
  const t = useKit().tema;
  const partes = String(texto).split(/(\*[^*]+\*|![^!]+!|~[^~]+~)/g).filter(Boolean);
  return (
    <span style={style}>
      {partes.map((p, i) => {
        if (p.startsWith('*')) return <span key={i} style={{color: t.destaque}}>{p.slice(1, -1)}</span>;
        if (p.startsWith('!')) return <span key={i} style={{color: t.alerta}}>{p.slice(1, -1)}</span>;
        if (p.startsWith('~')) {
          const k = ease(f, riscoEm, riscoEm + 14);
          return (
            <span key={i} style={{position: 'relative', color: t.suave}}>
              {p.slice(1, -1)}
              <span style={{position: 'absolute', left: '-4%', top: '54%', height: '0.11em', borderRadius: 99,
                background: t.alerta, width: `${k * 108}%`}} />
            </span>
          );
        }
        return <span key={i}>{p}</span>;
      })}
    </span>
  );
};

export const limparMarcacao = (s) => String(s).replace(/[*~!]/g, '');

/** Entrada palavra por palavra: sobe, desfoca -> nítido. */
export const Kinetic = ({texto, inicio = 0, passo = 3, style, riscoEm}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const tokens = String(texto).match(/(\*[^*]+\*|![^!]+!|~[^~]+~|\S+)/g) || [];
  return (
    <span style={{...style, display: 'inline'}}>
      {tokens.map((w, i) => {
        const d = inicio + i * passo;
        const p = spr(f, fps, d, {damping: 16, stiffness: 170});
        return (
          <span key={i} style={{display: 'inline-block', marginRight: '0.24em', opacity: ease(f, d, d + 6),
            transform: `translateY(${(1 - p) * 0.45}em)`, filter: `blur(${(1 - ease(f, d, d + 9)) * 10}px)`}}>
            <Rich texto={w} riscoEm={riscoEm ?? d + 14} />
          </span>
        );
      })}
    </span>
  );
};

/** Etiqueta (pílula) no topo da área segura. */
export const Tag = ({children, inicio = 0}) => {
  const f = useCurrentFrame();
  const {tema, u} = useKit();
  if (!children) return null;
  return (
    <div style={{alignSelf: 'flex-start', opacity: ease(f, inicio, inicio + 10), transform: `translateY(${ease(f, inicio, inicio + 12, 24, 0)}px)`,
      fontFamily: SANS, fontWeight: 700, fontSize: 38 * u, color: tema.fundo, background: tema.destaque,
      borderRadius: 999, padding: `${10 * u}px ${28 * u}px`, letterSpacing: 0.5, marginBottom: 34 * u}}>
      {children}
    </div>
  );
};

/** Moldura com a área segura da cena (conteúdo nunca fica sob a interface do app). */
export const Area = ({children, centro = false, style}) => {
  const {A} = useKit();
  return (
    <div style={{position: 'absolute', top: A.top, bottom: A.bottom, left: A.left, right: A.right, display: 'flex',
      flexDirection: 'column', justifyContent: centro ? 'center' : 'flex-start', alignItems: 'stretch', ...style}}>
      {children}
    </div>
  );
};

/** Tamanho de fonte que cabe na largura (aproximação por número de caracteres). */
export const caber = (texto, largura, max, fator = 0.56) =>
  Math.min(max, largura / (Math.max(1, limparMarcacao(texto).length) * fator));
