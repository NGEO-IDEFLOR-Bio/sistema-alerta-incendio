# Fontes e geometria empacotadas

## Fontes

- `rawline-*.woff2`  -  **Rawline**, tipografia do Padrão Digital de Governo (gov.br),
  derivada de Raleway. Licença **SIL Open Font License 1.1**. Origem:
  `https://cdngovbr-ds.estaleiro.serpro.gov.br/design-system/fonts/rawline/`.
  Pesos empacotados: 400, 400 itálico, 600, 700, 800.
- `JetBrainsMono-*.woff2`  -  **JetBrains Mono**, Licença **SIL Open Font License 1.1**.
  Origem: `https://github.com/JetBrains/JetBrainsMono`. Pesos: 400 e 700.

Motivo do self-hosting: o produto roda em rede institucional e precisa da mesma
tipografia em qualquer máquina, sem dependência de CDN externa.

## Geometria

- `geo/para-uf.geojson`  -  contorno do estado do Pará (malha mínima), **IBGE**,
  API de malhas v3 (`/malhas/estados/15`, qualidade mínima, 2022).
  Uso: fallback de orientação geográfica quando a API do NGEO está indisponível.
