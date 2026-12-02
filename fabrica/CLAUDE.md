# Fábrica de vídeos — instruções para o Claude Code

Este projeto transforma um **roteiro em JSON** num vídeo pronto (MP4) com animação (Remotion/React),
narração em pt-BR, legendas sincronizadas palavra por palavra, trilha original, efeitos sonoros e
volume no padrão das redes. O dono é o Ivan (Direito/UFN, perfis @atriojur, apps Átrio e Diurna).
Responda sempre em português, com mensagens curtas.

## Fluxo de trabalho (siga nesta ordem)

1. **Roteiro**: crie `roteiros/<nome>.json` (modelo: `roteiros/exemplo-prazo.json`). Escreva a fala
   como deve aparecer na legenda (números em algarismos, "art. 219"); a pronúncia é automática.
2. **Montar**: `python scripts/montar.py roteiros/<nome>.json`
   gera a narração, os tempos das palavras, as batidas, a trilha e `public/<nome>/timeline.json`.
3. **Conferir**: `python scripts/conferir.py public/<nome>/timeline.json roteiros/<nome>.json --whisper`
   - abra `saida/<nome>-quadros.jpg` e olhe cada quadro (texto cortado, sobreposto ou fora do
     retângulo verde = corrigir antes de renderizar);
   - leia o relatório da voz: palavra não reconhecida → acrescente em `"pronuncia"`;
     batida "CONFERIR" → mova a marca `{n}` ou reescreva a frase.
4. **Prévia (opcional)**: `npx remotion studio --props=public/<nome>/timeline.json`
5. **Render**: `python scripts/renderizar.py public/<nome>/timeline.json` (use `--rascunho` para testar rápido)
   → `saida/<nome>.mp4` + `saida/<nome>-capa.jpg`. No fim o `scripts/qa.py` confere resolução, 30 fps, h264/aac, duração, volume (-14 LUFS), pico, silêncio e capa; se reprovar, corrija e renderize de novo antes de publicar.
6. Depois de entregar, apague `public/<nome>/` se não for mais editar (são arquivos grandes).

Só renderize o vídeo completo uma vez por pedido: ajuste tudo nos quadros-chave antes.

## Roteiro (campos)

```json
{
  "slug": "nome-do-video",
  "formato": "vertical",            // vertical 1080x1920 | horizontal 1920x1080 | quadrado | feed (1080x1350)
  "anuncio": false,                 // true = zona segura de anúncio (base 670px livre)
  "voz": {"motor": "auto", "edge": "pt-BR-AntonioNeural", "kokoro": "pm_santa", "velocidade": 1.05},
  "musica": {"estilo": "calmo", "volume": 0.3},   // calmo | energico | serio | nenhuma | {"arquivo": "musicas/x.mp3"}
  "transicao": "slide",             // slide | fade | wipe | flip | pushcut | nenhuma
  "marca": "@atriojur",
  "legendas": true,
  "pronuncia": {"Diurna": "Diúrna"},
  "cenas": [ {"tipo": "...", "fala": "...", "props": {...}, "sfx": [{"som": "pop", "em": 1}], "pausa": 0.6} ]
}
```

**Batidas**: escreva `{1}`, `{2}`... na fala, logo antes da palavra em que algo deve aparecer
(ex.: `"Ficam de fora: {1}sábados, {2}feriados"`). Cada tipo de cena usa as batidas para
revelar seus elementos no exato momento da fala. Prefira pôr batidas depois de pontuação.

**Marcação de texto nos props**: `*destaque*` (cor de destaque), `!alerta!` (vermelho), `~riscado~`.

### Tipos de cena (`src/cenas/`)

