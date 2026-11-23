# Auditoria de design  -  dashboard + nota metodológica

> Data: 20/11/2026 · Escopo: `frontend/index.html`, `frontend/src/{tokens.css,style.css,main.js}`,
> `frontend/docs.html` (antes `public/docs.html`), `frontend/public/brand-mark.svg`.
> Método: inspeção de código + captura renderizada em 1600×900 (tema escuro) + lentes das skills
> `brand-audit`, `brand-identity`, `brand-guidelines`, `brand-voice`.
> Não é auditoria de usabilidade com usuários. É diagnóstico de identidade, consistência e ofício visual.

## Veredito

**Não estamos no potencial máximo.** O produto tem posicionamento raro e uma nota bem escrita,
mas a interface ainda é um HUD escuro genérico  -  poderia ser de qualquer sala de situação  -  e
dashboard e documentação rodam **duas identidades visuais diferentes** a partir do mesmo repo.

Nota de saúde de marca: **21/30**. O que falta não é talento nem conteúdo: é **sistema**.

---

## Scorecard (brand-audit)

| Dimensão | Nota | Status |
| :--- | :---: | :--- |
| Clareza de posicionamento | 4/5 | Forte |
| Consistência da identidade visual | 2/5 | Precisa de trabalho |
| Consistência da mensagem | 3/5 | Em desenvolvimento |
| Voz e tom | 3/5 | Em desenvolvimento |
| Alinhamento com o público | 3/5 | Em desenvolvimento |
| Diferenciação competitiva | 4/5 | Forte |
| **Total** | **21/30** | **Em desenvolvimento** |

---

## O que já está forte

1. **A posição é inequívoca e defensável.** "Detecta e notifica a Gerência Regional, com a zona
   do plano verbatim e a incerteza declarada" é uma frase que nenhum concorrente pode copiar.
   O README, a nota e o HUD contam a mesma história.
2. **A nota metodológica tem hierarquia real.** Kicker → H1 → resumo executivo → seções numeradas,
   com sidebar fixa e figuras próprias. É documento, não landing page  -  coerente com D-011.
3. **A semântica de severidade é melhor que a média.** Símbolo + rótulo + cor (◇ ◈ ▲ ◆) e
   círculo de incerteza posicional no mapa são decisões de domínio virando linguagem visual.
4. **O mapa não finge precisão.** Raio real do pixel, anel tracejado para sinal isolado, heatmap
   perceptual. Isso é design a serviço da honestidade do dado.

---

## O que não está funcionando

### 1. Duas identidades no mesmo produto (prioridade máxima)

- **Evidência:** `docs.html` declara o próprio `:root` (`--bg:#0b1120`, `--painel:#111c35`,
  `--borda:#1e2f56`, `--texto-suave:#cbd5e1`, `--c1..--c5`) em vez de importar `tokens.css`
  (`--bg:#090e1a`, `--painel:#111a2e`, `--borda:#1f2b47`, `--mudo:#8da2c4`). São dois sistemas
  de cor, dois de tipografia, dois de espaçamento.
- **Impacto:** qualquer ajuste de marca precisa ser feito duas vezes e divergir. É a definição
  de dívida de design system. Contraria o espírito de D-005 (tokens vivem localmente, mas únicos).

### 2. A marca existe só num quadrado de 28 px

