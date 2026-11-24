# Design  -  sistema de identidade NGEO

> Documento vivo. Vale para o HUD (`frontend/`) e para a nota (`frontend/docs.html`).
> Implementação: `frontend/src/tokens.css` (fonte única) · `style.css` (HUD) · `docs.css` (nota).
> Decisão de escopo: D-005. Regra de produto: D-011 (instrumento, não instrução).

## 1. Essência

**Instrumento público de precisão.** O NGEO detecta um fato físico e o entrega à instituição
que responde pela área. A identidade existe para reduzir dúvida  -  não para decorar, explicar
ou vender.

**Personalidade:** sóbrio · verificável · contido · técnico · legível em campo.

**O que a interface nunca faz:** opinar sobre o que é permitido, esconder incerteza, instruir
o gestor, prometer precisão que o pixel não tem.

## 2. Marca

- Símbolo detalhado: `frontend/public/brand-mark.svg` (5 caminhos, verde institucional)  -
  uso a partir de **32 px**.
- Símbolo simplificado: `frontend/public/brand-simbolo.svg` (1 caminho, mesma silhueta
  lente + trevo)  -  uso em **16-24 px**: favicon e logo responsivo (≤ 720 px). Em 32 px
  o detalhado volta; abaixo disso o desenho interno do detalhado vira borrão.
- Lockup no HUD: símbolo + **NGEO** + `· IDEFLOR-Bio`; subtítulo "Alerta de Incêndio Florestal em UCs".
- Lockup na nota: mesmo símbolo + **NGEO · IDEFLOR-Bio**; subtítulo institucional.
- Área de respiro: altura do símbolo. Tamanho mínimo: 32 px (símbolo) / 24 px (símbolo simplificado).
- Proibido: recolorir o símbolo, aplicar sombra, esticar, usar sobre mapa sem container de contraste.

## 3. Cor  -  papéis, não preferência

| Papel | Token | Onde |
| :--- | :--- | :--- |
| Marca/institucional | `--marca-verde` `#1f9d55`, `--marca-verde-escuro` `#064e3b` | filete do topo, barra de seção da nota, selo de cobertura |
| Ação | `--acento` `#38bdf8` | links, foco, botão primário **único** |
| Superfície | `--bg`, `--painel`, `--painel-hover`, `--borda` | HUD e nota, mesma família |
| Texto | `--texto`, `--texto-suave`, `--mudo` | títulos / corpo / metadados |
| Severidade | `--sev-baixa` … `--sev-critica` | somente símbolo + rótulo + badge |
| Dado cartográfico | `--mapa-estado`, `--mapa-municipio`, `--mapa-uc`, `--mapa-zona` | camadas do mapa |

Regra: **verde = quem fala · ciano = o que se pode fazer · quente = o que está no território.**
Nunca usar cor de severidade em chrome (botões, abas, links).

Contraste: texto normal ≥ 4,5:1; metadados ≥ 4,5:1. O piso problemático não é contraste  -  é corpo.

## 4. Tipografia

- **Rawline** (Padrão Digital de Governo, OFL)  -  interface e texto. Pesos 400/600/700/800 + itálico 400.
- **JetBrains Mono** (OFL)  -  coordenadas, horas, FRP, contagens.
- Carregamento self-hosted em `frontend/public/fonts/`, `font-display: swap`.
- Números tabulares (`font-variant-numeric: tabular-nums`) em toda métrica.

| Token | Tamanho | Uso |
| :--- | :--- | :--- |
| `--fs-2xs` | 12 px | piso absoluto: metadados, badges, legendas |
| `--fs-xs` | 13 px | controles, listas, tabelas |
| `--fs-sm` | 14 px | título de painel, corpo curto |
| `--fs-md` | 16 px | corpo da nota |
| `--fs-lg` | 20 px | título de destaque |
| `--fs-xl` | 26 px | reservado |

