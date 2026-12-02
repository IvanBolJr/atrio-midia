import React from 'react';
import {useCurrentFrame, useVideoConfig, Easing} from 'remotion';
import {useKit, Area, Tag, Kinetic, Rich, ease, spr, beat, caber, SERIF, SANS} from '../lib';

const fmt = (v, dec) => v.toLocaleString('pt-BR', {minimumFractionDigits: dec, maximumFractionDigits: dec});

/**
 * numero — número grande que conta de 0 até o valor a partir da batida {1}.
 * props: { tag?, valor: 15, prefixo?: "R$ ", sufixo?: "%", decimais?: 0, rotulo: "dias úteis", duracao?: 1.2 }
 */
export const Numero = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u, A, W} = useKit();
  const em = beat(beats, 1, 8);
  const texto = `${props.prefixo || ''}${fmt(props.valor || 0, props.decimais || 0)}${props.sufixo || ''}`;
  const size = caber(texto, W - A.left - A.right, (props.tamanho || 260) * u, 0.55);
  const k = ease(f, em, em + (props.duracao || 1.2) * fps, 0, 1, Easing.out(Easing.exp));
  const v = (props.de || 0) + ((props.valor || 0) - (props.de || 0)) * k;
  const s = spr(f, fps, em + (props.duracao || 1.2) * fps - 4, {damping: 8, stiffness: 200});
  return (
    <Area centro style={{alignItems: 'center'}}>
      <Tag>{props.tag}</Tag>
      <div style={{fontFamily: SERIF, fontSize: size, lineHeight: 1, color: tema.destaque, fontVariantNumeric: 'tabular-nums',
        transform: `scale(${1 + 0.06 * Math.sin(s * Math.PI)})`, opacity: ease(f, em - 6, em + 4)}}>
        {props.prefixo || ''}{fmt(v, props.decimais || 0)}{props.sufixo || ''}
      </div>
      {props.rotulo && (
        <div style={{marginTop: 24 * u, fontFamily: SANS, fontWeight: 700, fontSize: 56 * u, color: tema.texto, textAlign: 'center'}}>
          <Kinetic texto={props.rotulo} inicio={em + 8} />
        </div>
      )}
    </Area>
  );
};

/**
 * grafico — barras horizontais que crescem a partir da batida {1}.
 * props: { tag?, titulo?, barras: [{rotulo, valor, destaque?}], sufixo?, prefixo? }
 */
export const Grafico = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u} = useKit();
  const bs = props.barras || [];
  const max = Math.max(...bs.map((b) => b.valor), 1);
  const em = beat(beats, 1, 24);
  return (
    <Area centro>
      <Tag>{props.tag}</Tag>
      {props.titulo && <div style={{fontFamily: SERIF, fontSize: 100 * u, color: tema.texto, marginBottom: 50 * u, lineHeight: 1.05}}><Kinetic texto={props.titulo} inicio={4} /></div>}
      {bs.map((b, i) => {
        const d = em + i * 6;
        const k = ease(f, d, d + 26, 0, 1, Easing.out(Easing.quad));
        const cor = b.destaque ? tema.destaque : tema.suave;
        return (
          <div key={i} style={{marginBottom: 30 * u}}>
            <div style={{display: 'flex', justifyContent: 'space-between', fontFamily: SANS, fontWeight: 700, fontSize: 46 * u,
              color: b.destaque ? tema.texto : tema.suave, marginBottom: 10 * u, opacity: ease(f, d - 6, d + 4)}}>
              <span><Rich texto={b.rotulo} /></span>
              <span style={{fontVariantNumeric: 'tabular-nums'}}>{props.prefixo || ''}{fmt(b.valor * k, props.decimais || 0)}{props.sufixo || ''}</span>
            </div>
            <div style={{height: 46 * u, borderRadius: 99, background: `${tema.suave}22`}}>
              <div style={{height: '100%', width: `${(b.valor / max) * 100 * k}%`, borderRadius: 99, background: cor}} />
            </div>
          </div>
        );
      })}
    </Area>
  );
};

