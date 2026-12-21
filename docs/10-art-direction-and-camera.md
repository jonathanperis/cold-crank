# 10 — Direção de Arte, Câmera e Legibilidade Visual

Em **Cold Crank**, cerca de 70% da tela é neve e concreto sob nevasca. Por isso, a direção de arte existe em primeiro lugar para **legibilidade de gameplay** — o jogador precisa bater o olho em uma rua e saber em meio segundo o que está aquecido, o que está gelificado, quem é quem e onde está o fogo.

---

## 1. Câmera e Escala (Decisões Fechadas)

### 1.1. Câmera 3D Top-Down Tática com Rotação Livre + Zoom Estratégico
A câmera se adapta continuamente à escala da cidade (do combate rua-a-rua até a metrópole de escala ilimitada):

| Faixa de Zoom | Ângulo de Inclinação | Foco de Gameplay | Comportamento Visual |
| :--- | :---: | :--- | :--- |
| **Zoom Tático (Próximo)** | `~45° – 50°` | Combate urbano em escombros, micro de *half-tracks*/tanques, inspeção de válvulas e turnos | Máximo detalhe de partículas, faróis volumétricos, cobertura em ruínas e cidadãos caminhando |
| **Zoom de Distrito (Padrão)** | `~55° – 65°` | Construção de quarteirões, oleodutos, caldeiras, limpa-neves e defesa de fronteira | Equilíbrio entre silhueta arquitetônica, leitura das ruas e movimentação de comboios |
| **Zoom Estratégico (Metrópole)** | `~75° – 80°` | Gestão de múltiplos distritos, linhas de trem blindado, frentes simultâneas e mapa infinito | Unidades e prédios convergem para **ícones táticos de alto contraste** + overlays de calor, fluido e radar |

- **Rotação livre em 360°:** Essencial para inspecionar ruas estreitas atrás de blocos brutalistas altos e avaliar linhas de tiro entre escombros.

### 1.2. Escala de "Diorama Tático"
- **Decisão fechada:** Cidadãos e veículos são **~1.5× a 2× sobredimensionados** em relação às fachadas dos prédios (que são levemente compactados em altura monumental).
- **Por quê:** Garante que esquadrões em cobertura de escombros, trabalhadores caminhando na troca de turno e limpa-neves abrindo estradas sejam claramente visíveis no zoom padrão **sem depender exclusivamente de ícones flutuantes**.

---

## 2. Estilo Visual: Brutalismo Estilizado Tátil (1920–1950)

### O que É
- **Geometria Monolítica e Angular:** Concreto despejado em blocos chanfrados, chapas grossas de aço rebitado, chaminés retangulares/cilíndricas pesadas, tubulações robustas expostas e veículos com perfil quadrado/inclinado.
- **Superfícies Táteis de Alto Contraste:** Ferrugem escura, fuligem de diesel, manchas de óleo nas vias e **acúmulo procedural de neve nas faces superiores** (viabilizado por shader global de normal voltada para cima, ideal para `MultiMeshInstance3D` em Godot 4).
- **Iluminação Dramática:** Contraste constante entre o ambiente frio (azul-aço / cinza-tempestade) e pontos quentes intensos (faróis, janelas de habitações aquecidas, fornalhas de caldeiras e incêndios químicos).

### O que NÃO É
- **Não é Steampunk:** Zero latão polido, zero engrenagens expostas decorativas, zero estética vitoriana ou torres circulares centrais de vapor.
- **Não é Fotorrealismo AAA Pesado:** Evita micro-ruído fotográfico caro de produzir e que prejudica leitura rápida em RTS com 30+ prédios destrutíveis.
- **Não é Low-Poly Cartunesco:** Nada de cores saturadas infantis ou proporções caricatas — o tom é industrial, frio, denso e utilitário.

---

## 3. Paleta de Cores e Linguagem Semântica (Regra 60-30-10)

