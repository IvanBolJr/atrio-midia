import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import * as L from 'lucide-react';
import {useKit, Area, Tag, Kinetic, Rich, ease, spr, beat, caber, SERIF, SANS} from '../lib';

/**
 * gancho — frases grandes, uma por batida.
 * props: { linhas: ["15 dias", "~corridos~", "*úteis.*"], tag? }
 * A linha 1 entra no início; a linha k entra na batida {k-1}... ou espaçada se não houver batidas.
 */
export const Gancho = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u, A, W} = useKit();
  const linhas = props.linhas || [];
  const larg = W - A.left - A.right;
  return (
    <Area centro style={{alignItems: 'center'}}>
      <Tag>{props.tag}</Tag>
      {linhas.map((l, i) => {
        const em = i === 0 ? 4 : beat(beats, i, 4 + i * 22);
        const p = spr(f, fps, em);
        const grande = i === 0;
        const size = grande ? caber(l, larg, 260 * u, 0.5) : caber(l, larg, 130 * u, 0.55);
        return (
          <div key={i} style={{fontFamily: grande ? SERIF : SANS, fontWeight: grande ? 400 : 800, fontSize: size, lineHeight: 1.05,
            color: tema.texto, textAlign: 'center', marginTop: i ? 26 * u : 0, opacity: ease(f, em, em + 8),
            transform: `translateY(${(1 - p) * 40}px) scale(${0.85 + 0.15 * p})`}}>
            <Rich texto={l} riscoEm={em + 10} />
          </div>
        );
      })}
    </Area>
  );
};

/**
 * titulo — etiqueta + título grande (palavra por palavra) + subtítulo na batida {1}.
 * props: { tag?, titulo, sub? }
 */
export const Titulo = ({props, beats}) => {
  const f = useCurrentFrame();
  const {tema, u} = useKit();
  const sb = beat(beats, 1, 30);
  return (
    <Area centro style={{alignItems: 'flex-start'}}>
      <Tag>{props.tag}</Tag>
      <div style={{fontFamily: SERIF, fontSize: (props.tamanho || 120) * u, lineHeight: 1.04, color: tema.texto}}>
        <Kinetic texto={props.titulo} inicio={6} />
      </div>
      {props.sub && (
        <div style={{marginTop: 36 * u, fontFamily: SANS, fontWeight: 500, fontSize: 46 * u, lineHeight: 1.3, color: tema.suave,
          opacity: ease(f, sb, sb + 12), transform: `translateY(${ease(f, sb, sb + 12, 20, 0)}px)`}}>
          <Rich texto={props.sub} />
        </div>
      )}
    </Area>
  );
};

/**
 * citacao — cartão com trecho de lei/decisão; o trecho em destaque é "marcado" na batida {1}.
 * props: { tag?, ref: "Art. 219, CPC", texto: "...", destaque: "somente os dias úteis" }
 */
export const Citacao = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u} = useKit();
  const mb = beat(beats, 1, 40);
  const p = spr(f, fps, 4);
  const tem = props.destaque && String(props.texto).includes(props.destaque);
  const [a, b] = tem ? String(props.texto).split(props.destaque) : [props.texto, null];
  const k = ease(f, mb, mb + 18);
  return (
    <Area centro>
      <Tag>{props.tag}</Tag>
      <div style={{background: `${tema.fundo2}EE`, border: `2px solid ${tema.destaque}55`, borderRadius: 36 * u, padding: `${56 * u}px ${52 * u}px`,
        transform: `translateY(${(1 - p) * 60}px)`, opacity: p, boxShadow: '0 30px 80px rgba(0,0,0,.45)'}}>
        <L.Quote size={64 * u} color={tema.destaque} />
        <div style={{fontFamily: SERIF, fontSize: (props.tamanho || 66) * u, lineHeight: 1.25, color: tema.texto, marginTop: 18 * u}}>
          {a}
          {tem && (
            <span style={{backgroundImage: `linear-gradient(${tema.destaque}, ${tema.destaque})`, backgroundRepeat: 'no-repeat',
              backgroundSize: `${k * 100}% 100%`, color: k > 0.5 ? tema.fundo : tema.texto, padding: '0 6px', borderRadius: 6}}>
              {props.destaque}
            </span>
          )}
          {b}
        </div>
        <div style={{marginTop: 30 * u, fontFamily: SANS, fontWeight: 700, fontSize: 36 * u, color: tema.destaque}}>— {props.ref}</div>
      </div>
    </Area>
  );
};

const ICONES_CTA = {salvar: L.Bookmark, seguir: L.UserPlus, compartilhar: L.Send, comentar: L.MessageCircle, link: L.Link};

/**
 * cta — chamada final. props: { titulo: "Salve pra não perder prazo", sub?, icone: salvar|seguir|compartilhar|comentar|link }
 */
export const Cta = ({props}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u, marca} = useKit();
  const Ic = ICONES_CTA[props.icone || 'salvar'] || L.Bookmark;
  const p = spr(f, fps, 2, {damping: 9, stiffness: 160});
  const pulse = 1 + 0.05 * Math.sin(f / 4.5) * ease(f, 24, 34);
  return (
    <Area centro style={{alignItems: 'center'}}>
      <div style={{width: 230 * u, height: 230 * u, borderRadius: '50%', background: tema.destaque, display: 'flex', alignItems: 'center',
        justifyContent: 'center', transform: `scale(${p * pulse})`, boxShadow: `0 0 ${80 * u}px ${tema.destaque}66`}}>
        <Ic size={120 * u} color={tema.fundo} strokeWidth={2.4} fill={props.icone === 'salvar' || !props.icone ? tema.fundo : 'none'} />
      </div>
      <div style={{marginTop: 64 * u, fontFamily: SERIF, fontSize: (props.tamanho || 112) * u, lineHeight: 1.05, textAlign: 'center', color: tema.texto}}>
        <Kinetic texto={props.titulo} inicio={8} />
      </div>
      {props.sub && <div style={{marginTop: 26 * u, fontFamily: SANS, fontSize: 48 * u, lineHeight: 1.3, textAlign: 'center', color: tema.suave, opacity: ease(f, 26, 38)}}><Rich texto={props.sub} /></div>}
      {marca && <div style={{marginTop: 40 * u, fontFamily: SANS, fontWeight: 700, fontSize: 46 * u, color: tema.destaque, opacity: ease(f, 32, 46)}}>{marca}</div>}
    </Area>
  );
};
