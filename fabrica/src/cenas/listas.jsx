import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import * as L from 'lucide-react';
import {useKit, Area, Tag, Kinetic, Rich, ease, spr, beat, SERIF, SANS} from '../lib';

const Titulo = ({texto, size = 104}) => {
  const {tema, u} = useKit();
  if (!texto) return null;
  return (
    <div style={{fontFamily: SERIF, fontSize: size * u, lineHeight: 1.05, color: tema.texto, marginBottom: 50 * u}}>
      <Kinetic texto={texto} inicio={4} />
    </div>
  );
};

/**
 * lista — itens que entram um por batida ({1}, {2}, ...).
 * props: { tag?, titulo?, itens: ["...", "..."], icone: "check" | "x" | "numero" | nome de ícone Lucide }
 */
export const Lista = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u} = useKit();
  const itens = props.itens || [];
  const ic = props.icone || 'check';
  return (
    <Area centro>
      <Tag>{props.tag}</Tag>
      <Titulo texto={props.titulo} />
      {itens.map((it, i) => {
        const em = beat(beats, i + 1, 30 + i * 24);
        const p = spr(f, fps, em);
        const cor = ic === 'x' ? tema.alerta : tema.destaque;
        const Ic = ic === 'check' ? L.Check : ic === 'x' ? L.X : L[ic];
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center', gap: 34 * u, marginBottom: 38 * u, opacity: ease(f, em, em + 6),
            transform: `translateX(${(1 - p) * -80}px)`}}>
            <div style={{flex: 'none', width: 100 * u, height: 100 * u, borderRadius: 28 * u, background: cor, display: 'flex',
              alignItems: 'center', justifyContent: 'center', transform: `scale(${p})`, fontFamily: SANS, fontWeight: 800, fontSize: 44 * u, color: tema.fundo}}>
              {ic === 'numero' || !Ic ? i + 1 : <Ic size={60 * u} color={tema.fundo} strokeWidth={3} />}
            </div>
            <div style={{fontFamily: SANS, fontWeight: 600, fontSize: (props.tamanho || 64) * u, lineHeight: 1.15, color: tema.texto}}>
              <Rich texto={it} />
            </div>
          </div>
        );
      })}
    </Area>
  );
};

/**
 * passos — linha do tempo vertical; cada passo acende numa batida e a linha é desenhada.
 * props: { tag?, titulo?, passos: [{titulo, texto?}] | ["..."] }
 */
export const Passos = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u} = useKit();
  const ps = (props.passos || []).map((p) => (typeof p === 'string' ? {titulo: p} : p));
  return (
    <Area centro>
      <Tag>{props.tag}</Tag>
      <Titulo texto={props.titulo} size={96} />
      <div style={{position: 'relative'}}>
        {ps.map((p, i) => {
          const em = beat(beats, i + 1, 30 + i * 28);
          const prox = beat(beats, i + 2, em + 28);
          const s = spr(f, fps, em);
          const ultimo = i === ps.length - 1;
          return (
            <div key={i} style={{display: 'flex', gap: 34 * u, position: 'relative', paddingBottom: ultimo ? 0 : 44 * u}}>
              {!ultimo && (
                <div style={{position: 'absolute', left: 33 * u, top: 70 * u, width: 6 * u, borderRadius: 9,
                  height: `calc(${ease(f, em + 6, prox) * 100}% - ${70 * u}px)`, background: tema.destaque}} />
              )}
              <div style={{flex: 'none', width: 72 * u, height: 72 * u, borderRadius: '50%', border: `${5 * u}px solid ${tema.destaque}`,
                background: s > 0.5 ? tema.destaque : 'transparent', color: s > 0.5 ? tema.fundo : tema.destaque, display: 'flex', alignItems: 'center',
                justifyContent: 'center', fontFamily: SANS, fontWeight: 800, fontSize: 36 * u, transform: `scale(${0.6 + 0.4 * s})`}}>{i + 1}</div>
              <div style={{opacity: ease(f, em, em + 8), transform: `translateY(${(1 - s) * 20}px)`, paddingTop: 6 * u}}>
                <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 58 * u, color: tema.texto, lineHeight: 1.15}}><Rich texto={p.titulo} /></div>
                {p.texto && <div style={{fontFamily: SANS, fontSize: 44 * u, color: tema.suave, marginTop: 8 * u, lineHeight: 1.3}}><Rich texto={p.texto} /></div>}
              </div>
            </div>
          );
        })}
      </div>
    </Area>
  );
};

/**
 * comparacao — dois cartões lado a lado (ou empilhados no vertical): errado {1} x certo {2}.
 * props: { tag?, titulo?, esquerda: {titulo, itens:[]}, direita: {titulo, itens:[]} }
 */
export const Comparacao = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u, formato} = useKit();
  const lados = [
    {...props.esquerda, cor: tema.alerta, Ic: L.X, em: beat(beats, 1, 24)},
    {...props.direita, cor: tema.ok, Ic: L.Check, em: beat(beats, 2, 70)},
  ];
  const vertical = formato === 'vertical';
  return (
    <Area centro>
      <Tag>{props.tag}</Tag>
      <Titulo texto={props.titulo} size={100} />
      <div style={{display: 'flex', flexDirection: vertical ? 'column' : 'row', gap: 30 * u}}>
        {lados.map((l, i) => {
          const s = spr(f, fps, l.em);
          return (
            <div key={i} style={{flex: 1, background: `${tema.fundo2}EE`, border: `3px solid ${l.cor}`, borderRadius: 32 * u, padding: 40 * u,
              opacity: ease(f, l.em, l.em + 8), transform: `translateY(${(1 - s) * 50}px) scale(${0.94 + 0.06 * s})`}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 18 * u, marginBottom: 14 * u}}>
                <div style={{width: 72 * u, height: 72 * u, borderRadius: '50%', background: l.cor, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <l.Ic size={46 * u} color={tema.fundo} strokeWidth={3.2} />
                </div>
                <div style={{fontFamily: SANS, fontWeight: 800, fontSize: 58 * u, color: tema.texto}}><Rich texto={l.titulo || ''} /></div>
              </div>
              {(l.itens || []).map((it, k) => (
                <div key={k} style={{fontFamily: SANS, fontSize: 48 * u, color: tema.suave, lineHeight: 1.35, marginTop: 6 * u}}>• <Rich texto={it} /></div>
              ))}
            </div>
          );
        })}
      </div>
    </Area>
  );
};
