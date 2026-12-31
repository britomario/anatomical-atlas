[English](README.md) · **Português**

# Atlas Anatômico

Um atlas 3D de anatomia humana aberto e verificável, em português e inglês, com fonte e status de revisão em cada estrutura.

![Corte frontal do coração avançando de trás para a frente, com as valvas, as cordas tendíneas e os músculos papilares](docs/heart-section.gif)

**Abrir o atlas: <https://anatomicalatlas.app>**

![Exploração interna do coração: a lista das partes ao lado do modelo 3D em corte](docs/heart-inside.pt.jpg)

## O que ele oferece

- **Nomes oficiais.** 1.788 estruturas em 13 sistemas, cada uma com o número e o termo latino da *Terminologia Anatomica*, 2ª edição (TA2).
- **Fontes em cada ficha.** Os textos citam a seção, o artigo ou a página de onde vêm: OpenStax, StatPearls e *Gray's Anatomy* (1918).
- **Selo honesto.** Cada ficha diz até onde vai. Hoje, 907 estruturas têm texto próprio, 287 mostram o texto do seu grupo e 594 têm só o nome.
- **Exploração interna.** Corte e afaste as partes do coração (37 partes), do encéfalo (28), da perna direita (25), da coxa direita (26) e do fêmur direito (8). O que o modelo de origem não traz e o atlas desenhou aparece como "esquemático".

> [!IMPORTANT]
> Esta é uma ferramenta de estudo e consulta, não uma ferramenta clínica. Não substitui atlas oficiais, dissecação supervisionada nem julgamento clínico, e não deve orientar diagnóstico ou tratamento.
>
> Os textos foram redigidos com inteligência artificial a partir das fontes citadas e conferidos por script. **Nenhum anatomista os revisou.** "Revisada", na ficha, quer dizer conferida desta forma.

## Como rodar

Testado com Node 24.

```bash
npm install
```

```bash
npm run dev
```

O endereço é http://localhost:5173. Outros comandos:

| Comando | O que faz |
|---|---|
| `npm run build` | Gera `dist/`, um site estático: basta um servidor de arquivos |
| `npm run preview` | Serve `dist/` na porta 4173 |
| `npm run validate` | Confere os dados |
| `npm run typecheck` | Confere os tipos |

Cada vista tem endereço próprio: `#/femur`, `#/region:head`, `#/heart/inside`, `#/brain/inside`, `#/leg/inside`, `#/thigh/inside`, `#/femur/inside`, `#/heart/inside/interventricular-septum`. A região da perna responde por `#/leg`.

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `content/` | Dados anatômicos, regiões, sistemas, referências e correções do modelo, em JSON |
| `public/models/` | Geometria compactada em dois níveis de detalhe: 18 camadas do corpo e o interior do coração (`heart-in`), do encéfalo (`brain-in`), da perna direita (`leg-in`), da coxa direita (`thigh-in`) e do fêmur direito (`femur-in`); `head.bin` e `head.json` trazem geometria mais fina da face, pedida só quando a cabeça é vista de perto |
| `src/viewer/` | Motor WebGL2 |
| `src/scene/`, `src/state/`, `src/data/` | Ligação entre dados, estado e cena |
| `src/ui/`, `src/i18n/` | Interface (Preact) e seus textos nos dois idiomas |
| `scripts/` | Servidor, build e validação |
| `pipeline/` | Scripts que geraram a geometria e os dados, e os textos de origem |
| `docs/` | Imagens deste README |

As partes que cada exploração interna mostra, os interruptores e o plano de corte ficam no registro `INTERIORS`, em `src/data/interior.ts`. A aba Laboratório de Anatomia, as contagens e os botões das fichas saem dele.

## Dados

Cada registro de `content/structures/<sistema>.json` traz `id`, número e termo latino da TA2, nomes em português e inglês, `sources` e `review`. Os revisados têm também descrição, função e relações e, quando há fonte, variação anatômica, relevância clínica e tabela de origem, inserção e inervação.

- `reviewed`: nome conferido por script com a TA2 e texto escrito a partir de passagens citadas. O texto foi redigido com IA e não passou por revisão de anatomista.
- `in-review`: só nome, termo e classificação. Nada foi preenchido por suposição.
- `textFrom`: peça de um conjunto documentado, que mostra o texto do conjunto.
- `aliases`: palavras que a busca reconhece mas que não são nomes da estrutura, como "cérebro" para o Encéfalo. Não aparecem na ficha.
- `spans`: estrutura formada por outras, sem malha própria, como o miocárdio.
- Marcas `schematic` e `partly-schematic`: peça desenhada por este atlas porque o modelo de origem não a traz. A interface a chama de representação esquemática.
- `sex`: estrutura que só existe em um dos sexos. O seletor "Órgãos genitais" filtra o corpo por ele, e as listas, a busca e as contagens seguem o mesmo campo.
- Marca `male-form`: estrutura dos dois sexos que o modelo só traz na forma masculina, como a uretra. Com "Femininos", sai do corpo e continua nas listas.
- Marca `completed-inside`: peça do modelo de origem que o atlas completou só na exploração interna, como o giro do cíngulo.
- Marca `moved-inside`: peça do modelo de origem que o atlas levou, só na exploração interna, para a posição descrita pelas fontes, como a artéria tibial anterior. A nota da ficha diz onde o modelo a colocava e qual é a fonte.

Cada relação é gravada uma vez, na ponta que tem fonte; a interface deriva a inversa (`src/data/relations.ts`). `npm run validate` recusa relação sem alvo, duplicada ou em registro não revisado.

