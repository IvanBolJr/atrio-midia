import React from 'react';
import {Composition} from 'remotion';
import {Video} from './Video';

// O vídeo inteiro vem do timeline.json gerado por scripts/montar.py (passado em --props).
// Studio:  npx remotion studio --props=public/NOME/timeline.json
// Estes valores só servem de base: calculateMetadata troca tudo pelos dados do timeline.
const base = {total: 90, fps: 30, width: 1080, height: 1920};

export const Root = () => (
  <Composition
    id="Video"
    component={Video}
    defaultProps={base}
    calculateMetadata={({props}) => ({durationInFrames: props.total, fps: props.fps, width: props.width, height: props.height})}
    durationInFrames={base.total}
    fps={base.fps}
    width={base.width}
    height={base.height}
  />
);
