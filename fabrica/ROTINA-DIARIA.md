# Rotina diária do @atriojur (Reel automático)

Execução: todo dia, sozinha, sem aprovação do Ivan (decisão dele em 02/12/2026). Permanente até ele mandar parar.

## Passos
1. Clone/atualize `IvanBolJr/atrio-midia` (add_repo com acesso push). Leia `CLAUDE.md` do repositório (regras de conteúdo) e `fabrica/historico.json` (temas já feitos: não repetir).
2. Cota: `getScheduledPosts` (blogId 7404846, mês corrente, America/Sao_Paulo). Conte posts do Instagram com `draft:false` (publicados + pendentes). Plano gratuito = 20 publicados/mês, agora só Reels (carrosséis cancelados em 06/12/2026; os que sobraram ficam como rascunho e nunca devem ser publicados). Ritmo: segunda, quarta, quinta, sexta e sábado, publicando às 10:07 (terça e domingo têm menos acesso e ficam de fora; sem Reel em 25/12 e 01/01). Se já houver 20 no mês, NÃO agende; avise o Ivan em 2 linhas. Rascunhos (`draft:true`) não contam.
3. Se já existe Reel agendado/publicado para hoje, pare.
4. Tema: pesquise o que está em alta no Direito (STJ Informativo, STF notícias, Planalto/leis novas, prazos do mês). Priorize o que importa para advogados (público do perfil) e estudantes. Escolha tema com fonte primária. Verifique cada número, prazo e artigo na fonte (planalto.gov.br, site do tribunal). Sem fonte verificada, troque de tema.
5. Roteiro JSON em `fabrica/roteiros/AAAA-MM-DD-slug.json` (modelo: `exemplo-prazo.json` e o do Tema 1180). 25 a 45 s, 4 a 5 cenas, gancho nos 2 primeiros segundos, termina em CTA de salvar. Não use citação entre aspas se não tiver o texto literal; use "Síntese da tese".
6. Instale: `cd fabrica && npm ci && pip install -r requirements.txt --break-system-packages`; modelos Kokoro completo (kokoro-v1.0.onnx, 325 MB, e voices.bin) baixam sozinhos na primeira execução do montar.py, das releases do kokoro-onnx no GitHub, para `fabrica/modelos/`. Voz padrão aprovada pelo Ivan: pm_santa. Render em qualidade máxima (PNG, crf 12): leva uns 7 minutos.
7. `python3 scripts/montar.py ...`, `python3 scripts/conferir.py ... --whisper` (olhar o JPG de quadros: nada fora do retângulo verde, nada cortado), corrigir, `python3 scripts/renderizar.py ...` (uma vez; ele roda o `scripts/qa.py` no fim). Se o QA reprovar, corrija o problema apontado e renderize de novo; se reprovar de novo, NÃO publique e avise o Ivan.
8. Copie `saida/<slug>.mp4` e `-capa.jpg` para `reels/`, atualize `fabrica/historico.json`, commit e push na `main`. Confirme que a URL raw responde 200 antes de agendar.
9. `createScheduledPost`: blogId 7404846, Instagram REEL, `videoThumbnailUrl` = capa, `isAiGenerated:true`, data hoje às 10:07 (se já passou das 9:45, agende para daqui a 20 minutos) America/Sao_Paulo, autoPublish true, draft false. Hashtags em `firstCommentText`.
10. Aviso ao Ivan em 2 linhas: tema, hora, quantos posts restam na cota.

## Visual
Tema padrão = marca Átrio (grafite #23282F/#2D333B, coral #E4572E), definido em `TEMA_PADRAO` no `scripts/montar.py`. Autorizado pelo Ivan em 02/12/2026. Não volte ao dourado sem ele pedir.

## Regras de conteúdo (não negociáveis)
Sem emoji. Sem "você sabia?". Sem promessa de resultado, depoimento, "o melhor", "garantido". Sem comparar concorrentes. Sem captar cliente (público: advogados). Jurisprudência só com tema e número do recurso. Legenda: gancho na linha 1, termina com pergunta ou "salve". A marca não mostra nome, rosto nem cidade do Ivan. Reel nunca é feito de slides de carrossel.

## Testado do zero em 02/12/2026
Clone limpo, `npm ci`, `pip install`, download dos modelos, montar, renderizar e QA funcionaram ponta a ponta (cerca de 7 min de render). Se o Chrome do Remotion não for encontrado, o `renderizar.py` usa o que o Remotion baixa sozinho.

## Falhas
Se algo falhar (render, rede, cota), não publique nada incompleto: registre o motivo em `fabrica/historico.json` (campo "erro") e avise o Ivan. Na falha, tente de novo uma vez com tema mais simples.