## Regerar a geometria e os dados

Só é necessário para mudar malhas ou textos. Os scripts são o registro do processo e dependem dos arquivos originais do Z-Anatomy e da HRA, que não estão neste repositório; a cópia em `pipeline/` não foi reexecutada a partir desta pasta. Ordem: `master`, `names_final`, `tree`, `build`, `skin`, `expose`, `final`, `views`, `final`, `neigh`, `inside`, `inside_brain`, `rename_capsule`, `inside_leg`, `inside_thigh`, `inside_femur`, `head`, `export`.

- `inside` monta o interior do coração a partir de `pipeline/heart/`, nesta ordem: `field`, `labels`, `walls`, `member`, `solids`, `leaflets`, `cords`, `vessels`, `scheme1`, `scheme2`, `scheme3`. Os três últimos desenham as peças esquemáticas.
- `inside_brain` monta o interior do encéfalo a partir de `pipeline/brain/`, nesta ordem: `zoom`, `close`, `basins`, `tissue`, `tissue2`, `tissue3`, `tissue4`, `solids`. `tissue2` a `tissue4` desenham as peças esquemáticas e completam as que faltam. `capsule` é a medida que mostra que a malha "Lentiform nucleus" do modelo é a cápsula interna; `rename_capsule` corrige o nome e a cor dela na camada do corpo. Os afastamentos ficam em `inside_brain` e podem ser trocados sem refazer a geometria (`inside_brain.py <pasta> offsets`).
- `inside_leg` monta o interior da perna direita só com o que está em `public/models/`: não precisa dos arquivos originais. Tampa as pontas abertas de vasos, nervos e tendões, dá 1 mm aos septos, desloca as artérias tibial anterior e fibular pelos pontos da tabela `COURSE` e grava, para cada peça, a ordem em que as faces se cobrem onde duas malhas se atravessam. Os afastamentos também podem ser trocados à parte (`inside_leg.py <pasta> offsets`).
- `inside_thigh` faz o mesmo para a coxa direita, depois de `inside_leg`. Corta os nervos no ligamento inguinal, desloca o isquiático, o femoral e o safeno pelos pontos da tabela `COURSE`, leva as artérias perfurantes para trás do fêmur (`turn`) e os dois septos para o intervalo entre os músculos que separam (`slide`), e dá 1 mm à fáscia lata e aos septos.
- `inside_femur` desenha as camadas do fêmur direito, depois de `inside_thigh`, também só com `public/models/`. Do modelo usa o contorno do osso e a área da cartilagem; as espessuras, medidas na figura 249 de Gray (1918), estão nas tabelas `side` e `mid`, e as linhas epifisiais, nas funções que seguem as figuras 253 e 254. Usa `pipeline/heart/nets.py`.
- `head` prepara de novo, dos arquivos originais e com muito menos simplificação, os músculos, vasos e nervos da face, os dentes, a gengiva, as cartilagens do nariz e a parte da frente do olho. As formas são as do modelo de origem; as fibras da íris e o escuro da pupila são só cor, em `src/viewer/shaders.ts`.

## Para professores

Você pode projetar o atlas em aula, imprimir vistas, traduzir e adaptar, em qualquer instituição, sem pedir autorização. São duas condições: dar o crédito e manter a mesma licença no que adaptar e compartilhar.

Sugestão de crédito para um slide ou apostila:

> Atlas Anatômico (anatomicalatlas.app), CC BY-SA 4.0. Modelo 3D derivado do Z-Anatomy e do BodyParts3D.

Em trabalhos acadêmicos, use o botão "Cite this repository" do GitHub, que lê o [CITATION.cff](CITATION.cff), e informe a versão e a data de acesso. Para sustentar um fato anatômico, cite a fonte indicada na ficha, não o atlas.

Cada estrutura tem link próprio: copie o endereço do navegador para levar os alunos direto a ela.

## Licenças e créditos

| O quê | Licença |
|---|---|
| Código: `src/`, `scripts/`, `index.html`, configurações e scripts do `pipeline/` | GPL-3.0-only ([LICENSE](LICENSE)) |
| Conteúdo: `content/`, `public/models/`, `pipeline/text/`, `pipeline/heart/neck.json`, `docs/` | CC BY-SA 4.0 ([LICENSE-CONTENT](LICENSE-CONTENT)) |
| Fontes tipográficas: `public/fonts/` | SIL OFL 1.1 ([OFL.txt](public/fonts/OFL.txt)) |
| Nome, domínio e ícone do atlas (`public/icon.svg`) | Fora das licenças: cópia modificada usa outro nome |

O modelo 3D deriva do [Z-Anatomy](https://github.com/LluisV/Z-Anatomy) (CC BY-SA 4.0), baseado no BodyParts3D (CC BY 4.0); útero, tubas uterinas e ovários vêm do Human Reference Atlas (CC BY 4.0). As formas do rim e da orelha interna foram feitas sobre modelos de referência com licença não comercial: verifique isso antes de qualquer uso comercial. Créditos completos, versões de origem e modificações: [ATTRIBUTION.md](ATTRIBUTION.md).

## Como contribuir

Correções são bem-vindas, sobretudo de médicos, anatomistas e professores, sempre com fonte. Comece pelo [CONTRIBUTING.md](CONTRIBUTING.md).

## Como o projeto se sustenta

O atlas não tem fins lucrativos. Não há paywall, assinatura nem conteúdo bloqueado.