| Camada | Proporção | Cores de Referência | Papel Visual e de Gameplay |
| :--- | :---: | :--- | :--- |
| **Ambiente Frio** | **60%** | Neve Gelo `#DCE6EE` · Tempestade `#6D8091` · Sombra Petróleo `#1B2631` | Fundo neutro e frio que faz toda luz quente e acento de cor "saltar" na tela |
| **Arquitetura & Aço** | **30%** | Concreto Bruto `#4A5056` · Aço Chumbo `#2B3036` · Ferrugem Óleo `#5C3B28` · Fumaça `#121417` | Peso brutalista, silhuetas fortes contra a neve e distinção clara de estradas limpas vs. cobertas |
| **Calor & Diesel Comum** | **~5%** | Âmbar Caldeira `#F29F3D` · Farol Quente `#FFD27D` | Janelas aquecidas, caldeiras ativas, faróis de limpa-neves/tanques, dutos com Diesel Comum fluindo |
| **Químicos & Diesel Aditivado** | **~3%** | Ciano Industrial `#3FD1E8` · Azul-Químico `#1D8EA8` | Medidores de válvulas com **Diesel Aditivado**, Plantas Químicas e mochilas/braçadeiras de Engenheiros |
| **Crise, Alarme & Fogo** | **~2%** | Vermelho Alarme `#D93829` · Chama Química `#FF6B1A` · Geada Opaca `#B8E6FF` | Alarme Local, integridade crítica, explosão/incêndio químico e crosta cristalina de **gelificação** |

---

## 4. Leitura Visual de Estados no Mundo (Diegética — Sem Abrir Menus)

### 4.1. Infraestrutura de Diesel e Integridade
- **Oleoduto com Diesel Comum:** Fluxo silencioso com lâmpadas de pressão **âmbar** nas juntas/válvulas.
- **Oleoduto com Diesel Aditivado:** Anéis/medidores **ciano** nas válvulas e tanques do segmento.
- **Segmento / Motor Gelificado (*Cold Crank*):** Crosta espessa de **geada cristalina opaca**, lâmpada piscando em azul-pálido/apagada e (em veículos) escape tossindo fumaça cinza intermitente.
- **Dano Parcial (`3 Faixas`):**
  - *Danificado (`69–30%`):* Rachaduras escuras no concreto, pequenas colunas de fumaça cinza e janelas parcialmente apagadas.
  - *Crítico (`29–1%`):* Faíscas/chamas internas contidas + giroflex **vermelho** (especialmente em Tanques cheios e Fábricas de Munição).
  - *Ruína (`0%`):* Pilha geométrica de concreto quebrado + projeção translúcida do **Blueprint** (cor muda conforme o destino: azul/branco = Reconstruir, amarelo = Canibalizar, laranja-tático = Fortificar).

### 4.2. Degradação Visual pelos 4 Degraus Climáticos
1. **Frio Moderado (`-10°C` a `-20°C`):** Céu limpo-nublado de aço, sombras definidas, neve parada no solo.
2. **Frio Intenso (`-25°C` a `-35°C`):** Vento perceptível, neve fina diagonal, vapor denso nos escapamentos.
3. **Nevasca Severa (`-40°C` a `-50°C`):** Neve densa quase horizontal, névoa fria reduzindo visibilidade óptica, faróis dos veículos cortando cones de luz âmbar no branco.
4. **Zero Branco (`-60°C+`):** Saturação quase monocromática fora das zonas de calor — apenas caldeiras, faróis, incêndios químicos e blips de **Radar** furam a parede branca.

---

## 5. Silhuetas: 4 Classes de Cidadãos e 3 Facções Rivais

### 5.1. As 4 Classes de Cidadãos (Leitura no Zoom Tático/Médio)
| Classe | Silhueta & Equipamento | Acento de Cor |
| :--- | :--- | :--- |
| **Operário** | Casaco industrial pesado, postura de carga/ferramenta | Cinza-chumbo + capacete ocre-sujo |
| **Engenheiro** | Sobretudo técnico longo + mochila de válvulas/ferramentas | Azul-petróleo escuro + marcador **ciano** |
| **Motorista** | Jaqueta de couro/óleo + óculos de proteção *(normalmente visível via cabine iluminada do veículo)* | Marrom-óleo escuro + farol âmbar |
| **Soldado** | Capote militar estruturado + capacete de trincheira + fuzil longo | Verde-aço escuro + contorno metálico |
| **Milícia (Emergência)** | Mesmo modelo do Operário carregando rifle improvisado | Capacete ocre + **braçadeira vermelha** |

