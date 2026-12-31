[English](#contributing) · [Português](#como-contribuir)

# Contributing

Physicians, anatomists and teachers: the texts of this atlas were written with AI and no anatomist has reviewed them. Your reading is what it needs most. Reviews arrive as issues, with a source: use the [content correction form](https://github.com/britomario/anatomical-atlas/issues/new?template=content-correction.yml).

1. **Every correction brings a source.** The title of the source must be about the structure itself or the set it belongs to. A passage in a text about a neighbouring structure is not enough.
2. **Geometry that is not from the source model is labelled "schematic".** A drawing is never presented as a mesh of the model.
3. **The status never promises more than the record holds.** No record is given an "expert-reviewed" status at present, even when a specialist points out the correction.
4. **Female body.** The source model has no vulva, clitoris or breast. The atlas does not create a structure without an open, traceable base, so please do not propose drawings of them.
5. **Before a pull request**, run `npm run validate` and `npm run typecheck`. Texts live in two places, `content/structures/` and `pipeline/text/`: change both, in Portuguese and English. If you write only one of the languages, say so in the pull request.
6. **Licence.** A contribution comes in under the licence of the part it changes: GPL-3.0-only for code, CC BY-SA 4.0 for content. The table is in the [README](README.md#licences-and-credits).

There is no set time for a reply.

# Como contribuir

Médicos, anatomistas e professores: os textos deste atlas foram redigidos com IA e nenhum anatomista os revisou. A sua leitura é o que mais falta. A revisão chega por issue, com fonte: use o [formulário de correção de conteúdo](https://github.com/britomario/anatomical-atlas/issues/new?template=content-correction.yml).

1. **Toda correção traz fonte.** O título da fonte tem de ser da própria estrutura ou do conjunto a que ela pertence. Um trecho em texto sobre estrutura vizinha não basta.
2. **Geometria que não é do modelo de origem é rotulada "esquemática".** Um desenho nunca é apresentado como malha do modelo.
3. **O selo não promete mais do que a ficha tem.** Hoje nenhuma ficha recebe selo de "revisada por especialista", mesmo quando um especialista aponta a correção.
4. **Corpo feminino.** O modelo de origem não traz vulva, clitóris nem mama. O atlas não cria estrutura sem base aberta e rastreável; por isso, não proponha desenhos delas.
5. **Antes de um pull request**, rode `npm run validate` e `npm run typecheck`. Os textos ficam em dois lugares, `content/structures/` e `pipeline/text/`: altere os dois, em português e inglês. Se escrever em um só dos idiomas, diga isso no pull request.
6. **Licença.** A contribuição entra na licença da parte que altera: GPL-3.0-only no código, CC BY-SA 4.0 no conteúdo. A tabela está no [README](README.pt-BR.md#licenças-e-créditos).

Não há prazo de resposta.
