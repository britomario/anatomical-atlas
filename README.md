**English** · [Português](README.pt-BR.md)

# Atlas Anatômico

An open, verifiable 3D atlas of human anatomy, in English and Portuguese, with a source and a review status on every structure.

![Frontal section of the heart moving from back to front, with the valves, chordae tendineae and papillary muscles](docs/heart-section.gif)

**Open the atlas: <https://anatomicalatlas.app>**

![Internal exploration of the heart: the list of its parts next to the 3D model in section](docs/heart-inside.en.jpg)

## What it offers

- **Official names.** 1,788 structures in 13 systems, each with its number and Latin term in *Terminologia Anatomica*, 2nd edition (TA2).
- **Sources in every record.** Texts cite the section, article or page they come from: OpenStax, StatPearls and *Gray's Anatomy* (1918).
- **An honest status.** Each record says how far it goes. Today 907 structures have a text of their own, 287 show the text of their group and 594 have only a name.
- **Internal exploration.** Cut and spread apart the heart (37 parts), the brain (28), the right leg (25), the right thigh (26) and the right femur (8). Whatever the source model lacks and the atlas drew is labelled "schematic".

> [!IMPORTANT]
> This is a tool for study and reference, not a clinical tool. It does not replace official atlases, supervised dissection or clinical judgment, and it must not guide diagnosis or treatment.
>
> The texts were written with artificial intelligence from the cited sources and checked by script. **No anatomist has reviewed them.** "Reviewed", in a record, means checked in this way.

## Running it

Tested with Node 24.

```bash
npm install
```

```bash
npm run dev
```

The address is http://localhost:5173. Other commands:

| Command | What it does |
|---|---|
| `npm run build` | Generates `dist/`, a static site: any file server can host it |
| `npm run preview` | Serves `dist/` on port 4173 |
| `npm run validate` | Checks the data |
| `npm run typecheck` | Checks the types |

Every view has its own address: `#/femur`, `#/region:head`, `#/heart/inside`, `#/brain/inside`, `#/leg/inside`, `#/thigh/inside`, `#/femur/inside`, `#/heart/inside/interventricular-septum`. The region of the leg answers to `#/leg`.

## Structure

| Folder | Contents |
|---|---|
| `content/` | Anatomical data, regions, systems, references and corrections to the model, in JSON |
| `public/models/` | Packed geometry in two levels of detail: 18 layers of the body and the inside of the heart (`heart-in`), brain (`brain-in`), right leg (`leg-in`), right thigh (`thigh-in`) and right femur (`femur-in`); `head.bin` and `head.json` bring finer geometry of the face, fetched only when the head is seen from close |
| `src/viewer/` | WebGL2 engine |
| `src/scene/`, `src/state/`, `src/data/` | Link between data, state and scene |
| `src/ui/`, `src/i18n/` | Interface (Preact) and its texts in both languages |
| `scripts/` | Server, build and validation |
| `pipeline/` | Scripts that generated the geometry and the data, and the source texts |
| `docs/` | Images of this README |

The parts shown by each internal exploration, its switches and its section plane are in the `INTERIORS` registry, in `src/data/interior.ts`. The Anatomy Laboratory tab, the counts and the buttons in the records come from it.

## Data

Each record in `content/structures/<system>.json` has an `id`, the TA2 number and Latin term, the names in Portuguese and English, `sources` and `review`. Reviewed records also have a description, function and relations and, when there is a source, anatomical variation, clinical relevance and a table of origin, insertion and innervation.

- `reviewed`: name checked by script against TA2 and text written from cited passages. The text was written with AI and has not been reviewed by an anatomist.
- `in-review`: only name, term and classification. Nothing was filled in by assumption.
- `textFrom`: part of a documented set, which shows the text of the set.
- `aliases`: words that the search recognises but that are not names of the structure, such as "cérebro" for the brain (*Encephalon*). They are not shown in the record.
- `spans`: structure made of others, without a mesh of its own, such as the myocardium.
- Flags `schematic` and `partly-schematic`: part drawn by this atlas because the source model lacks it. The interface calls it a schematic representation.
- `sex`: structure that exists in only one of the sexes. The "Genital organs" switch filters the body by it, and the lists, the search and the counts follow the same field.
- Flag `male-form`: structure of both sexes that the model has only in its male form, such as the urethra. With "Female" it leaves the body and stays in the lists.
- Flag `completed-inside`: part of the source model that the atlas completed only in the internal exploration, such as the cingulate gyrus.
- Flag `moved-inside`: part of the source model that the atlas moved, only in the internal exploration, to the position described by the sources, such as the anterior tibial artery. The note in the record says where the model had it and which source was followed.

Each relation is stored once, at the end that has a source; the interface derives the inverse (`src/data/relations.ts`). `npm run validate` rejects a relation without a target, duplicated or in a record that is not reviewed.