- **Evidência:** `brand-mark.svg` é um gradiente **verde** (#1f9d55 → #064e3b). Nenhum token do
  produto usa esse verde: o acento é ciano `#38bdf8`, severidade é azul/amarelo/laranja/vermelho.
  O logo aparece a 28 px no HUD (glifo de ~24 px, ilegível) e a 24 px efetivos na nota.
- **Impacto:** o único ativo proprietário da marca é o menos visível da tela. O HUD não parece
  "NGEO/IDEFLOR-Bio"; parece um template. Não há lockup institucional (NGEO · IDEFLOR-Bio ·
  Governo do Pará) em lugar nenhum.

### 3. A tipografia contratada nunca chega ao usuário

- **Evidência:** `--font-sans: "Rawline", "Inter", ...` e `--font-mono: "JetBrains Mono", ...`
  em ambos os arquivos, **sem um único `@font-face` ou `<link>`**. Se Rawline/Inter não estiverem
  instaladas na máquina, cai em Segoe UI; o mono cai em Consolas.
- **Impacto:** coordenada, FRP e horário  -  o núcleo factual do produto  -  são renderizados numa
  fonte que não foi escolhida. A "voz tipográfica" muda de máquina para máquina.

### 4. Escala tipográfica invertida entre as duas superfícies

- **Evidência:** HUD usa 9, 9.5, 10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5 px (nove tamanhos
  abaixo de 14). A nota usa 14.5 px com `text-align: justify` numa coluna de ~892 px
  (≈ 110-120 caracteres por linha).
- **Impacto:** o gestor lê o HUD em 11 px (paredão/projetor) e a nota em linha longa justificada
  (cansaço, rios de espaço). Nos dois casos o texto perde autoridade. O contraste está OK
  (~7:1 para `--mudo`), o problema é **corpo**.

### 5. Hierarquia de controles: tudo compete com tudo

- **Evidência:** a barra superior tem camadas (5 checkboxes), seletor de base, documentação,
  cadastro, tema e status, todos entre 11 e 13 px e no mesmo peso visual. No rodapé convivem
  legenda de severidade, legenda de camadas, timeline, scrubber e coordenadas.
- **Impacto:** não existe "o que importa agora". O objeto primário declarado no README
  (**fila de alertas**) perde para o ruído de chrome. Em 1600×900 o painel direito vazio ocupa
  320 px (20% da tela) com a frase "selecione um alerta, foco ou UC".

### 6. Estados vazios e de erro não foram desenhados

- **Evidência:** `main.js` grava `falha ao carregar alertas` no corpo da fila; o placeholder
  inicial é `sem dados`; o status diz `api: offline`. Três vocabulários para o mesmo estado,
  nenhum com retry, hora da última tentativa ou o que ainda está disponível.
- **Impacto:** sem backend, o produto fica mudo e sem orientação geográfica  -  o contorno do
  Pará, as UCs e os municípios vêm todos de `/api/*`. O mapa "vazio" é uma tela preta.
  Um instrumento de sala de situação precisa degradar com dignidade, não sumir.

### 7. Vocabulário oscila entre foco, evento e alerta

- **Evidência:** a nota define foco (leitura bruta) → evento consolidado → alerta (notificação),
  mas o HUD mistura: "Fila de alertas", "Unidade / Evento", filtro "localização",
  "Dentro da UC / ZA", "atinge UC". A nota diz "sinal isolado"; o HUD diz "baixa confirmação".
- **Impacto:** o público é gestor regional, não analista de dados. Se os três níveis não têm
  nome fixo, a leitura do alerta fica ambígua  -  e a ambiguidade é justamente o que D-010 quer
  eliminar.

---

## Direção de identidade (brand-identity)

**Identity strategy statement.** O NGEO é um instrumento público de precisão, não um produto de
consumo: a identidade deve comunicar **procedência, contenção e legibilidade**. Verde institucional
ancora a marca no IDEFLOR-Bio; ciano é reservado a interação; a severidade tem a própria escala
semântica. Nada decora: cada cor, ícone e número existe para reduzir dúvida em campo. O resultado
deve parecer um documento oficial que virou instrumento  -  sóbrio, verificável, sem theatrics de
startup.

### Cores  -  papéis, não gosto

| Papel | Token | Uso |
| :--- | :--- | :--- |
| Marca | `--marca-verde` `#1f9d55` / `#064e3b` | logo, filete institucional, 1 destaque por tela |
| Ação | `--acento` `#38bdf8` | links, foco, botão primário **único** |
| Superfície | `--bg`, `--painel`, `--borda` | uma única família para HUD **e** nota |
| Severidade | `--sev-*` | só em símbolo/rótulo/badge; nunca em chrome |
| Dado | `--mapa-*` | camadas cartográficas |

Regra: **verde = quem fala; ciano = o que se pode fazer; vermelho/laranja = o que está no território.**
Hoje o ciano faz os três papéis.

### Tipografia

- Carregar **Rawline** (fonte do gov.br, licença aberta) em WOFF2 self-hosted, subset latino,
  `font-display: swap`; **JetBrains Mono** idem, só para números/coordenadas.
- Escala HUD: **12 / 13 / 16 / 20** (mínimo 12; aposentar 9 e 9.5 px). Escala nota: **16 / 20 /
  28 / 36**, corpo 16/1.65, medida 68-75 caracteres, alinhado à esquerda.
- Números tabulares (`font-variant-numeric: tabular-nums`) em coordenadas, FRP, contagens e horas.

### Marca

- Lockup horizontal: símbolo + "NGEO" + "IDEFLOR-Bio" + "Governo do Pará" (uma linha no topo,
  duas no máximo), mínimo 32 px de altura do símbolo.
- Símbolo simplificado para 16-24 px (a versão detalhada atual perde o desenho interno).
- Área de respiro = altura do "N" do wordmark; nunca sobre o mapa sem container de contraste.

### Iconografia e estados

- Um único conjunto (stroke 1.5, 16/20 px). Hoje convivem glifos Unicode (◇ ◈ ▲ ◆ ‹ › ↺ ▾),
  SVG inline e texto ("Tema").
- Foco visível em **tudo** (`:focus-visible` com anel de 2 px + offset), não só borda de input.
- Alvos de toque ≥ 44 px em telas pequenas; `prefers-reduced-motion` respeitado.

---

## Recomendações priorizadas

### Imediato (1 sessão, alto impacto)

1. **Fonte única de tokens.** Mover `docs.html` para o build Vite (multi-page) e importar
   `tokens.css` + `docs.css`. Apagar o `:root` duplicado. Uma paleta, uma escala.
2. **Carregar Rawline + JetBrains Mono** (self-hosted, 2 pesos cada). Sem isso nenhuma decisão
   tipográfica vale.
3. **Piso de 12 px no HUD** e **16 px / 70 ch, sem justify** na nota. Ajustar a coluna para
   `max-width: 72ch`.
4. **Estados vazios desenhados:** `carregando` (skeleton), `sem alertas` (com "última
   atualização"), `offline` (com "tentar novamente" + hora). Um vocabulário só.
5. **Contorno do Pará empacotado** em `/public` como fallback: o mapa nunca fica sem orientação.

### Curto prazo (30-60 dias)

6. **Design system mínimo documentado** (`docs/DESIGN.md`): cor por papel, escala, espaçamento
   (4/8/12/16/24/32), raios (4/6/10), sombras, iconografia, microcopy. Base do futuro `ngeo-ds`.
7. **Recompor o chrome do HUD:** agrupar "visão" (camadas/base/tema) × "institucional"
   (docs/status) × "ação" (receber alertas). Um primário por tela. Painel direito ganha estado
   ocioso útil (contagem por severidade/UC nas últimas 24 h) em vez de vazio.
8. **Nota pronta para impressão/PDF:** `@media print` claro, A4, quebras por seção, figuras
   inteiras, cabeçalho com versão/data/autoria e bloco "como citar". É um documento científico;
   hoje imprime dark e corta figura.
9. **Legenda no mapa** (card recolhível) em vez de só no rodapé; rótulos ≥ 12 px.
10. **Acessibilidade:** `:focus-visible` global, skip link na nota, TOC móvel (`<details>`),
    `aria-live` na fila e no status.

### Estratégico

11. **Sistema de marca NGEO** (não só este app): símbolo em 3 tamanhos, lockups, paleta
    institucional, grade editorial da nota e do HUD. É o embrião do `ngeo-ds`  -  mesmo que
    D-005 mantenha os sistemas separados, a **marca** deve ser uma.
12. **Glossário vinculante** (foco → evento → alerta; sinal isolado; confiança; severidade)
    aplicado no HUD, na nota e nas notificações. Vira teste de conteúdo, não só de código.
13. **Identidade de dados:** um padrão único para número/coordenada/tempo (tabular, UTM + decimal,
    fuso America/Belem, ISO no tooltip). Hoje cada painel formata de um jeito.

---

## Critério de "potencial máximo" (design QA)

- [x] Uma única fonte de tokens entre HUD e nota; zero `:root` duplicado.
- [x] Rawline e JetBrains Mono efetivamente carregadas (verificar network, não só CSS).
- [x] Nenhum texto de interface < 12 px; corpo da nota 16 px e 60-75 ch.
- [x] Um botão primário por tela; verde/ciano/severidade com papéis distintos.
- [x] Estados `loading / vazio / erro / offline` desenhados e com retry.
- [x] Mapa legível sem backend (contorno do Pará empacotado).
- [x] Nota imprime em A4 claro, com metadados e figuras inteiras.
- [x] `:focus-visible` visível em 100% dos controles.
- [x] Glossário aplicado: foco, evento e alerta nunca se confundem.

---

## Anexo  -  deriva de tokens

| Token | HUD (`tokens.css`) | Nota (`docs.html`) |
| :--- | :--- | :--- |
| `--bg` | `#090e1a` | `#0b1120` |
| `--painel` | `#111a2e` | `#111c35` |
| `--bg-elevated` | `#0f1628` | `#162444` |
| `--borda` | `#1f2b47` | `#1e2f56` |
| `--texto` | `#e8eef7` | `#f1f5f9` |
| `--texto-suave` |  -  (não existe) | `#cbd5e1` |
| `--mudo` | `#8da2c4` | `#8da2c4` |
| `--acento` | `#38bdf8` | `#38bdf8` |
| Tipografia | 9-13,5 px | 14,5 px justificado |
| Raio | 3-7 px | 4-10 px |

---

## Status de implementação (20/11/2026)

Primeira sessão da identidade completa. Feito:

- [x] Fontes reais: Rawline 400/400i/600/700/800 + JetBrains Mono 400/700 self-hosted.
- [x] `tokens.css` como fonte única (marca, ação, superfície, tipografia, espaço, foco, sombra).
- [x] Nota migrada para o build Vite, importando `tokens.css`; `:root` duplicado eliminado.
- [x] Corpo da nota 16 px, medida 45 rem, sem `justify`; texto em 45 rem; tabelas, cards e figuras na coluna inteira.
- [x] HUD com piso de 12 px; escala 12/13/14/16/20.
- [x] Lockup institucional (símbolo + NGEO · IDEFLOR-Bio + subtítulo) e filete verde de marca.
- [x] Chrome do HUD agrupado; ação primária única; status com estado semântico.
- [x] Estados de fila (`carregando` / `vazio` / `indisponível` com hora + retry) e estado ocioso do painel.
- [x] Contorno do Pará empacotado (IBGE) + rótulo; enquadramento inicial no estado.
- [x] Legenda do mapa em card recolhível; rodapé sem duplicação de legenda.
- [x] `:focus-visible` global, `aria-live`, skip link, `prefers-reduced-motion`, TOC móvel.
- [x] Impressão A4 clara com quebras por seção, metadados e "como citar".
- [x] `docs/DESIGN.md` com o sistema e o checklist de QA.

Pendente (próximas sessões):

- [x] Texto das figuras SVG em 12 px  -  resolvido na T18: figuras 1-3 em 17-18 px autorais;
      figuras 5-6 migradas para HTML/CSS em 13-14 px.
- [x] Substituir o `<select>` de filtros por controles com contagem e estado ativo  -  concluído na T19.
- [ ] Teste de usabilidade com gestor regional (projetor e notebook de campo).
- [x] Automação de regressão visual (Playwright) para HUD e nota, claro/escuro/mobile/print  -  T20 (23/11/2026).

---

## Status de implementação (22/11/2026)  -  T17

Segunda sessão: símbolo simplificado, conjunto único de ícones e glossário do HUD.

- [x] Símbolo simplificado `frontend/public/brand-simbolo.svg` (1 caminho em vez de 5) para
      16-24 px, usado como favicon e no logo responsivo (≤ 720 px) do HUD e da nota.
- [x] Conjunto único de ícones em `frontend/src/icones.js` (traço 1,5, 24×24, 14/16/20 px):
      camadas, tema, play/pause, chevrons, atualizar, copiar, fechar, externo, buscar, mais/menos.
      Removidos os glifos soltos ‹ › ↺ ▾ ▶ × do chrome; símbolos de severidade seguem como dado.
- [x] Glossário vinculante em `frontend/src/glossario.js` + `docs/DESIGN.md` §7: foco, evento,
      alerta, sinal isolado, incerteza, severidade, confiança, abrangência.
      Corrigidos "baixa confirmação" → "sinal isolado", "Unidade / Evento" → "UC / evento",
      "localização" → "abrangência" e o placeholder "sem dados" → estado desenhado.
- [x] Header móvel: texto gerado por CSS (`nota`, 11 px) movido para o HTML em 12 px;
      botão de camadas vira ícone com `aria-label`; o primário volta a caber em 390 px.
- [x] Contrato de conteúdo em `tests/test_glossario_hud.py` (11 testes): glossário, sinônimos
      aposentados, `data-icone` válido, chrome sem glifo solto, símbolo de 1 caminho e favicon.
- [x] `npm run lint` valida `main.js`, `icones.js` e `glossario.js`.
- [x] Verificação: `pytest` 121/121, `ruff` limpo, `npm run build` OK e captura headless
      em 1600 px, 390 px (iframe, porque o Chrome headless não desce de 500 px) e nota.

---

## Status de implementação (22/11/2026)  -  T18

Terceira sessão: figuras legíveis sem perda de conteúdo científico.

- [x] **Figura 5 (cobertura) em HTML/CSS:** duas barras empilhadas com flex, rótulos e
      legendas reais em 13-14 px; as três notas de rodapé viraram `<ul class="fig-notas">`.
      Números preservados: 29 UCs, 69%/31%, 252 zonas, 96,4%/3,6%, 243 e 9.
- [x] **Figura 6 (TreeSHAP) em HTML/CSS:** cabeçalho, rótulos dos fatores, fontes e badges em
      HTML; SVG sem `viewBox` mantém apenas eixo, barras e valores em 13 px estáveis. As seis
      explicações longas viraram lista HTML com marcador na cor do fator (`--shap-pos/neg`).
      Valores preservados: `+0.537`, `+0.420`, `+0.380`, `+0.210`, `-0.180`, `+0.165`,
      `f(x) = 0.038` e `Base = 0.0037`.
- [x] **Figuras 1-3 em SVG:** corpo autoral em 17 px e títulos em 18 px (render ≥ 12 px em
      1160 px e ≥ 9 pt em A4). Rótulos reposicionados, Figura 1 com caixas mais largas,
      Figura 2 com pontos/eixos reajustados e Figura 3 com caixa ampliada.
- [x] **Mobile:** figuras 5-6 reflowam em uma coluna sem rolagem horizontal; figuras 1-3 usam
      `.fig-rolagem` (`overflow-x: auto`, `min-width: 780px`) para não reduzir o texto.
- [x] **Impressão:** rolagem removida, `break-inside: avoid` e `print-color-adjust: exact`;
      texto mínimo medido de 9,0 pt (captions) e 9,26 pt (corpo dos SVGs).
- [x] **Contrato:** `tests/test_figuras_docs.py` (10 testes) falha se houver `font-size` < 13
      em SVG de figura, se faltar o wrapper da Figura 2, se as figuras 5/6 voltarem a SVG ou
      se um número/fonte/explicação obrigatória sumir.
- [x] Verificação: `npm run lint`, `npm run build`, `pytest`, `ruff check` e
      `ruff format --check`; captura headless em 1600/1160/390 px (claro e escuro) e PDF A4.

Restava na #53 ao fim da T18:

- [x] Substituir os `<select>` de filtros do HUD por controles com contagem e estado ativo  -  T19.
- [ ] Teste de usabilidade com gestor regional (projetor e notebook de campo).
- [x] Automação de regressão visual (Playwright) para HUD e nota, claro/escuro/mobile/print  -  T20 (23/11/2026).

---

## Status de implementação (22/11/2026)  -  T19

Quarta sessão: filtros do HUD como controles de estado, com contagem facetada.

- [x] **Zero `<select>` em `.filtros`.** Restam três selects na página: `basemap`, `cad-canal`
      e `cad-severidade` (modal de cadastro). Contrato em `tests/test_filtros_hud.py`.
- [x] **Gerência em listbox/popover** com opção `todas`, contagem por regional e busca de UC
      preservada. `zoomParaGerencia(g)` continua enquadrando a regional; escolher UC sincroniza
      a gerência.
- [x] **Chips single-select** (`role="radiogroup"`, `role="radio"`, `aria-checked`) para
      severidade, abrangência e fonte; dois chips sem contagem para ordem. Opção `todas` em
      cada dimensão com contagem.
- [x] **Contagem facetada** em `frontend/src/filtros.js`: para cada dimensão, todos os outros
      filtros + janela de horas, sem aplicar a própria dimensão. Multi-fonte conta em cada
      fonte; `GOES_ABI` ≙ `NOAA_ABI_FDC`. Recalculada em `aplicarFiltros()`.
- [x] **Resumo factual** `N alertas · M focos no recorte` (soma de `n_focos`), substituindo a
      linha que duplicava a contagem de severidade.
- [x] **Carregando/offline:** grupos desabilitados e contagens em `—`; nunca `0` como se fosse
      resultado. Testado com `/api/alertas` bloqueado.
- [x] **Teclado e leitor de tela:** `Tab` entra pela opção ativa, setas mudam a opção,
      `Home`/`End` vão aos extremos, `Enter`/`Espaço` confirmam; listbox com `Esc` e devolução
      de foco. Estado ativo = borda + preenchimento + `aria-checked`.
- [x] **Layout:** 340 px, chips quebram linha, sem rolagem horizontal em 1600/1100/390 px.
      Mobile com alvos de 44 px. Header em 981-1560 px passou a recolher camadas/truncar o
      status para eliminar overflow em 1100 px.
- [x] **Testes:** `frontend/tests/filtros.test.mjs` (14 testes `node:test`), sem dependência
      nova; `tests/test_filtros_hud.py` (7 testes de contrato). Fixture local porque API/DB
      estavam offline nesta sessão; captura headless em 1600/1100/390 px nos dois temas.
- [x] **Docs:** `docs/DESIGN.md` §8 (filtros e contagem facetada) e checklist; `BUILD.md`
      com `npm test`. Verificação: `pytest` 137/137, `ruff` limpo, `npm run lint`, `npm test`
      (14/14) e `npm run build`.

Resta na #53:

- [ ] Teste de usabilidade com gestor regional (projetor e notebook de campo).

---

## Status de implementação (23/11/2026)  -  T20

Quinta sessão: o comportamento visual e funcional da T16-T19 foi congelado com Playwright.

- [x] **Infra:** `@playwright/test` + `frontend/playwright.config.js`; Chromium apenas,
      `locale pt-BR`, `timezone America/Belem`, `reducedMotion: reduce`. `webServer` sobe
      `npm run dev` em `http://127.0.0.1:5174` com `reuseExistingServer`; `vite.config.js`
      fixa `server.host = "127.0.0.1"` (o `localhost` desta máquina resolvia só IPv6).
- [x] **Dados sem DB:** `tests/e2e/fixtures/*.json` para `/api/health`, `/frescor`, `/fontes`,
      `/alertas`, `/focos`, `/ucs`, `/ucs/geojson`, `/estado/geojson`, `/municipios/geojson`,
      `/zonas/geojson` e `/risco/ucs/{id}`. Rota `/api/**` sem fixture aborta e reprova o teste.
- [x] **Rede externa bloqueada:** tiles ArcGIS/OSM recebem PNG transparente; glyphs do
      OpenFreeMap são abortados. Fallback local do contorno do Pará (`/geo/para-uf.geojson`)
      coberto por teste quando `/api/estado/geojson` falha.
- [x] **Relógio fixo:** `page.clock.setFixedTime(2026-11-20T15:00:00Z)`; recência, timeline,
      status e `recente` determinísticos sem travar o `requestAnimationFrame` do MapLibre.
- [x] **HUD funcional:** contagem total e `N alertas · M focos`; facetas de severidade,
      abrangência, fonte, ordem e gerência; scrubber de 24 h; `zerar`; vazio real (`0`) e
      offline (`—`, grupos `disabled`, fila indisponível + retry); teclado completo dos chips
      e do listbox (`Tab`, setas, `Home`/`End`, `Enter`/`Espaço`, `Esc` devolvendo foco);
      tema claro/escuro persistindo em `localStorage` e trocando a base do mapa.
- [x] **Nota funcional:** índice sticky com link ativo, TOC móvel, figuras 5/6 em HTML com
      os valores obrigatórios, figuras 1-3 com `aria-label`; impressão com topo/sidebar/
      botões/TOC ocultos, conteúdo visível e `break-inside: avoid` em todas as figuras.
      Nenhum PDF é comparado pixel a pixel.
- [x] **Baselines:** 8 PNGs em `frontend/tests/e2e/__screenshots__/` (1600×900 escuro,
      1600×900 claro e 390×844 escuro). `#map` mascarado no desktop; no mobile o mapa é
      escondido por CSS para não apagar o painel da fila. `maxDiffPixelRatio` = 0,01,
      animações desligadas.
- [x] **Correção de estado:** a contagem do título (`#contagem-alertas`) passa a `—` quando
      `/api/alertas` falha, coerente com a regra "0 só aparece como resultado real" da T19.
- [x] **Docs:** `BUILD.md` (instalar Chromium, rodar/atualizar baselines, onde ficam os PNGs) e
      `AGENTS.md` (e2e obrigatório em tarefa de UI). `playwright-report/`, `test-results/` e
      `blob-report/` no `.gitignore`.
