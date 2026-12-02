# Fábrica de vídeos (Remotion + narração pt-BR)

Vídeos animados com narração, legenda palavra por palavra, trilha e efeitos, feitos por código.

## Começar (no Claude Code)
1. Descompacte esta pasta (ex.: `C:\Users\<você>\video-kit`).
2. Abra o Claude Code nela e diga: **"Instale o projeto seguindo o CLAUDE.md e renderize o exemplo."**
3. Depois é só pedir: **"Faça um reel de 30 s sobre <tema> para o @atriojur."**

O `CLAUDE.md` ensina o Claude Code a escrever o roteiro, conferir quadros e voz, e renderizar.

## Pastas
- `roteiros/` — um JSON por vídeo (o que é falado e o que aparece)
- `src/` — o visual (cenas em `src/cenas/`, legendas e fundo em `src/comp/`)
- `scripts/` — montar (voz/tempos/trilha), conferir (quadros + Whisper), renderizar, musica
- `public/sfx/` — efeitos sonoros CC0 (Kenney) e sintetizados
- `saida/` — vídeos prontos, capas e folhas de quadros

Licenças: Remotion é gratuito para pessoa física e empresas com até 3 funcionários.
Kokoro (Apache 2.0) e efeitos Kenney (CC0) liberados para uso comercial.
