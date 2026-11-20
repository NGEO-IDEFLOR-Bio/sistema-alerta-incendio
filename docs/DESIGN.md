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

- Símbolo: `frontend/public/brand-mark.svg` (verde institucional).
- Lockup no HUD: símbolo + **NGEO** + `· IDEFLOR-Bio`; subtítulo "Alerta de Incêndio Florestal em UCs".
- Lockup na nota: mesmo símbolo + **NGEO · IDEFLOR-Bio**; subtítulo institucional.
- Área de respiro: altura do símbolo. Tamanho mínimo: 32 px (símbolo) / 24 px (símbolo simplificado, pendente).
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

## 5. Espaço, forma e elevação

- Escala: 4 · 8 · 12 · 16 · 24 · 32 px.
- Raios: 4 (controle) · 6 (card) · 10 (modal/container).
- Sombras: `--sombra-1` (card flutuante) · `--sombra-2` (modal). Mapa e nota não competem com sombra.
- Foco: anel `2px var(--foco)` + offset 2. Vale para **todo** elemento interativo.
- Movimento: 120-200 ms, apenas em hover/abertura. `prefers-reduced-motion` desliga.

## 6. Iconografia

- Um conjunto, traço 1,5, 16/20 px. Não misturar glifo Unicode, SVG e texto no mesmo nível.
- Símbolos de severidade são **dados**, não ícones de navegação: ◇ ◈ ▲ ◆ sempre com rótulo.
- Tema, camadas, retrair e copiar usam SVG inline de 14-16 px.

## 7. Voz

**Registro HUD:** telegráfico, factual, minúsculo por escolha (`fila de alertas`, `tentar novamente`).
**Registro nota:** técnico-científico, frases completas, sem adjetivo de propaganda.

Vocabulário vinculante:

| Termo | Significado |
| :--- | :--- |
| **foco** | leitura bruta de um sensor |
| **evento** | focos consolidados por espaço/tempo (grupo) |
| **alerta** | notificação emitida à Gerência Regional |
| **sinal isolado** | foco único diurno sem confirmação cruzada |
| **incerteza** | raio real do pixel (375 m a 2 km) |
| **severidade** | porte do evento (baixa/média/alta/crítica) |

Proibido: "bem-vindo", "clique aqui", "saiba mais", "não perca", "em tempo real" como slogan,
qualquer texto que ensine o gestor a fazer o trabalho dele.

## 8. Aplicação

### HUD
- Objeto primário: fila de alertas. Mapa é contexto; painel direito é detalhe do evento.
- Um primário por tela (hoje: **+ receber alertas**).
- Chrome agrupado: visão (camadas/base/tema) · institucional (nota/status) · ação.
- Estados obrigatórios: carregando · vazio · indisponível (com hora + tentar novamente) · offline.
- Offline: contorno do Pará empacotado (IBGE) + rótulo, para o mapa nunca abrir desorientado.

### Nota
- Documento, não landing page. Índice fixo no desktop, `<details>` no mobile.
- Cada seção: número + fio verde de 3 px, sem caixa alta.
- Figuras com viewBox próprio, texto legível; tabelas podem rolar no mobile.
- Impressão A4 clara, quebra por seção, figura inteira, metadados e "como citar".

## 9. Checklist de QA visual

- [ ] Nenhum texto de UI < 12 px; corpo da nota = 16 px e medida de 45 rem.
- [ ] Rawline e JetBrains Mono aparecem no Network (não só no CSS).
- [ ] Um único `:root`; nota e HUD importam o mesmo `tokens.css`.
- [ ] Um botão primário por tela; verde/ciano/severidade com papéis distintos.
- [ ] Estados de carga/vazio/erro/offline desenhados.
- [ ] `:focus-visible` em 100% dos controles.
- [ ] Mapa legível sem API (contorno + rótulo do Pará).
- [ ] Nota imprime em A4 claro, sem sidebar/botões, figuras inteiras.
- [ ] Glossário aplicado: foco ≠ evento ≠ alerta.