| tipo | props principais | batidas |
|---|---|---|
| gancho | linhas: ["15 dias de prazo", "~corridos~", "*úteis.*"] | linha 2 em {1}, linha 3 em {2}... |
| titulo | tag, titulo, sub | sub em {1} |
| citacao | tag, ref, texto, destaque (trecho a marcar) | marca-texto em {1} |
| lista | tag, titulo, itens[], icone (check, x, numero ou nome Lucide) | item n em {n} |
| passos | tag, titulo, passos[{titulo, texto}] | passo n em {n} |
| comparacao | titulo, esquerda{titulo, itens}, direita{titulo, itens} | esquerda {1}, direita {2} |
| numero | tag, valor, prefixo, sufixo, decimais, rotulo | contagem começa em {1} |
| grafico | tag, titulo, barras[{rotulo, valor, destaque}], sufixo | barras crescem em {1} |
| calendario | tag, titulo, rotulo, dias[{l, estado, n, nota}], passo, rodape | contagem começa em {1} |
| imagem | src (arquivo em public/), titulo, sub, zoom in/out | — |
| celular | src (print da tela), titulo, rolar | rolagem começa em {1} |
| cta | titulo, sub, icone (salvar, seguir, compartilhar, comentar, link) | — |

Estados do calendário: inicio (tracejado), util, fora (riscado), fim (vermelho), neutro.
Para um tipo novo: crie o componente em `src/cenas/`, registre em `src/cenas/index.jsx`, use
`useKit()` (tema, escala `u`, área segura `A`) e `beat(beats, n, padrao)`.

Efeitos sonoros (`public/sfx/`, CC0 Kenney + sintetizados): whoosh, riser, pop, click, ding, tick,
select, pluck, toggle, glass, erro. Já entram sozinhos: whoosh nas transições, pop/tick nas batidas
de listas e calendários, ding no CTA. Desligue com `"sfx_auto": false`.

## Regras de qualidade (não negociáveis)

- **Zona segura (Reels/TikTok/Shorts)**: nada importante nos 270px do topo nem nos ~480px da base
  (670px em anúncio); trilho de botões à direita. O componente `Area` já respeita isso. Nunca
  posicione texto com `position:absolute` fora de `Area`.
- **Gancho nos 2 primeiros segundos**; uma ideia por cena; cenas de 3 a 9 s; vídeo de 20 a 45 s.
- **Fatos verificados**: em conteúdo jurídico, cite o dispositivo certo e confira o texto da lei
  (planalto.gov.br). Nada de número, prazo ou valor inventado. Simplificação → rodapé avisando.
- **Sem marcas, personagens ou músicas de terceiros.** Trilha só a gerada ou arquivo livre de direitos.
- **Áudio final em -14 LUFS** (o `renderizar.py` faz). Legenda sempre ligada (a maioria assiste sem som).
- Animações sempre com `useCurrentFrame()`; nunca CSS animation, setTimeout ou Math.random() sem semente.
- Use as skills oficiais do Remotion (instaladas com `npx remotion skills add`) para recursos avançados
  (transições, 3D, Lottie, gráficos, vídeo de fundo).

## Vozes

- `auto`: tenta as vozes neurais da Microsoft (edge-tts, gratuitas, precisam de internet; dão o
  tempo exato de cada palavra) e cai para o Kokoro (offline) se falhar.
- Microsoft pt-BR: `pt-BR-AntonioNeural`, `pt-BR-FranciscaNeural`, `pt-BR-ThalitaMultilingualNeural`
  (lista completa: `edge-tts --list-voices | findstr pt-BR`).
- Kokoro pt-BR (modelo completo fp32, escolha do Ivan: `pm_santa`): `pm_alex`, `pm_santa` (masculinas), `pf_dora` (feminina).
- **Voz do próprio Ivan**: grave cada cena no celular, salve como `gravacoes/<nome>/cena0.m4a`,
  `cena1.m4a`... e use `"voz": {"motor": "gravacao"}`. A fala do roteiro precisa ser exatamente o
  que foi dito (é ela que vira a legenda).

## Instalação (Windows, uma vez)

```
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
npm install
pip install -r requirements.txt
npx remotion skills add
python scripts/montar.py roteiros/exemplo-prazo.json
python scripts/renderizar.py public/exemplo-prazo/timeline.json --rascunho
```
O Remotion baixa o próprio Chrome e já traz ffmpeg; não é preciso instalar mais nada.