- HUD: nunca abaixo de 12 px.
- Nota: corpo 16 px/1,65, medida 45 rem (≈ 90 caracteres em Rawline), alinhamento à esquerda (sem `justify`).
- Figuras podem ocupar a coluna inteira; texto corrido mantém a medida.
- **Figuras (T18):** texto de figura nunca abaixo de **12 px renderizados**. Figuras 1-3 em SVG
  autoram corpo em **17 px** (títulos 18 px); figuras 5-6 em HTML/CSS usam **13-14 px** reais.
- **Rolagem controlada:** figuras 1-3 ficam em `.fig-rolagem` com `min-width: 780px`; abaixo
  disso o card rola no eixo horizontal em vez de encolher o texto. Figuras 5-6 reflowam em
  HTML (uma coluna no mobile) sem rolagem horizontal.
- **Impressão A4:** figura inteira (`break-inside: avoid`), rolagem removida e texto ≥ **9 pt**;
  barras HTML preservam a cor com `print-color-adjust: exact`.

## 5. Espaço, forma e elevação

- Escala: 4 · 8 · 12 · 16 · 24 · 32 px.
- Raios: 4 (controle) · 6 (card) · 10 (modal/container).
- Sombras: `--sombra-1` (card flutuante) · `--sombra-2` (modal). Mapa e nota não competem com sombra.
- Foco: anel `2px var(--foco)` + offset 2. Vale para **todo** elemento interativo.
- Movimento: 120-200 ms, apenas em hover/abertura. `prefers-reduced-motion` desliga.

## 6. Iconografia

- Um conjunto único, traço **1,5**, caixa 24×24, uso em 14/16/20 px: `frontend/src/icones.js`.
  Nomes disponíveis: `camadas`, `sol`, `lua`, `reproduzir`, `pausar`, `atualizar`, `copiar`,
  `fechar`, `externo`, `buscar`, `chevron-esq`, `chevron-dir`, `chevron-baixo`,
  `chevron-cima`, `mais`, `menos`.
- HTML estático declara `<span data-icone="nome" data-tamanho="16">`; `hidratarIcones()`
  injeta o SVG no HUD e na nota. Markup gerado em JS usa `icone(nome, tamanho)`.
- Botão só de ícone exige `aria-label`; o SVG é sempre `aria-hidden` e `focusable="false"`.
- Símbolos de severidade são **dados**, não ícones de navegação. No mapa, os quatro são
  desenhados como SVG da mesma família (◇ ◈ ▲ ◆), com casing branco de 1,5 px e a cor do
  tema (`frontend/src/simbolos.js`); no HUD e na nota, o glifo equivalente permanece com
  rótulo. Eles não entram no conjunto de ícones de navegação.
- Simbologia do mapa: foco = ponto + anel de incerteza (`--mapa-foco`); alerta = ícone
  vetorial com forma, cor e tamanho por severidade; sinal isolado = anel tracejado neutro
  (`--mapa-anel`); seleção = anel de acento com halo branco; agrupamento = disco neutro
  (`--mapa-cluster-bg`/`--mapa-cluster-fg`) com aro da pior severidade e contagem.
- Proibido: glifo Unicode solto no chrome (‹ › ↺ ▾ ▶ ×), misturar SVG com texto no mesmo
  nível, ou inventar um segundo conjunto de traço.
- Contrato verificado por `tests/test_glossario_hud.py` (nomes usados existem no conjunto;
  nenhum glifo solto no HUD, `main.js` e nota).

## 7. Voz e glossário

**Registro HUD:** telegráfico, factual, minúsculo por escolha (`fila de alertas`, `tentar novamente`).
**Registro nota:** técnico-científico, frases completas, sem adjetivo de propaganda.

Vocabulário vinculante  -  implementado em `frontend/src/glossario.js` e verificado por
`tests/test_glossario_hud.py`:

