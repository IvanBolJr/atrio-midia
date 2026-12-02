import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {useKit, Area, Tag, Kinetic, Rich, ease, spr, beat, SERIF, SANS} from '../lib';

const src = (s) => (/^https?:/.test(s) ? s : staticFile(s));

/**
 * imagem — foto/print em tela cheia com zoom lento (Ken Burns) e título por cima.
 * props: { src: "minhas-imagens/foto.jpg" (dentro de public/), titulo?, sub?, zoom?: "in"|"out", escurecer?: 0.55 }
 */
export const Imagem = ({props, dur}) => {
  const f = useCurrentFrame();
  const {tema, u} = useKit();
  const z = props.zoom === 'out' ? interpolate(f, [0, dur], [1.18, 1.02]) : interpolate(f, [0, dur], [1.02, 1.18]);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{overflow: 'hidden'}}>
        <Img src={src(props.src)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${z})`}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: `linear-gradient(180deg, rgba(0,0,0,${props.escurecer ?? 0.55}) 0%, rgba(0,0,0,.2) 45%, rgba(0,0,0,${props.escurecer ?? 0.55}) 100%)`}} />
      <Area style={{justifyContent: 'flex-start'}}>
        <Tag>{props.tag}</Tag>
        {props.titulo && <div style={{fontFamily: SERIF, fontSize: (props.tamanho || 100) * u, lineHeight: 1.05, color: '#fff', textShadow: '0 8px 30px rgba(0,0,0,.6)'}}><Kinetic texto={props.titulo} inicio={6} /></div>}
        {props.sub && <div style={{marginTop: 24 * u, fontFamily: SANS, fontWeight: 600, fontSize: 44 * u, color: tema.texto, opacity: ease(f, 24, 36)}}><Rich texto={props.sub} /></div>}
      </Area>
    </AbsoluteFill>
  );
};

/**
 * celular — moldura de celular com um print (tela do app) que rola devagar a partir da batida {1}.
 * props: { src: "prints/tela.png", titulo?, rolar?: 0.4 (fração da altura do print a rolar) }
 */
export const Celular = ({props, beats, dur}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u, formato} = useKit();
  const p = spr(f, fps, 4, {damping: 15, stiffness: 120});
  const r0 = beat(beats, 1, 30);
  const rolar = ease(f, r0, dur - 10, 0, props.rolar ?? 0.4);
  const h = formato === 'vertical' ? (props.titulo ? 820 : 960) * u : 760 * u;
  const w = h * 0.49;
  return (
    <Area centro style={{alignItems: 'center'}}>
      <Tag>{props.tag}</Tag>
      {props.titulo && <div style={{fontFamily: SERIF, fontSize: 76 * u, color: tema.texto, textAlign: 'center', marginBottom: 34 * u, lineHeight: 1.05}}><Kinetic texto={props.titulo} inicio={6} /></div>}
      <div style={{width: w, height: h, borderRadius: 56 * u, background: '#0a0a0a', padding: 14 * u, boxShadow: `0 40px 90px rgba(0,0,0,.6), 0 0 0 ${3 * u}px #2a2f3a`,
        transform: `translateY(${(1 - p) * 300}px) rotate(${(1 - p) * -8}deg)`}}>
        <div style={{width: '100%', height: '100%', borderRadius: 44 * u, overflow: 'hidden', position: 'relative', background: '#fff'}}>
          <Img src={src(props.src)} style={{width: '100%', position: 'absolute', top: 0, transform: `translateY(${-rolar * 100}%)`}} />
          <div style={{position: 'absolute', top: 12 * u, left: '50%', transform: 'translateX(-50%)', width: 110 * u, height: 30 * u, borderRadius: 99, background: '#0a0a0a'}} />
        </div>
      </div>
    </Area>
  );
};
