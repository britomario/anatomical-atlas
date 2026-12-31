# Créditos e licenças

## Licenças deste repositório

| O quê | Licença |
|---|---|
| Código: `src/`, `scripts/`, `index.html`, configurações e scripts do `pipeline/` | GPL-3.0-only ([LICENSE](LICENSE)) |
| Conteúdo: `content/`, `public/models/`, `pipeline/text/`, `pipeline/heart/neck.json`, `docs/` | CC BY-SA 4.0 ([LICENSE-CONTENT](LICENSE-CONTENT)) |
| Fontes tipográficas: `public/fonts/` | SIL OFL 1.1 ([OFL.txt](public/fonts/OFL.txt)) |
| Nome, domínio e ícone do atlas (`public/icon.svg`) | Fora das licenças: cópia modificada usa outro nome |

## Modelo 3D (distribuído com o app)

- **Z-Anatomy**, CC BY-SA 4.0. Modelo humano: Kousaku Okubo e Gauthier Kervyn; app: Lluís Vinent, Gauthier Kervyn, Morgan Le Chénéchal, Colline Brassard e Christophe Céleste; tradução para o português: Ana Teresa Bigio. A obra derivada mantém a mesma licença. O que o Z-Anatomy publicar a partir de 2027 é CC BY-NC-SA 4.0; a versão usada aqui é anterior. Arquivos baixados em 30/12/2026:
  - malhas (FBX): [LluisV/Z-Anatomy](https://github.com/LluisV/Z-Anatomy), commit `6c7f9016bd5899ac8edafd31b9900c151df42ed6`;
  - lista de termos (`TA2.csv`): [Z-Anatomy/Models-of-human-anatomy](https://github.com/Z-Anatomy/Models-of-human-anatomy), commit `eac6a02a7f638e651e3032cd87205a0341b5ec04`.
- **BodyParts3D**, © The Database Center for Life Science licensed under CC Attribution 4.0 International.
- **Human Reference Atlas (HubMAP)**, CC BY 4.0: útero, tubas uterinas e ovários. Kristen Browne, Heidi Schlehlein.
- Modelos de referência usados pelo Z-Anatomy: Brainder e substância branca (Anderson Winkler, CC BY-SA 3.0); nervos cranianos e forames (University of Dundee, CAHID, CC BY 4.0); rim (“Kidney”, de cgmac, CC BY); **orelha interna (University of Dundee, CC BY-NC-SA 4.0)** e **rim (Lissie Cowley, CC BY-NC 4.0)**. Os dois últimos têm origem não comercial: verifique antes de qualquer uso comercial.

Modificações: malhas simplificadas, espelhadas e reagrupadas pela TA2; pele reconstruída como superfície contínua a partir das peças originais, com o lado direito espelhado, frestas fechadas e bordas das pálpebras acrescentadas; peças com nome trocado corrigidas (lista em `content/model-corrections.json` e na página Sobre). No interior do coração, as paredes foram fechadas e divididas em peças maciças; o sistema de condução, o plexo cardíaco, o pericárdio, duas cúspides, um músculo papilar, parte das cordas tendíneas e a artéria interventricular inferior são desenhos esquemáticos deste atlas, sob a mesma licença. No interior do encéfalo, as peças foram fechadas, divididas em sólidos e completadas com substância branca, córtex da ínsula e parte do giro do cíngulo; o núcleo subtalâmico, o claustro, as cápsulas externa e extrema, o giro denteado, o núcleo denteado e parte do pedúnculo cerebelar médio são desenhos esquemáticos deste atlas, sob a mesma licença. No interior da perna, as artérias tibial anterior e fibular foram deslocadas para a posição descrita pelas fontes e os três septos intermusculares receberam 1 mm de espessura; as demais peças são as malhas simplificadas do modelo. No interior da coxa, os nervos isquiático, femoral e safeno, as artérias perfurantes e os dois septos intermusculares foram deslocados para a posição descrita pelas fontes, e a fáscia lata e os septos receberam 1 mm de espessura; as demais peças são as malhas simplificadas do modelo. No interior do fêmur, só o contorno do osso e a área da cartilagem articular são do modelo; o periósteo, a parede interna do osso compacto, o osso esponjoso, as linhas epifisiais, o endósteo, a medula óssea amarela e a espessura da cartilagem são desenhos esquemáticos deste atlas, sob a mesma licença.

## Nomenclatura e textos (consultados, não redistribuídos)

- **Terminologia Anatomica, 2ª ed.** (FIPAT, 2019; versão 2.07), CC BY-ND 4.0.
- **StatPearls**, CC BY-NC-ND 4.0; **OpenStax Anatomy and Physiology 2e**, CC BY-NC-SA 4.0 (commit `f273762340768a5f50e833c876e40b5a9c565da1`); **Gray's Anatomy of the Human Body, 20ª ed. (1918)**, domínio público. Os fatos foram parafraseados e cada registro cita a passagem.

## Software incluído no site

- **Preact** 10.24.3, © Jason Miller, licença MIT. O aviso acompanha o site em `third-party-notices.txt` ([no repositório](public/third-party-notices.txt)).

## Fontes tipográficas

Atlas Sans e Atlas Serif são subconjuntos renomeados da IBM Plex, SIL Open Font License (`public/fonts/OFL.txt`).