## Regenerating the geometry and the data

Needed only to change meshes or texts. The scripts are the record of the process and depend on the original files of Z-Anatomy and of the HRA, which are not in this repository; the copy in `pipeline/` has not been run again from this folder. Order: `master`, `names_final`, `tree`, `build`, `skin`, `expose`, `final`, `views`, `final`, `neigh`, `inside`, `inside_brain`, `rename_capsule`, `inside_leg`, `inside_thigh`, `inside_femur`, `head`, `export`.

- `inside` builds the inside of the heart from `pipeline/heart/`, in this order: `field`, `labels`, `walls`, `member`, `solids`, `leaflets`, `cords`, `vessels`, `scheme1`, `scheme2`, `scheme3`. The last three draw the schematic parts.
- `inside_brain` builds the inside of the brain from `pipeline/brain/`, in this order: `zoom`, `close`, `basins`, `tissue`, `tissue2`, `tissue3`, `tissue4`, `solids`. `tissue2` to `tissue4` draw the schematic parts and complete those that are missing. `capsule` is the measurement showing that the model's "Lentiform nucleus" mesh is the internal capsule; `rename_capsule` corrects its name and colour in the layer of the body. The spreading distances are in `inside_brain` and can be changed without redoing the geometry (`inside_brain.py <folder> offsets`).
- `inside_leg` builds the inside of the right leg only from `public/models/`: it does not need the original files. It closes the open ends of vessels, nerves and tendons, gives the septa 1 mm, moves the anterior tibial and fibular arteries along the points of the `COURSE` table and records, for each part, the order in which faces cover one another where two meshes intersect. The spreading distances can also be changed separately (`inside_leg.py <folder> offsets`).
- `inside_thigh` does the same for the right thigh, after `inside_leg`. It cuts the nerves at the inguinal ligament, moves the sciatic, femoral and saphenous nerves along the points of the `COURSE` table, takes the perforating arteries behind the femur (`turn`) and the two septa into the gap between the muscles they separate (`slide`), and gives the fascia lata and the septa 1 mm.
- `inside_femur` draws the layers of the right femur, after `inside_thigh`, also only from `public/models/`. It takes from the model the outline of the bone and the area of the cartilage; the thicknesses, measured on figure 249 of Gray (1918), are in the `side` and `mid` tables, and the epiphysial lines, in the functions that follow figures 253 and 254. It uses `pipeline/heart/nets.py`.
- `head` prepares again, from the original files and with far less simplification, the muscles, vessels and nerves of the face, the teeth, gums and nasal cartilages and the front of the eye. The forms are those of the source model; the fibres of the iris and the dark of the pupil are only colour, in `src/viewer/shaders.ts`.

## For teachers

You may project the atlas in class, print views of it, translate it and adapt it, at any institution, without asking. Two conditions: credit the origin, and keep the same licence on what you adapt and share.

Suggested credit for a slide or handout:

> Atlas Anatômico (anatomicalatlas.app), CC BY-SA 4.0. 3D model derived from Z-Anatomy and BodyParts3D.

In academic work, use the "Cite this repository" button on GitHub, which reads [CITATION.cff](CITATION.cff), and give the version and the date of access. To support an anatomical fact, cite the source given in the record, not the atlas.

Every structure has its own link: copy the address from the browser to take students straight to it.

## Licences and credits

| What | Licence |
|---|---|
| Code: `src/`, `scripts/`, `index.html`, configuration and the scripts of `pipeline/` | GPL-3.0-only ([LICENSE](LICENSE)) |
| Content: `content/`, `public/models/`, `pipeline/text/`, `pipeline/heart/neck.json`, `docs/` | CC BY-SA 4.0 ([LICENSE-CONTENT](LICENSE-CONTENT)) |
| Typefaces: `public/fonts/` | SIL OFL 1.1 ([OFL.txt](public/fonts/OFL.txt)) |
| Name, domain and icon of the atlas (`public/icon.svg`) | Outside the licences: a modified copy must use another name |

The 3D model derives from [Z-Anatomy](https://github.com/LluisV/Z-Anatomy) (CC BY-SA 4.0), which is based on BodyParts3D (CC BY 4.0); the uterus, uterine tubes and ovaries come from the Human Reference Atlas (CC BY 4.0). The shapes of the kidney and of the inner ear were made over reference models with a non-commercial licence: check this before any commercial use. Full credits, source versions and changes, in Portuguese: [ATTRIBUTION.md](ATTRIBUTION.md).

## Contributing

Corrections are welcome, above all from physicians, anatomists and teachers, always with a source. Start with [CONTRIBUTING.md](CONTRIBUTING.md).

## How the project is sustained

The atlas is non-profit. There is no paywall, no subscription and no locked content.