const ESTILO_DIA = (tema) => ({
  util: {bg: tema.destaque, fg: tema.fundo},
  fora: {bg: `${tema.suave}22`, fg: `${tema.suave}88`},
  neutro: {bg: `${tema.suave}22`, fg: tema.texto},
  inicio: {bg: 'transparent', fg: tema.texto},
  fim: {bg: tema.alerta, fg: '#fff'},
});

/**
 * calendario — fileiras de dias; a contagem começa na batida {1} e anda um dia a cada `passo` quadros.
 * props: { tag?, titulo?, rotulo?, passo?: 12, porLinha?: 8,
 *          dias: [{l: "S", estado: "inicio"|"util"|"fora"|"fim"|"neutro", n?: 1, nota?: "intimação"}] }
 */
export const Calendario = ({props, beats}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const {tema, u, A, W} = useKit();
  const dias = props.dias || [];
  const porLinha = props.porLinha || Math.min(8, dias.length);
  const gap = 10 * u;
  const cw = Math.min(150 * u, (W - A.left - A.right - gap * (porLinha - 1)) / porLinha);
  const t0 = beat(beats, 1, 40);
  const passo = props.passo || 12;
  const E = ESTILO_DIA(tema);
  const linhas = [];
  for (let i = 0; i < dias.length; i += porLinha) linhas.push(dias.slice(i, i + porLinha));
  return (
    <Area centro>
      <Tag>{props.tag}</Tag>
      {props.titulo && <div style={{alignSelf: 'stretch', fontFamily: SERIF, fontSize: 100 * u, lineHeight: 1.05, color: tema.texto, marginBottom: 44 * u}}><Kinetic texto={props.titulo} inicio={4} /></div>}
      {props.rotulo && <div style={{alignSelf: 'stretch', fontFamily: SANS, fontWeight: 600, fontSize: 44 * u, color: tema.suave, marginBottom: 24 * u, opacity: ease(f, t0 - 20, t0 - 6)}}><Rich texto={props.rotulo} /></div>}
      {linhas.map((ln, li) => (
        <div key={li} style={{display: 'flex', gap, marginBottom: 74 * u, alignSelf: 'flex-start'}}>
          {ln.map((d, j) => {
            const i = li * porLinha + j;
            const ap = spr(f, fps, 6 + i * 2);
            const decidido = f >= t0 + i * passo;
            const est = d.estado === 'inicio' ? 'inicio' : decidido ? d.estado || 'util' : 'neutro';
            const c = E[est] || E.neutro;
            const pulse = decidido ? spr(f, fps, t0 + i * passo, {damping: 10, stiffness: 220}) : 0;
            return (
              <div key={j} style={{width: cw, height: cw * 1.22, borderRadius: 20 * u, background: c.bg, color: c.fg, position: 'relative',
                border: est === 'inicio' ? `${4 * u}px dashed ${tema.suave}` : 'none', boxSizing: 'border-box', display: 'flex', flexDirection: 'column',
                alignItems: 'center', justifyContent: 'center', fontFamily: SANS, opacity: ap,
                transform: `scale(${ap * (1 + 0.08 * Math.sin(pulse * Math.PI))})`}}>
                <div style={{fontWeight: 800, fontSize: cw * 0.42}}>{d.l}</div>
                {d.n != null && decidido && <div style={{fontWeight: 700, fontSize: cw * 0.26}}>{d.n}</div>}
                {est === 'fora' && <div style={{position: 'absolute', width: '70%', height: 5 * u, background: c.fg, transform: 'rotate(-45deg)', borderRadius: 3}} />}
                {d.nota && (est === 'inicio' || decidido) && (
                  <div style={{position: 'absolute', top: cw * 1.22 + 12 * u, left: '50%', transform: 'translateX(-50%)', fontSize: 30 * u, fontWeight: 600, color: tema.suave, whiteSpace: 'nowrap'}}>{d.nota}</div>
                )}
              </div>
            );
          })}
        </div>
      ))}
      {props.rodape && <div style={{alignSelf: 'stretch', fontFamily: SANS, fontSize: 32 * u, lineHeight: 1.3, color: tema.suave, opacity: ease(f, t0, t0 + 20)}}>{props.rodape}</div>}
    </Area>
  );
};
