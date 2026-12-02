import React, {useMemo} from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {TransitionSeries, linearTiming, springTiming} from '@remotion/transitions';
import {slide} from '@remotion/transitions/slide';
import {fade} from '@remotion/transitions/fade';
import {wipe} from '@remotion/transitions/wipe';
import {flip} from '@remotion/transitions/flip';
import {pushCut} from '@remotion/transitions/push-cut';
import {Ctx, areas} from './lib';
import {Fundo} from './comp/Fundo';
import {Legendas} from './comp/Legendas';
import {CENAS} from './cenas';

const DIRS = ['from-right', 'from-bottom', 'from-left', 'from-bottom'];
const apresentacao = (nome, i, cor) => {
  if (nome === 'fade') return fade();
  if (nome === 'wipe') return wipe({direction: DIRS[i % 4]});
  if (nome === 'flip') return flip({direction: DIRS[i % 4]});
  if (nome === 'pushcut') return pushCut({flashColor: cor, flashOpacity: 0.25, incomingStartScale: 1.06, incomingEndScale: 1});
  return slide({direction: DIRS[i % 4]});
};

/** Trilha que abaixa sozinha quando há voz (ducking). */
const useVolumeTrilha = (palavras, vol, fps) =>
  useMemo(() => {
    const ivs = [];
    palavras.forEach((p) => {
      const last = ivs[ivs.length - 1];
      if (last && p.s - last[1] < 0.5) last[1] = p.e;
      else ivs.push([p.s, p.e]);
    });
    return (fr) => {
      const t = fr / fps;
      let d = 1e9;
      for (const [a, b] of ivs) {
        if (t >= a - 0.15 && t <= b + 0.15) return vol * 0.32;
        d = Math.min(d, Math.abs(t - a), Math.abs(t - b));
      }
      return interpolate(d, [0.15, 0.6], [vol * 0.32, vol], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
    };
  }, [palavras, vol, fps]);

export const Video = (tl) => {
  const f = useCurrentFrame();
  const {fps, width: W, height: H, durationInFrames} = useVideoConfig();
  const u = Math.min(W, H) / 1080;
  const kit = {tema: tl.tema, formato: tl.formato, u, W, H, A: areas(tl.formato, W, H, tl.anuncio), marca: tl.marca};
  const volTrilha = useVolumeTrilha(tl.palavras || [], tl.musicaVol ?? 0.3, fps);
  const fimFade = interpolate(f, [durationInFrames - 12, durationInFrames - 1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  const itens = [];
  tl.cenas.forEach((c, i) => {
    const Cena = CENAS[c.tipo];
    if (i > 0 && tl.T > 0)
      itens.push(
        <TransitionSeries.Transition key={`t${i}`} presentation={apresentacao(tl.transicao, i, tl.tema.destaque)}
          timing={tl.transicao === 'fade' ? linearTiming({durationInFrames: tl.T}) : springTiming({durationInFrames: tl.T, config: {damping: 200}})} />,
      );
    itens.push(
      <TransitionSeries.Sequence key={`c${i}`} durationInFrames={c.dur} name={`${i} ${c.tipo}`}>
        <AbsoluteFill style={c.fundo ? {background: c.fundo} : undefined}>
          {Cena ? <Cena props={c.props || {}} beats={c.beats} dur={c.dur} /> : <div style={{color: 'red', fontSize: 60}}>Tipo de cena desconhecido: {c.tipo}</div>}
        </AbsoluteFill>
      </TransitionSeries.Sequence>,
    );
  });

  return (
    <Ctx.Provider value={kit}>
      <AbsoluteFill style={{background: tl.tema.fundo}}>
        <AbsoluteFill style={{opacity: fimFade}}>
          <Fundo />
          <TransitionSeries>{itens}</TransitionSeries>
          {tl.legendas && <Legendas palavras={tl.palavras || []} />}
        </AbsoluteFill>
        {tl.barra && <div style={{position: 'absolute', top: 0, left: 0, height: 8 * u, background: tl.tema.destaque, width: `${(f / durationInFrames) * 100}%`}} />}
      </AbsoluteFill>
      {tl.musica && <Audio src={staticFile(tl.musica)} volume={volTrilha} />}
      {tl.cenas.map((c, i) => c.voz && (
        <Sequence key={`v${i}`} from={c.inicio + c.vozQ} name={`voz ${i}`}><Audio src={staticFile(c.voz)} /></Sequence>
      ))}
      {(tl.sfx || []).map((s, i) => (
        <Sequence key={`s${i}`} from={s.q} durationInFrames={Math.round(fps * 2)} name={`sfx ${s.src}`}><Audio src={staticFile(s.src)} volume={s.vol} /></Sequence>
      ))}
    </Ctx.Provider>
  );
};
