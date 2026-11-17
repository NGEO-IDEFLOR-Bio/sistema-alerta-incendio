# Divergência espacial de zoneamento (issue #38)

Levantamento técnico das **9 zonas** (de 252 em `zoneamentos_ucs_estaduais.geojson`)
que **não intersectam** nenhuma das **29 UCs** de `shapes_de_todas_as_unidades_com_gerencia.geojson`
(EPSGs 4326). O join espacial utilizado no sistema resolve **243 zonas**; estas 9 devem ser
conferidas junto à **DGMUC/IDEFLOR-Bio**.

| # | Campo `UNIDADE` (verbatim) | `SIGLA` | `ZONA` | Geometria | BBox (EPSG:4326) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Área de Proteção Ambiental de Algodoal-Maiandeua | `ZR` | Zona de Recuperação | Ausente (`null`) | — |
| 2 | Flota Estadual de Faro | `OT3` | Ocupação Temporaria | Presente | `(-57.02394, -1.11478, -57.01914, -1.10974)` |
| 3 | Flota Estadual de Faro | `A2` | Alta intervenção | Presente | `(-57.01960, -1.15229, -57.01535, -1.14796)` |
| 4 | Floresta Estadual do Trombetas | `OT5` | Ocupação Temporária | Presente | `(-55.84296, -1.16249, -55.82512, -1.15242)` |
| 5 | Floresta Estadual do Trombetas | `OT4` | Ocupação Temporária | Presente | `(-55.89090, -1.15004, -55.87298, -1.13574)` |
| 6 | Floresta Estadual do Trombetas | `OT2` | Ocupação Temporária | Presente | `(-55.91223, -1.14994, -55.89425, -1.13226)` |
| 7 | Floresta Estadual do Trombetas | `OT1` | Ocupação Temporária | Presente | `(-55.94906, -1.14651, -55.93137, -1.13803)` |
| 8 | Floresta Estadual do Trombetas | `OT3` | Ocupação Temporária | Presente | `(-55.89487, -1.15814, -55.88365, -1.14732)` |
| 9 | Mosaico Lago de Tucuruí | `ZNI` | Nula Intervenção | Presente | `(-49.33618, -5.00085, -49.33403, -4.99864)` |
