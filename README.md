# Magnetic Telescoping Monitor Stand (3D-printable)

**English** · [Português](#português)

A 3D-printable magnetic tripod for portable monitors. The monitor snaps onto a magnet at the top of a 4-section telescoping mast (magnet height 19–50 cm), and the tripod folds down to 28 cm for travel. Every part prints without supports on a Bambu Lab A1.

![Overview of the stand: open with a monitor, seen from behind, and collapsed](docs/images/overview_en.png)

## Demo

| In use | Magnet head and lock rings |
|:---:|:---:|
| ![The printed stand holding a portable monitor, filmed all around](docs/media/demo.gif) | ![Close-up of the magnet head on the monitor and the lock rings](docs/media/closeup.gif) |
| [MP4 video](docs/media/demo.mp4) | [MP4 video](docs/media/closeup.mp4) |

## Photos

| | |
|:---:|:---:|
| ![The printed stand holding an Arzopa portable monitor](docs/media/photo-1.jpg) | ![Back view: magnet head, lock rings and tripod](docs/media/photo-2.jpg) |

---

## English

### Features

- **Height:** magnet center from 19 cm to 50 cm, set by four telescoping tubes (38 / 31 / 23 / 16 mm) and three snap-on lock rings with knobs.
- **Tripod:** the legs open to a built-in stop at 61°, so the feet sit flat on the table 13 cm from the center. Folded, the whole stand is 28 cm long.
- **Magnetic mount:** a Ø32 mm pot magnet on the stand and a steel washer stuck to the back of the monitor. Designed for 15.6–16" portable monitors of about 0.75–0.9 kg; it was built around an Arzopa 15.6".
- **Printing:** every part prints in PETG without supports, on any printer with a 256 mm bed (made for the Bambu Lab A1).
- **Parametric source:** the Python model checks every fit, the assembly path and every screw and nut on each build.

### Printed parts (`stl/`)

| # | File | Qty | Notes |
|---|---|:---:|---|
| 1 | `01_tube_A_base_with_hub.stl` | 1 | Base tube with the leg hub |
| 2 | `02_tube_B.stl` | 1 | |
| 3 | `03_tube_C.stl` | 1 | |
| 4 | `04_tube_D.stl` | 1 | Prints standing (173 mm tall) |
| 4 (alt.) | `04_tube_D_ALT_print_lying_down.stl` | (1) | **Print this one or the standard tube D, not both.** It prints lying down with a flat side on the bed: more reliable and stronger. |
| 5 | `05_magnet_head.stl` | 1 | |
| 6 | `06_leg_x3.stl` | 3 | |
| 7 | `07_knob_x3.stl` | 3 | |
| 8 | `08_antislip_pad_TPU_optional.stl` | 1 | Optional, TPU only |
| 9–11 | `09_lock_ring_A.stl`, `10_lock_ring_B.stl`, `11_lock_ring_C.stl` | 1 each | |

About 230–240 g of PETG in total. `assembly/` contains the assembled stand (open and collapsed). GitHub can show these files in 3D.

![Parts oriented for printing](docs/images/parts_en.png)

### Hardware

| Qty | Item | Used in |
|:---:|---|---|
| 7 | M4 × 25 hex head bolt | 3 knobs, 3 leg pivots, 1 head |
| 4 | M4 hex nut (7 mm) | 3 lock rings, 1 head |
| 3 | M4 nyloc nut | 3 leg pivots |
| 1 | M5 × 25 countersunk (flat head) screw | magnet |
| 1 | M5 hex nut (8 mm) | magnet |
| 1 | Ø32 mm pot magnet with M5 countersunk hole (7–8 mm thick) | head |
| 1 | Wide M12 washer, Ø44 × 2 mm, **plain or zinc-plated steel**. Stainless (A2/304) is not magnetic, so it will not work. | back of the monitor |
| – | 3M VHB 4910 double-sided tape | washer to monitor |
| 3 | Ø8 mm self-adhesive silicone bumpers | feet |

**Tools:** 7 mm wrench (or pliers), Phillips screwdriver, super glue, isopropyl alcohol.

### Cost

A comparable commercial magnetic travel stand sells for **R$ 268.87** on Amazon Brazil (December 2026). This one costs about **R$ 74** in materials, about 27% of that price, a saving of about R$ 195.

The table counts only what goes into one stand: the filament by weight and the hardware by the units used, at December 2026 prices in Brazil.

| Item | Used | Approx. cost |
|---|:---:|---:|
| Budget PETG filament (R$ 66.90 per kg) | ≈ 240 g | R$ 16.06 |
| Ø32 mm pot magnet with M5 countersunk hole | 1 | R$ 43.00 |
| M4 × 25 hex bolt, stainless | 7 | R$ 7.00 |
| M4 hex nut, stainless | 4 | R$ 1.20 |
| M4 nyloc nut, stainless | 3 | R$ 1.50 |
| M5 × 25 countersunk screw | 1 | R$ 1.00 |
| M5 hex nut | 1 | R$ 0.30 |
| Wide M12 washer, zinc-plated steel (Ø44 mm) | 1 | R$ 2.00 |
| 3M VHB 4910 tape | ≈ 10 cm | R$ 1.20 |
| Ø8 mm silicone bumpers | 3 | R$ 0.60 |
| **Total** | | **≈ R$ 73.86** |

Shipping and electricity are not included. Screws, nuts, tape and bumpers are sold in packs, so the first purchase costs more, but most of it is left over for other projects.

### Print settings (Bambu Studio)

- **Machine:** Bambu Lab A1, 0.4 mm nozzle, textured PEI plate.
- **Material:** PETG (Generic PETG is fine). TPU only for the optional pad.
- **Process:** 0.20 mm Standard @BBL A1, with these changes:
  - 4 wall loops
  - 5 top layers and 4 bottom layers
  - 25% gyroid infill
- **Supports:** off.
- **Brim:** outer brim only, 5 mm.
- **Orientation:** import the files as they are. They are already oriented, so **do not use auto-orient**. The tubes stand on their flange, the rings and legs lie flat, and the head lies on its back with the magnet recess facing up.
- **Tall tubes:** Silent mode helps on the plates with tubes A to D. If the standing tube D wobbles or comes loose, print `04_tube_D_ALT_print_lying_down.stl` instead.

Suggested plates (print plate 1 first to test the fits):

1. Tube C, tube D and ring C
2. Tube A, tube B, ring A and ring B
3. Head, 3 legs and 3 knobs

### Assembly

The illustrated guide is three sheets, also in [`docs/assembly-guide/en/`](docs/assembly-guide/en/):

![Assembly sheet 1: parts and hardware](docs/assembly-guide/en/1_parts_and_hardware.png)
![Assembly sheet 2: steps 1 to 6](docs/assembly-guide/en/2_steps_1-6.png)
![Assembly sheet 3: steps 7 to 12](docs/assembly-guide/en/3_steps_7-12.png)

Things that are easy to get wrong:

- **Tubes go in from below:** D into C, then C into B, then B into A through the hub. Each flange stays trapped inside the next tube.
- **Lock rings before the head:** fit ring A, then B, then C before you mount the head, or the rings will not pass over it.
- **Nyloc nut on the recess side:** on each leg pivot, the nyloc nut goes on the side with the hex recess.
- **Wait for the tape:** after sticking the washer to the monitor with VHB tape, wait 24 h before hanging the monitor.

### Use

- **Set up:** open the legs to the stop, with one leg pointing forward under the screen.
- **Adjust height:** loosen the knob, slide the tube up or down, then tighten.
- **Remove the monitor:** slide or twist it off rather than pulling it straight away from the magnet.
- **Portrait mode:** keep the magnet at 25 cm or higher.

### Source code (`src/`)

The model is parametric Python ([manifold3d](https://github.com/elalish/manifold), [shapely](https://shapely.readthedocs.io), [trimesh](https://trimesh.org)). The main dimensions and clearances are at the top of `src/stand.py`.

```bash
pip install -r requirements.txt
cd src
python build.py          # rebuilds stl/ and assembly/ and runs all fit and hardware checks
python make_previews.py  # docs/images
python guide.py          # docs/assembly-guide (needs gcc and cairo)
```

### Changelog

- **v2.2:** added an alternative tube D that prints lying down (solid, with a flat side on the bed).
- **v2.1:** magnet head: flat recesses on both sides, so the M4 nut fits and the M4 × 25 bolt reaches it. Added automatic hardware checks.
- **v2:** separate snap-on lock rings, so the tubes can be nested from below.

This is an independent design, inspired by commercial magnetic travel monitor stands, and it is not affiliated with any manufacturer.

---

## Português

[English](#english) · **Português**

Um tripé magnético para monitor portátil, feito para impressão 3D. O monitor gruda num ímã no topo de um mastro telescópico de 4 tubos, com o centro do ímã entre 19 e 50 cm de altura. Fechado, o tripé fica com 28 cm, bom para viagem. Nenhuma peça precisa de suporte na Bambu Lab A1.

![Visão geral: aberto com monitor, visto por trás e fechado](docs/images/overview_pt-br.png)

### Características

- **Altura:** centro do ímã de 19 a 50 cm, com quatro tubos telescópicos (38 / 31 / 23 / 16 mm) e três anéis de trava com knob.
- **Tripé:** as pernas abrem até um batente a 61°, e os pés ficam planos na mesa, a 13 cm do centro. Fechado, o suporte inteiro tem 28 cm.
- **Fixação magnética:** um ímã com copo de Ø32 mm no suporte e uma arruela de aço colada na traseira do monitor. Feito para monitores portáteis de 15,6–16" com cerca de 0,75–0,9 kg; o projeto foi pensado para um Arzopa de 15,6".
- **Impressão:** todas as peças saem em PETG sem suporte, em qualquer impressora com mesa de 256 mm (feito para a Bambu Lab A1).
- **Código paramétrico:** o modelo em Python confere todos os encaixes, o caminho de montagem e cada parafuso e porca a cada build.

### Peças impressas (`stl/`)

| # | Arquivo | Qtd | Observação |
|---|---|:---:|---|
| 1 | `01_tube_A_base_with_hub.stl` | 1 | Tubo da base com o hub das pernas |
| 2 | `02_tube_B.stl` | 1 | |
| 3 | `03_tube_C.stl` | 1 | |
| 4 | `04_tube_D.stl` | 1 | Imprime em pé (173 mm de altura) |
| 4 (alt.) | `04_tube_D_ALT_print_lying_down.stl` | (1) | **Imprima este ou o tubo D normal, não os dois.** Ele imprime deitado, com uma face plana na mesa: mais garantido e mais forte. |
| 5 | `05_magnet_head.stl` | 1 | Cabeça do ímã |
| 6 | `06_leg_x3.stl` | 3 | Pernas |
| 7 | `07_knob_x3.stl` | 3 | |
| 8 | `08_antislip_pad_TPU_optional.stl` | 1 | Opcional, só em TPU |
| 9–11 | `09_lock_ring_A.stl`, `10_lock_ring_B.stl`, `11_lock_ring_C.stl` | 1 de cada | Anéis de trava |

São cerca de 230–240 g de PETG no total. A pasta `assembly/` tem o suporte montado, aberto e fechado. O GitHub mostra esses arquivos em 3D.

![Peças orientadas para imprimir](docs/images/parts_pt-br.png)

### Ferragens

| Qtd | Item | Onde vai |
|:---:|---|---|
| 7 | Parafuso M4 × 25 cabeça sextavada | 3 knobs, 3 pivôs das pernas, 1 cabeça |
| 4 | Porca M4 sextavada (chave 7) | 3 anéis de trava, 1 cabeça |
| 3 | Porca parlock M4 | 3 pivôs das pernas |
| 1 | Parafuso M5 × 25 cabeça chata (escareada) | ímã |
| 1 | Porca M5 sextavada (chave 8) | ímã |
| 1 | Ímã com copo Ø32 mm, furo escareado M5 (7–8 mm de espessura) | cabeça |
| 1 | Arruela larga M12, Ø44 × 2 mm, **de aço comum ou zincado**. Inox (A2/304) não é magnético e não funciona. | traseira do monitor |
| – | Fita dupla face 3M VHB 4910 | arruela no monitor |
| 3 | Pés de silicone adesivos Ø8 mm | pés |

**Ferramentas:** chave 7 mm (ou alicate), chave Phillips, super bonder, álcool isopropílico.

### Custo

Um suporte magnético de viagem comercial equivalente custa **R$ 268,87** na Amazon Brasil (dezembro de 2026). Este sai por cerca de **R$ 74** em material, uns 27% desse preço, uma economia de cerca de R$ 195.

A tabela conta só o que vai em um suporte: o filamento pelo peso e as ferragens pelas unidades usadas, com preços de dezembro de 2026 no Brasil.

| Item | Usado | Custo aprox. |
|---|:---:|---:|
| Filamento PETG barato (R$ 66,90 o kg) | ≈ 240 g | R$ 16,06 |
| Ímã com copo Ø32 mm, furo escareado M5 | 1 | R$ 43,00 |
| Parafuso M4 × 25 sextavado, inox | 7 | R$ 7,00 |
| Porca M4 sextavada, inox | 4 | R$ 1,20 |
| Porca parlock M4, inox | 3 | R$ 1,50 |
| Parafuso M5 × 25 cabeça chata | 1 | R$ 1,00 |
| Porca M5 sextavada | 1 | R$ 0,30 |
| Arruela larga M12 de aço zincado (Ø44 mm) | 1 | R$ 2,00 |
| Fita 3M VHB 4910 | ≈ 10 cm | R$ 1,20 |
| Pés de silicone Ø8 mm | 3 | R$ 0,60 |
| **Total** | | **≈ R$ 73,86** |

Frete e energia não estão incluídos. Parafusos, porcas, fita e pés são vendidos em pacotes, então a primeira compra sai mais cara, mas quase tudo sobra para outros projetos.

### Configurações de impressão (Bambu Studio)

- **Impressora:** Bambu Lab A1, bico 0,4 mm, mesa Textured PEI.
- **Material:** PETG (o Generic PETG serve). TPU só para o pad opcional.
- **Processo:** 0.20mm Standard @BBL A1, com estas mudanças:
  - 4 paredes (wall loops)
  - 5 camadas em cima e 4 embaixo
  - 25% de preenchimento gyroid
- **Suporte:** desligado.
- **Brim:** só por fora (outer brim only), 5 mm.
- **Orientação:** importe os arquivos como estão. Eles já vêm orientados, então **não use a orientação automática**. Os tubos ficam em pé sobre a flange, os anéis e as pernas deitados, e a cabeça deitada de costas, com o rebaixo do ímã para cima.
- **Tubos altos:** o modo Silent ajuda nas mesas com os tubos A a D. Se o tubo D em pé balançar ou soltar da mesa, imprima o `04_tube_D_ALT_print_lying_down.stl`.

Mesas sugeridas (imprima a mesa 1 primeiro para testar os encaixes):

1. Tubo C, tubo D e anel C
2. Tubo A, tubo B, anel A e anel B
3. Cabeça, 3 pernas e 3 knobs

### Montagem

O guia ilustrado tem três folhas, também em [`docs/assembly-guide/pt-br/`](docs/assembly-guide/pt-br/):

![Folha 1: peças e ferragens](docs/assembly-guide/pt-br/1_pecas_e_ferragens.png)
![Folha 2: passos 1 a 6](docs/assembly-guide/pt-br/2_passos_1-6.png)
![Folha 3: passos 7 a 12](docs/assembly-guide/pt-br/3_passos_7-12.png)

Os pontos em que é fácil errar:

- **Os tubos entram por baixo:** o D dentro do C, depois o C dentro do B, depois o B dentro do A, pelo hub. Cada flange fica presa dentro do tubo seguinte.
- **Anéis antes da cabeça:** coloque o anel A, depois o B, depois o C antes de montar a cabeça; com ela no lugar, os anéis não passam.
- **Parlock no lado do rebaixo:** em cada pivô de perna, a porca parlock vai no lado que tem o rebaixo sextavado.
- **Espere a fita:** depois de colar a arruela no monitor com a fita VHB, espere 24 h antes de pendurar o monitor.

### Uso

- **Montar no lugar:** abra as pernas até o batente, com uma perna para frente, embaixo da tela.
- **Ajustar a altura:** afrouxe o knob, suba ou desça o tubo e aperte.
- **Tirar o monitor:** deslize ou gire a tela em vez de puxar reto para longe do ímã.
- **Modo retrato:** deixe o ímã a 25 cm ou mais.

### Código-fonte (`src/`)

O modelo é paramétrico, em Python ([manifold3d](https://github.com/elalish/manifold), [shapely](https://shapely.readthedocs.io), [trimesh](https://trimesh.org)). As medidas e folgas principais ficam no começo de `src/stand.py`.

```bash
pip install -r requirements.txt
cd src
python build.py          # refaz stl/ e assembly/ e roda todas as conferências de encaixe e ferragens
python make_previews.py  # docs/images
python guide.py          # docs/assembly-guide (precisa de gcc e cairo)
```

### Histórico

- **v2.2:** novo tubo D alternativo que imprime deitado (maciço, com uma face plana na mesa).
- **v2.1:** cabeça do ímã com rebaixos planos nas duas laterais, para a porca M4 entrar e o parafuso M4 × 25 alcançá-la. Entraram as conferências automáticas de ferragens.
- **v2:** anéis de trava separados, de encaixe, para os tubos poderem ser montados por baixo.

Este é um projeto independente, inspirado em suportes magnéticos de viagem vendidos no mercado, e não tem ligação com nenhum fabricante.