| Termo | Rótulo na tela | Significado |
| :--- | :--- | :--- |
| **foco** | `foco` / `focos` | leitura bruta de um sensor |
| **evento** | `evento` / `UC / evento` | focos consolidados por espaço/tempo (grupo) |
| **alerta** | `alerta` / `fila de alertas` | notificação emitida à Gerência Regional |
| **sinal isolado** | `sinal isolado` | foco único diurno sem confirmação cruzada |
| **incerteza** | `incerteza` | raio real do pixel (375 m a 2 km) |
| **severidade** | `severidade` | porte do evento (baixa/média/alta/crítica) |
| **confiança** | `confiança` | concordância entre sensores |
| **abrangência** | `abrangência` | relação com a UC: dentro ou entorno |

Sinônimos aposentados (não voltam): `baixa confirmação` (usar **sinal isolado**),
`Unidade / Evento` (usar **UC / evento**), `sem dados` (usar o estado desenhado
`carregando` / `sem alertas` / `fila indisponível`), `ocorrência` no HUD (usar **evento**).
O rótulo `nota` no header móvel é o nome curto da documentação e fica no HTML, não em CSS.

**Onde a hierarquia é explicada:** a nota em `frontend/docs.html` §6 separa
leitura/foco → grupo → evento → alerta → entrega (com a tabela do banco em cada nível e a
simbologia do mapa) e a §3.1 declara o papel de cada fonte (D-012). Mudar um rótulo aqui
obriga a atualizar `docs.html`, `frontend/index.html` e
`tests/test_simbologia_fontes_docs.py` no mesmo commit.

Proibido: "bem-vindo", "clique aqui", "saiba mais", "não perca", "em tempo real" como slogan,
qualquer texto que ensine o gestor a fazer o trabalho dele.

## 8. Filtros do HUD e contagem facetada (T19)

Os filtros da fila são **controles de estado**, não `<select>`: cada opção mostra o seu
efeito antes do clique. Não existe `<select>` dentro de `.filtros`  -  só o basemap e o
modal de cadastro continuam com select nativo.

- **Gerência:** listbox em popover (`.filtro-gerencia`), com opção `todas` e contagem por
  gerência. O popover fica dentro do painel e não abre uma segunda tela. Selecionar uma
  gerência preserva `zoomParaGerencia` e a busca de UC continua restrita a ela.
- **Severidade, abrangência, fonte:** chips `single-select` em `role="radiogroup"`, com
  chip `todas` para voltar ao recorte completo. Severidade mantém símbolo + rótulo
  (◇ ◈ ▲ ◆); a cor nunca é o único sinal  -  há borda, preenchimento e `aria-checked`.
- **Ordem:** dois chips (`recentes`, `severidade`) sem contagem.
- **Zerar:** mesmo comportamento anterior (limpa filtros, busca, seleção e detalhe;
  reenquadra o estado).

### Semântica da contagem

Implementação em `frontend/src/filtros.js` (`filtrarAlertas`, `filtrarFocos`,
`contarFacetas`, `contarResumo`); testes em `frontend/tests/filtros.test.mjs`.

Para cada dimensão, a contagem de uma opção é o número de alertas que ela produziria
**se fosse a única escolha daquela dimensão**:

1. retira-se o filtro da própria dimensão;
2. aplicam-se todos os outros filtros e a janela de horas;
3. conta-se quantos alertas passam em cada opção.

Assim, a contagem de `severidade: alta` não encolhe quando `alta` já está ativa.
`todas` recebe o total do recorte sem aquela dimensão. As facetas são recalculadas em
`aplicarFiltros()`  -  mudança de filtro, busca por UC e scrubber de horas.

- **Multi-fonte:** alerta com `fontes: ["FIRMS_VIIRS", "INPE_QUEIMADAS"]` conta em VIIRS
  e em INPE; a soma das fontes pode passar do total de alertas.
- **GOES:** `GOES_ABI` e `NOAA_ABI_FDC` são a mesma fonte (alias), como no backend.
- **Janela:** a API já entrega 168 h; o corte temporal só é aplicado quando `horas < 168`.
- **Recorte vazio:** mostra `0`, que é resultado real. Enquanto os dados carregam ou a API
  está offline, as opções ficam `disabled` e as contagens mostram `—`  -  nunca `0`.
