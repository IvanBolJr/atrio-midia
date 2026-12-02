import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';
import exemplo from '../public/exemplo-prazo/timeline.json';

// O vídeo inteiro vem do timeline.json gerado por scripts/montar.py.
// Studio:  npx remotion studio --props=public/NOME/timeline.json
export const Root = () => (
  <Composition
    id="Video"
    component={Video}
    defaultProps={exemplo}
    calculateMetadata={({props}) => ({durationInFrames: props.total, fps: props.fps, width: props.width, height: props.height})}
    durationInFrames={exemplo.total}
    fps={exemplo.fps}
    width={exemplo.width}
    height={exemplo.height}
  />
);