### 5.2. Contraste Visual das 3 Facções Rivais
| Facção Rival | Linguagem Arquitetônica / Veicular | Acento Visual Instantâneo |
| :--- | :--- | :--- |
| **1. Nômades Motorizados** | *Half-tracks* modificados, gaiolas soldadas improvisadas, lâminas de arado serrilhadas, caminhões-tanque remendados | Aço oxidado/ferrugem + **faróis amarelo-agressivo** |
| **2. Estados Industriais de Trincheira** | Concreto militarizado pesado, casamatas retangulares, canhões longos e tanques lentos de blindagem espessa | Cinza-grafite militar + **faixas carmesim-escuro** |
| **3. Consórcios Ferroviários** | Locomotivas colossais, torres extratoras metálicas, lança-chamas pesados e projetores de fumaça | Blindagem preta/chumbo + **listras amarelo-preto de perigo (*hazard stripes*)** |

---

## 6. Concept Arts de Referência (`docs/concepts/`)

### 6.1. Metrópole Brutalista na Nevasca (Câmera Tática + Escala Diorama + Paleta 60-30-10)
![Metrópole Brutalista na Nevasca](concepts/01-metropolis-blizzard.jpg)
- Valida a câmera 3D top-down (`~45°–50°`), blocos habitacionais com janelas âmbar, caldeiras fumegantes, oleodutos elevados com indicadores **ciano** de aditivado, limpa-neve abrindo via para trabalhadores e estação de trem blindado ao fundo.

### 6.2. Linha de Maquinário Pesado e Trem Blindado (Escala & Linguagem Industrial)
![Linha de Veículos e Trem Blindado](concepts/02-vehicles-and-train.jpg)
- Valida a silhueta brutalista 1920–1950 compartilhada entre logística civil e guerra: Limpa-Neve de lâmina em V, *Half-Track* logístico, Trator de Escombros com gaiola, Tanque Médio com tambor ciano de diesel de inverno e Locomotiva + Vagão de Artilharia Blindado.

### 6.3. Combate Urbano em Escombros + Incêndio Químico + Engenheiros sob Fogo
![Combate Urbano em Escombros e Incêndio Químico](concepts/03-urban-rubble-combat.jpg)
- Valida todos os sistemas de combate no mesmo mapa: infantaria abrigada em ruína fortificada, tanque avançando na avenida, tanque de reserva rompido gerando incêndio químico (anel de neve derretida + muro opaco de fumaça preta) e Engenheiros com mochila ciano correndo para fechar a válvula de isolamento.

### 6.4. Estudo Comparativo das 3 Facções Rivais
![Estudo Visual das 3 Facções Rivais](concepts/04-rival-factions-study.jpg)
- Valida o contraste imediato em combate: **Nômades Motorizados** (ferrugem/sucata + faróis amarelos), **Estados Industriais de Trincheira** (concreto/aço cinza + faixas carmesim) e **Consórcios Ferroviários** (trem fortaleza + listras amarelo-preto de perigo + armas incendiárias/fumígenas).

### 6.5. Folha de Silhuetas dos 8 Prédios-Âncora (Guia de Volume para o *Greybox*)
![Folha de Silhuetas dos Prédios-Âncora](concepts/05-key-buildings-sheet.jpg)
- Valida diferenciação instantânea de silhueta no zoom tático: *(topo)* Caldeira de Distrito, Refinaria/Planta Química (tanques ciano), Estufa Industrial Aquecida e Bloco Habitacional Brutalista; *(base)* Hospital, Fábrica de Produção Dupla (teto dente-de-serra + ponte rolante), Torre de Rádio/Radar e Bunker Fortificado.
- *Nota de produção 3D (legal):* Na modelagem final do **Hospital**, substituir a cruz vermelha sobre concreto claro por um emblema médico industrial próprio (ex.: cruz branca/âmbar em placa escura ou símbolo de abrigo térmico) para conformidade com as restrições de uso do emblema da Cruz Vermelha (Convenções de Genebra).