- **Resumo:** `N alertas · M focos no recorte`, onde `M` é a soma de `n_focos` dos alertas
  filtrados. Substitui a linha antiga que repetia a contagem de severidade.

### Acessibilidade e layout

- `fieldset`/`legend` + `role="radiogroup"`; opções com `role="radio"` e `aria-checked`.
- Teclado: `Tab` entra no grupo pela opção ativa; setas mudam a opção, `Home`/`End` vão
  aos extremos, `Enter`/`Espaço` confirmam. O `tabindex` é móvel (só a opção ativa é 0).
- Gerência: `aria-haspopup="listbox"`, `aria-expanded`, `role="option"`/`aria-selected`;
  setas movem o foco, `Enter` seleciona, `Esc` fecha e devolve o foco ao botão.
- Alvo de toque: chips, botão de gerência e `zerar` têm **≥ 44 px** em telas ≤ 720 px.
- Painel de 340 px, chips quebram linha; nada de rolagem horizontal na faixa 981-1600 px.
- Nada instrutivo (D-011): os rótulos são `severidade`, `abrangência`, `fonte`, `ordem`
  e os nomes das opções, sem "selecione" ou "clique".

## 9. Aplicação

### HUD
- Objeto primário: fila de alertas. Mapa é contexto; painel direito é detalhe do evento.
- Um primário por tela (hoje: **+ receber alertas**).
- Chrome agrupado: visão (camadas/base/tema) · institucional (nota/status) · ação.
- Estados obrigatórios: carregando · vazio · indisponível (com hora + tentar novamente) · offline.
- Offline: contorno do Pará empacotado (IBGE) + rótulo, para o mapa nunca abrir desorientado.

### Nota
- Documento, não landing page. Índice fixo no desktop, `<details>` no mobile.
- Cada seção: número + fio verde de 3 px, sem caixa alta.
- Figuras 1-3: SVG com viewBox, texto autoral ≥ 17 px e rolagem controlada no mobile.
- Figuras 5-6: HTML/CSS com texto real (barras de cobertura e TreeSHAP); nenhuma depende de
  `<text>` de SVG. Tabelas podem rolar no mobile.
- Impressão A4 clara, quebra por seção, figura inteira, texto ≥ 9 pt, metadados e "como citar".

## 10. Checklist de QA visual

- [ ] Nenhum texto de UI < 12 px; corpo da nota = 16 px e medida de 45 rem.
- [ ] Rawline e JetBrains Mono aparecem no Network (não só no CSS).
- [ ] Um único `:root`; nota e HUD importam o mesmo `tokens.css`.
- [ ] Um botão primário por tela; verde/ciano/severidade com papéis distintos.
- [ ] Estados de carga/vazio/erro/offline desenhados.
- [ ] `:focus-visible` em 100% dos controles.
- [ ] Mapa legível sem API (contorno + rótulo do Pará).
- [ ] Nota imprime em A4 claro, sem sidebar/botões, figuras inteiras e texto ≥ 9 pt.
- [ ] Todo texto de figura ≥ 12 px na tela; figuras 5-6 em HTML
      (`pytest tests/test_figuras_docs.py`).
- [ ] Glossário aplicado: foco ≠ evento ≠ alerta (`pytest tests/test_glossario_hud.py`).
- [ ] Símbolo simplificado em 16-24 px; detalhado só a partir de 32 px.
- [ ] Chrome sem glifo Unicode solto; todo ícone vem de `src/icones.js`.
- [ ] Zero `<select>` dentro de `.filtros`; grupos com `role="radiogroup"` e `aria-checked`.
- [ ] Contagem facetada confere com o fixture (`node --test frontend/tests`).
- [ ] Carregando/offline: grupos `disabled` e contagens em `—` (nunca `0`).