### 6.6. Folha das 4 Classes de Cidadãos + Milícia de Emergência
![Folha das 4 Classes de Cidadãos e Milícia](concepts/06-citizens-classes-sheet.jpg)
- Valida leitura imediata de papel no frio: **Operário** (casaco chumbo + capacete ocre), **Engenheiro** (sobretudo azul-petróleo + braçadeira/cilindro **ciano** de aditivo), **Motorista** (jaqueta de couro/óleo + manivela literal de *cold crank*), **Soldado** (capote aço-oliva + capacete de trincheira) e **Milícia** (uniforme do Operário + **braçadeira vermelha** + fuzil).

---

## 7. Production 3D, Material & Lookdev v4 Pipeline (Implemented)

- **49/49 Gold-Master Turnaround Sheets (`docs/concepts/assets/` + raw archive in `docs/concepts/raw/`):**
  - Every building (`28`), vehicle (`9`), articulated part (`7`), and citizen (`5`) has a normalized `1600×900` 2×2 multi-angle orthographic turnaround sheet verified free of Red Cross symbols (Geneva-safe golden-amber hospital emblem), overhead power lines, and electrical icons.
- **Hybrid 39/39 Hyper3D Rodin + 10 Modular PBR 3D Assets (`src/game/assets/meshes/`):**
  - **15 Hero Buildings** sculpted via `fal-ai/hyper3d/rodin/v2` (`20,000` native tris, 2K diffuse / 1K normal+ORM) + **10 Hero Buildings**, **8 Vehicles**, and **4 Citizens** sculpted via `fal-ai/hyper3d/rodin` (v1, `~20K` veh / `~24.4K` bld / `~8K` cit), plus `veh_snowplow` and `cit_engineer` on Rodin v1.
  - **10 Modular Infrastructure & FX Parts** (`bld_pipe`, `bld_heated_pipe`, `bld_rail_track`, `part_*`) generated via Blender 5.3.0 with `COLOR + UV + UV2` channels.
  - Post-processed via `tools/assets/studio/postprocess_glb.py` exporting valid `UV0`, MikkTSpace tangents, `COLOR_0` material-class alpha, and `UV2` BVH-raycast AO + dihedral curvature wear, all grounded at `min_z = 0.000`.
  - **5-Tile Urban Spacing Rule:** Full building footprints are capped `<= 4.05 m` (`bld_train_station` widened to `4.65 m` straddling rail beds) paired with Chebyshev `>= 5` placement clearance in `SimulationWorld.CanPlaceBuildingAt` so crisp `1.0–1.5 m` snowy alleys separate every building.
- **9-Map 2048×2048 NB3 Toroidal Seamless PBR Suite (`src/game/assets/textures/`):**
  - Baked by `tools/assets/build_pbr_textures.py` from 5 Nano Banana 3 flat orthographic albedos + 4 pixel-aligned depth plates (`docs/concepts/raw/materials/`) using wrap-around Scharr gradients, periodic Gaussian blur, and symmetric cosine edge cross-fading (`brutalist_{concrete,steel,snow,glass}_{detail,normal}.png` + `brutalist_road_detail.png`).
- **Lookdev v4 & Runtime Shaders (`src/game/scenes/main.tscn`, `src/game/shaders/`):**
  - Dynamic `ProceduralSkyMaterial` + `Sky` IBL (`reflected_light_source = 2`), ACES filmic contrast, SSAO, subtle HDR bloom, aerial perspective fog, and 6 non-shadow-casting grounded `HearthLight` omni lights (`y = 1.05 m`).
  - `brutalist_pbr.gdshader` detects linear-space warm amber windows/furnaces and cyan beacons on baked Rodin albedo maps; `snow_ground.gdshader` blends isotropic dual-rotated NB3 sastrugi snow, domain-warped glazed thermal halos, and snow-dusted slate avenues; `headlight_pool.gdshader` scales beam opacity with `day_blend`.
  - Floating legacy `Part_1` radar dish is hidden automatically when `bld_radar` uses baked Rodin PBR, and `SimBridgeNode.cs` restricts `part_halftrack_turret` (`case 2`) strictly to actual half-tracks (never armored trains or artillery).
