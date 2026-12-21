# 13 — Arquitetura Técnica (`csharpc` AOT + GDExtension + Godot 4) e Plano do Vertical Slice

Este documento traduz os **12 Invariantes de Design** ([09-match-arc-and-foundation-matrix.md](09-match-arc-and-foundation-matrix.md)), a Direção de Arte ([10](10-art-direction-and-camera.md)), o HUD/UX ([11](11-ux-controls-and-hud.md)) e o Áudio ([12](12-audio-and-soundscape.md)) em um blueprint técnico 100% compilado pelo compilador nativo **[`csharpc`](https://github.com/jonathanperis/csharpc)** (Roslyn + LLVM 18).

---

## 1. Decisões Técnicas Fechadas

| Decisão | Escolha | Justificativa Técnica |
| :--- | :--- | :--- |
| **Compilador C# Nativo** | **`csharpc` (Roslyn + LLVM 18 `-O2` LTO)** | Compila **100% do código C# do jogo** direto para código de máquina nativo (`NativeLib=Shared`), gerando binários compactos, hardening nativo, baixo RSS e sem depender do runtime CoreCLR/Mono no build final |
| **Motor Visual & UI** | **Godot 4 Standard (C++ puro, sem Mono/.NET)** | Carrega o código C# compilado pelo `csharpc` via **GDExtension (C-ABI)**; entrega `MultiMeshInstance3D`, shaders `.gdshader` (Vulkan/Metal), HUD responsivo e `AudioServer` sem duplicar runtimes |
| **Modelo ECS** | **ECS / SoA Enxuto Próprio (100% C# AOT-safe)** | Structs *unmanaged* em arrays densos + *sparse-set* tipado, **zero reflexão** e **zero dependências externas de ECS** — garante compatibilidade total com *closed-world AOT* do `csharpc` e maximiza LTO/SIMD no LLVM 18 |
| **Simulação Desacoplada** | **`ColdCrank.Simulation` (C# puro — ZERO Godot)** | Toda regra de jogo, clima, fluidos, turnos e IA roda em biblioteca pura, testada com **paridade diferencial byte-a-byte** entre `dotnet run` e executável nativo `ColdCrank.SimTests` compilado pelo `csharpc` |
| **Taxa de Simulação** | **Fixed Timestep `10 Hz` + Interpolação `60+ FPS`** | Em velocidade `4×`, roda apenas `40 ticks/s` — sustenta 5.000+ cidadãos e dezenas de chunks com determinismo total para Save/Load |
| **Alvos Steam** | **`win-x64` · `linux-x64` (SteamOS/Deck) · `osx-arm64`** | 100% alinhado aos targets já verdes no CI do `csharpc` |
| **Visual do Vertical Slice** | **49/49 Turnarounds + 39/39 Rodin 3D + 9/9 NB3 2K PBR** | 39 hero meshes `.glb` via Hyper3D Rodin + 10 modulares PBR via Blender `5.3.0` (`COLOR+UV+UV2`), 9 texturas 2K NB3 toroidal seamless, Lookdev v4 Sky IBL e HUD brutalista 1940s em `src/game/assets/ui/` |

---

## 2. Estrutura de Projetos e Fronteira (`csharpc` GDExtension ↔ Godot 4)

```text
cold-crank/
├── docs/                          # GDD v2 + Pré-Produção (docs 01–13 + concepts/)
├── src/
│   ├── ColdCrank.Simulation/      # C# puro (.NET / csharpc) — ZERO referência a Godot
│   │   ├── Core/                  # SimulationWorld, TickClock (10 Hz), CommandQueue, Seed/Rng
│   │   ├── Ecs/                   # SoA/SparseSet Store próprio 100% AOT-safe (zero reflexão)
│   │   ├── Data/                  # Catálogo Data-Driven (BuildingDef, UnitDef, ClimateDef)
│   │   ├── World/                 # ChunkManager (64×64), SurfaceGrid, ThermalGrid, VisibilityGrid
│   │   ├── Networks/              # PipelineNetworkGraph (Segment Solver), RoadRailGraph, FlowFieldCache
│   │   ├── Components/            # Structs unmanaged (blittable) p/ máximo cache locality e SIMD
│   │   ├── Systems/               # Pipeline determinístico de 10 Hz (10 sistemas ordenados)
│   │   ├── Snapshots/             # RenderBuffers planos (blittable), DirtyChunkMasks, AudioEventQueue
│   │   └── Persistence/           # Save/Load binário/UTF-8 portável (Seed + Diffs + WorldState)
│   ├── ColdCrank.GdExtension/     # C# compilado pelo csharpc (-p:NativeLib=Shared)
│   │   ├── EntryPoint.cs          # [UnmanagedCallersOnly(EntryPoint="coldcrank_gdextension_init")]
│   │   ├── GdNativeAbi.cs         # Bindings C-ABI enxutos para GDExtension (delegate* unmanaged)
│   │   ├── SimBridgeNode.cs       # Ponte GDExtension: recebe Commands, expõe RenderBuffers/Textures
│   │   └── Platform/              # IPlatformServices (NullPlatformServices / SteamPlatformServices)
│   ├── ColdCrank.SimTests/        # Console runner sem reflexão (roda em `dotnet run` E binário nativo `csharpc`)
│   └── game/                      # Projeto Godot 4 Standard (cenas .tscn, shaders .gdshader, UI, áudio)
│       ├── bin/                   # coldcrank.gdextension + libcoldcrank.{dylib,so,dll} (gerado por csharpc)
│       ├── scripts/               # GDScript ultra-fino apenas p/ cola de HUD/câmera/cena (ZERO regra de jogo)
│       ├── scenes/                # Main, TacticalCamera3D, HUD Brutalista, Overlays F1–F5
│       ├── shaders/               # Neve por normal, Heatmap F1, Fluidos F2, Nevasca/Fumaça
│       └── audio/                 # 4 Buses + Ducking + sinais mecânicos base
└── ColdCrank.sln
```

### Contrato de Build e Execução com `csharpc`

```mermaid
flowchart LR
    Sim["ColdCrank.Simulation<br/>(C# puro · ECS/SoA AOT-safe)"] --> Build["csharpc -O2<br/>(NativeLib=Shared · LLVM 18 LTO)"]
    Ext["ColdCrank.GdExtension<br/>([UnmanagedCallersOnly] C-ABI)"] --> Build
    Build --> Lib["libcoldcrank.dylib (osx-arm64)<br/>libcoldcrank.so (linux-x64)<br/>coldcrank.dll (win-x64)"]
    Lib -->|"GDExtension C-ABI"| Godot["Godot 4 Standard (C++)<br/>MultiMesh · .gdshader · HUD · Audio"]
    Sim --> Tests["ColdCrank.SimTests<br/>Paridade: dotnet run == csharpc native"]
```

### Contrato de Fronteira em Runtime (Fluxo Unidirecional)
- **Camada de Cola no Godot (`src/game/scripts/`):** Usa **GDScript ultra-fino exclusivamente para ligar botões do HUD, câmera e inputs** ao nó nativo `ColdCrankSimBridge` registrado pela GDExtension — **zero lógica de simulação em GDScript**, e evita reescrever manualmente centenas de bindings de `Control`/`Node3D` em C-ABI bruto.
- **Godot → Simulação:** Envia `Commands` blittable/imutáveis (`PlaceBuilding`, `SetValvePriority`, `ToggleValveAdditive`, `SetRuinDestiny`, `OrderUnits`, `SetDistrictPolicy`) para `CommandQueue`. Durante a **Pausa Tática (`0×`)**, comandos de planejamento/configuração aplicam imediatamente sem avançar ticks de tempo.
- **Simulação → Godot:** Expõe **arrays planos read-only (`Span` / ponteiros fixos)** de `RenderBuffers` (transforms `Prev`/`Curr` para interpolação `60+ FPS` no `MultiMeshInstance3D`), `DirtyChunkMasks` para atualizar as `ImageTexture` 2D dos Overlays `F1–F5`, `AlertQueue` hierarquizada e `AudioEventQueue` + densidade de chunk para os 4 Buses de áudio.

---

## 3. Regras de Código C# para 100% de Compatibilidade com `csharpc`

Para que o código compile de primeira no `csharpc` com máximo desempenho e zero `CSLLVM0001`/`CSLLVM0002`:
1. **Zero Reflexão em Runtime / Zero `Reflection.Emit`:** Sem serializers reflexivos ou registro dinâmico de componentes; serialização de Save/Load e tabelas de definições são explícitas (ou via `[JsonSerializable]` source-generated).
2. **Structs *Unmanaged* no Hot Path:** Todos os componentes do ECS/SoA, grids de chunk e pacotes de `RenderBuffer` são `unmanaged` (`struct` sem referências gerenciadas no loop quente), permitindo alocação contígua, `Span<T>`, SIMD do LLVM 18 e cópia direta para a fronteira C-ABI da GDExtension sem marshaling caro.
3. **Sem `dynamic`, sem `Assembly.Load`:** Tudo estático em *closed-world* — alinhado 100% ao modelo NativeAOT/`csharpc`.
4. **Testes Diferenciais Contínuos (Sem `xUnit`/Reflexão):** `ColdCrank.SimTests` é um **console runner determinístico sem reflexão** (lista explícita de cenários + asserts + hash do estado final), rodando idêntico em `dotnet run` e em executável nativo compilado via `csharpc -O2`, garantindo **saída idêntica byte a byte**.

---

## 4. Estruturas Espaciais e de Rede (Fora dos Componentes Soltos)

### 4.1. Chunks Procedurais (`64 × 64` Tiles)
- Gerados deterministicamente por `WorldSeed` em **anéis crescentes de risco/recompensa** (Zona 0 → Zona 1 → Zona 2+).
- Chunks não explorados não existem; chunks inativos entram em estado **Dormant**.
- Cada chunk ativo mantém 3 buffers 2D planos (`4096` células):
  1. **`SurfaceGrid`:** `SnowDepth (byte)`, `RubbleLevel (byte)`, `SpilledDiesel (byte)`, `FireIntensity (byte)`, `RoadTier (byte)`.
  2. **`ThermalGrid`:** Temperatura local (`short/float`), atualizada incrementalmente sob flag `DirtyThermal` para consulta `O(1)`.
  3. **`VisibilityGrid`:** `OpticalMask (byte)`, `RadarMask (byte)`, `SmokeDensity (byte)` — implementa exatamente as 3 camadas de [07-climate-and-visibility.md](07-climate-and-visibility.md).

### 4.2. Segment-Based Fluid Solver (`PipelineNetworkGraph`)
- Agrupa oleodutos entre **Válvulas de Isolamento** em **Segmentos Lógicos** (`PipeSegment`: `FluidType`, `IsHeated`, `IsGelified`, `Priority 1–3`, `StoredVolume`).
- Resolve distribuição de diesel em 3 passagens estritas (`Crítico → Normal → Baixo`) em microssegundos; em ruptura ou gelificação, aciona automaticamente a contagem regressiva dos `DieselReservoir` locais.

### 4.3. Navegação em 2 Níveis (`RoadRailGraph` + `FlowFieldCache`)
- **Macro (Veículos / Trens / Longa Distância):** *A\** hierárquico sobre grafo de estradas/trilhos com peso dinâmico conforme `SnowDepth` e `RubbleLevel`.
- **Micro (Distrito / Centenas de Cidadãos na Troca `2×12h`):** *Flow Fields* cacheados por destino frequente (Habitações, Refeitórios, Caldeiras, Abrigos de Alarme Local), invalidados apenas quando a `SurfaceGrid` do chunk muda.

---

## 5. Modelo ECS / SoA Próprio (100% AOT-Safe)

Em vez de arquétipos genéricos baseados em reflexão, a simulação usa **stores tipados por domínio (`ComponentPool<T>` com *sparse-set* denso)** para entidades de longa vida (`EntityId` geracional `uint32` = `index + generation`):

### 5.1. Construções, Integridade e Ruínas
- `Transform2D { FixedPos Prev, FixedPos Curr, byte RotationStep45 }`
- `BuildingIdentity { ushort DefId, int DistrictId, byte FactionId }`
- `StructuralIntegrity { float CurrentHp, float MaxHp, IntegrityBand Band }` *(`Intact / Damaged / Critical`)*
- Flags & Estados: `BuildingFlags` (bitmask compacta: `Operational`, `NeedsRepair`, `IsRubble`, `HasBlueprint`, `UnderLocalAlarm`) · `RubbleState { byte Destiny, float ClearProgress, float SalvageSteel }` · `GhostBlueprint { ushort TargetDefId, byte Priority }`
- `ShiftSchedule { byte Mode1x2xDouble, byte AssignedDay, byte AssignedNight, float RetoolProgress, byte DualMode }`
- `DieselReservoir { float CurrentVolume, float MaxVolume, FluidType Type, float CountdownSeconds }`
- `GreenhouseThermal { float InertiaRemaining, float CropProgress }`
- `LogisticsRequest { ResourceType Kind, float Requested, float AmountInTransit, byte Priority }`

### 5.2. Cidadãos e Pool Único
- `CitizenIdentity { CitizenClass Class, bool IsEmergencyMilitia, EntityId HomeBlock, EntityId WorkplaceOrUnit }`
- `CitizenVitals { float BodyTemp, float Hunger, float Health, float Morale, float FrontFatigue }`
- `CitizenRoutineState { RoutinePhase Phase, EntityId TargetEntity, float StateTimer }`
- `CitizenProfileComponent` *(M2 — estilo RollerCoaster Tycoon, zero GC)*: `{ uint NameSeed, byte AgeYears, CitizenTraitFlags Traits, float ColdToleranceMult/HungerRateMult/FatigueRateMult/MoraleRefusalFloor, byte RefusingDoubleShift/RecoveringFromHospital, int ShiftsCompleted/MealsEaten/HypothermiaEpisodes/PurgesCompleted, Thought0..3 + ThoughtTick0..3 }` + `CityEconomyState.ThoughtHistogram[16]` (*Vozes da Cidade*).

### 5.3. Unidades, Veículos e Combate
- `UnitMovement { float Speed, float MaxSpeed, byte LocomotionFlags, ColdCrankState EngineState }`
- `VehicleSupply { float Diesel, FluidType FuelKind, float Ammo, float FieldRations }`
- `CombatUnit { ushort UnitDefId, byte FactionId, EntityId CoverTarget, float Cooldown, bool RadarAssisted }`
- `SquadMember { int SquadId, ushort ControlGroupMask }`

---

## 6. Pipeline Determinístico de Execução (`10 Hz`)

Cada tick fixo executa 10 sistemas em ordem estrita:
1. **`CommandIngestionSystem`** — aplica comandos validados do jogador.
2. **`ClimateAndForecastSystem`** — avança turnos `2×12h`, degrau térmico (`-10°C` a `-60°C+`), acúmulo de neve na `SurfaceGrid` e previsão de Rádio.
3. **`ThermalAndFireSystem`** — atualiza `ThermalGrid`, inércia térmica de Estufas, degelo de neve e dano térmico de incêndios químicos.
4. **`PipelineFluidSystem`** — resolve *Segment Solver* (`Crítico → Normal → Baixo`), gelificação, contagens regressivas de tanques e degelo lento pós-nevasca.
5. **`CitizenRoutineAndVitalsSystem`** — trocas `2×12h`, Alarme Local (mantendo Caldeira/Hospital/Radar), fome, hipotermia, hospitais (Engenheiros) e *Fadiga de Front*.
6. **`LogisticsAndBlueprintSystem`** — limpa-neves, *half-tracks* (aço, munição, ração de campanha, diesel emergencial), trens, limpeza de escombros (Operários T1 / Tratores T2) e reparos automáticos.
7. **`VisibilityAndRadarSystem`** — recalcula `VisibilityGrid` (Óptica + Fumaça opaca + Radar).
8. **`CombatAndDestructionSystem`** — combate direto com cobertura, Artilharia (barragem no blip vs. cirúrgica com observador), dano em 3 faixas → `Ruína + Blueprint` e incêndios proporcionais ao volume de diesel.
9. **`RivalFactionAISystem`** — doutrinas dos 3 arquétipos (com simetria tática), conflito Rival × Rival e rádio diplomático.
10. **`SnapshotExportSystem`** — exporta `RenderBuffers`, `DirtyChunkMasks`, `AlertQueue` e `AudioEventQueue` pela ponte GDExtension.

---

## 7. Distribuição Multiplataforma Steam (Windows, macOS e Linux)

O jogo tem alvo explícito de entrega via **Steam nos 3 sistemas operacionais**, alinhado 100% aos targets nativos já validados no CI do `csharpc`:

| OS | Target `csharpc` / Steam Depot | Artefato Nativo | Status `csharpc` & Notas de Release |
| :--- | :--- | :--- | :--- |
| **Linux / SteamOS** | `linux-x64` *(+ `linux-arm64` opcional)* | `libcoldcrank.so` | **Pronto no `csharpc 0.2.0-alpha`** (`NativeLib=Shared` `.so` suportado via `Csharpc.Sdk`); Vulkan (Forward+); compatível com Steam Deck; caminhos `res://` minúsculos |
| **macOS** | `osx-arm64` *(Apple Silicon)* | `libcoldcrank.dylib` | **Pronto no `csharpc 0.2.0-alpha`** (`NativeLib=Shared` `.dylib` Mach-O suportado via `Csharpc.Sdk`); Metal (Forward+) + notarização |
| **Windows** | `win-x64` (`x86_64-w64-windows-gnu`) | `coldcrank.dll` | **Pronto no `csharpc 0.2.0-alpha`** (`NativeLib=Shared` `.dll` PE suportado via `Csharpc.Sdk`); Vulkan (Forward+) |

> **Nota de auditoria técnica (`csharpc v0.2.0-alpha`):** Os pacotes `csharpc`, `Csharpc.Sdk` e os RIDs (`linux-x64`, `linux-arm64`, `osx-arm64`, `win-x64`) na versão **`0.2.0-alpha`** (publicados no NuGet.org) já suportam `NativeLib=Shared` nos 3 sistemas operacionais (`.so`, `.dylib` e `.dll`). Com isso, o **`M0b`** (ponte GDExtension no Godot 4) está **desbloqueado em Linux, macOS e Windows**.

### Regras Cross-Platform Obrigatórias desde o `M0`
1. **Shaders `.gdshader` Padrão:** 100% portáveis entre Vulkan (Win/Linux) e Metal (macOS).
2. **`IPlatformServices` Desacoplado:** `NullPlatformServices` (dev/testes) e `SteamPlatformServices` (Steamworks via `[DllImport]` / `DirectPInvoke` no `csharpc`, nunca dentro de `ColdCrank.Simulation`) cobrindo **Steam Cloud Saves**, **Achievements** (ligados aos Marcos Estratégicos de [09](09-match-arc-and-foundation-matrix.md)) e *Rich Presence*.
3. **Saves Portáveis entre OS:** Gravados em `user://saves/`, sempre em **UTF-8**, **`CultureInfo.InvariantCulture`**, separadores `/` e endianness little-endian explícito (um save do macOS abre no Windows/Linux via Steam Cloud).
4. **UI Responsiva, Localização (`i18n`) & Case-Sensitivity:** Idioma base **inglês (`en`)** com suporte nativo a traduções em arquivo único [`src/game/localization/strings.csv`](../src/game/localization/strings.csv) carregado via `TranslationServer` do Godot 4 e sincronizado com o `LocalizationTable` AOT-safe da GDExtension via `apply_localization_utf8` (zero recompilação C# para novos idiomas; inspeções de tipo usam `get_entity_kind`). Todos os assets `res://` em minúsculas (`snake_case`/`kebab-case`) para Linux; HUD em `Control` containers testados em Retina/HiDPI, `16:9`, `16:10` (Steam Deck) e `21:9`.

### Placement Clearance & Visual Asset Budgets (Implemented)
- `SimulationWorld.CanPlaceBuildingAt` enforces tiered Chebyshev spacing (`minClearance = 4` -> `>= 5`-tile center-to-center between full buildings, `2` vs linear pipe/valve/rail infra, `1` between linear infra), covered by `ColdCrank.SimTests` starter-city invariants.
- `verify-m4.sh` gates all 49 canonical turnaround sheets in `docs/concepts/assets/`, all 49 `.glb` meshes in `src/game/assets/meshes/` (`COLOR + UV + UV2`, grounded `min_z`, desktop tri budgets `28K bld / 22K veh / 9K cit / 8K part`), and live frame pacing (`< 16.6 ms/frame`).
- `verify-m7.sh` gates all 9× 2048px NB3 toroidal seamless PBR texture maps (`brutalist_{concrete,steel,snow,glass}_{detail,normal}.png` + `brutalist_road_detail.png`), volumetric fire/smoke billboards, daylight-scaled vehicle headlight cones, and combat VFX queues.
5. **CI Multiplataforma:** GitHub Actions compilando e executando `ColdCrank.SimTests` (tanto `dotnet` quanto `csharpc -O2`) em `ubuntu-latest`, `macos-latest` e `windows-latest` desde o `M0`.

---

## 8. Plano do Vertical Slice Greybox (4 Milestones = Primeiros 30 Minutos)

| Milestone | Escopo Entregue (Compilado via `csharpc` + Jogável no Godot 4) | Critério de Sucesso (Definition of Done) |
| :--- | :--- | :--- |
| **M0a — Núcleo `csharpc` Headless** ✅ | `ColdCrank.sln`, ECS/SoA AOT-safe a `10 Hz`, Chunks `64×64`, `SurfaceGrid`/`ThermalGrid`, `SimSaveSerializer` (`CCSV` v1 binário little-endian), `ColdCrank.SimTests` (console sem reflexão) + CI nos 3 OS (`tools/verify-m0a.sh`) | Concluído: `21/21` testes com paridade byte-a-byte `dotnet == csharpc 0.2.0-alpha` (`PARITY_HASH=0x5175818CB3FBF04E`, `SAVE_BYTES=211132`, `SAVE_PARITY_HASH=0x2884E4C24475376D`) |
| **M0b — GDExtension + Câmera & Greybox** ✅ | `ColdCrank.GdExtension` (`NativeLib=Shared` via `Csharpc.Sdk 0.2.0-alpha`), Godot 4 Standard (`src/game/`), Câmera `45°–80°` (`360°`), Pausa `0×–4×`, Grade `90°/45°`, Overlays `F1/F2`, `AudioEventQueue` + áudio procedural portátil `audio_controller.gd` (`tools/build-gdextension.sh` + `tools/verify-m0b.sh`) | Concluído: `libcoldcrank.{dylib,so,dll}` carregada via C-ABI no Godot `4.7.2`, hash `0x5175818CB3FBF04E` preservado e 1.000+ entidades greybox via `MultiMesh` em `0,043 ms/frame` |
| **M1 — Núcleo Diesel, Neve & Turnos** *(Min 0–10)* ✅ | Poço → Refinaria Básica → Duto/Válvula/Tanque → Caldeira + Habitação + Estufa/Refeitório + Fundição + Cidadãos `2×12h` + Limpa-Neve limpando `SurfaceGrid` (`tools/verify-m1.sh`) | Concluído: 3 dias in-game (`12.600` ticks) com paridade byte-a-byte (`M1_PARITY_HASH=0x04EF16261E2827E8`), válvulas/prioridades/turnos, pintura contínua de vias e `0,105 ms/frame` no Godot `4.7.2` |
| **M2 — Clima, *Cold Crank* & Aditivado** *(Min 10–25)* ✅ | 4 degraus térmicos, gelificação real em dutos/veículos (ramal sul isolado com `gelPipes=2` sob `-45°C`), purga por Engenheiro + degelo lento, Planta Química + Refinaria de Aditivação + Torre de Rádio (previsão `48h`) + Hospital (emblema industrial sem Cruz Vermelha) + Escolas anti-softlock (`25%` sem instrutor) + Política de Distrito (`AutoInjectAdditive`) + **NPCs individuais estilo *RollerCoaster Tycoon*** (`CitizenProfileComponent`, *Vozes da Cidade*, Seguir Câmera) | Concluído: paridade byte-a-byte (`M2_PARITY_HASH=0xDCA28950C4F19006`) + `tools/verify-m2.sh` no Godot `4.7.2` (`0,120 ms/frame`) |
| **M3 — Combate RTS, Ruínas & 1º Raid Nômade** *(Min 20–30)* ✅ | Box select militar (ciano) vs. `Alt+` civil (âmbar), grupos `Ctrl+1..9`/`1..9`, Bunkers/Milícia/Infantaria/*Half-Track*/Trator de Escombros, `AmmoFactory` competindo por Químicos, `DualFactory` (*retooling*), dano em 3 faixas + reparo automático, Escombros + *Blueprint* (3 destinos: `Reconstruir`/`Canibalizar`/`Fortificar`), Incêndio Químico proporcional ao diesel real (`<8L = 0`), fumaça bloqueando óptica enquanto Radar perfura (`F4`/`F5`), 1º raid Nômade simétrico (*Cold Crank* no diesel comum), áudio mecânico base e save/load portável via C-ABI (`tools/verify-m3.sh`) | Concluído: sessão contínua de **30 minutos** (`18.000` ticks) em `ColdCrank.SimTests` (`M3_PARITY_HASH=0x1BAD839FA828450D`, `saveKB=210`), `tools/verify-m3.sh` no Godot `4.7.2` (`F1–F5` distintos, round-trip `save_portable_bytes`/`load_portable_bytes` determinístico) e auditoria visual Metal 4.0 |
| **M4 — Kit Brutalista Blender `.glb` & Lookdev PBR** ✅ | Pipeline procedural headless Blender `5.3.0` (`tools/assets/build_brutalist_kit.py`), `49` meshes `.glb` (`14.972` tris / `1.075,2 KB`, `white_v == 0`, cores lineares `COLOR_0` + classe de material em Alpha), shaders portáveis `brutalist_pbr.gdshader` e `citizens_animated.gdshader` (ciclo de marcha GPU congelado na pausa `0×`), `ArchetypeMeshRig` com partes articuladas (prato de Radar, torres de *Half-Track*/Raider/Tanque, dutos flangeados, fogo e fumaça) e `tools/verify-m4.sh` | Concluído (`87e3bb3` + expansão M5): `49/49` `.glb` validados (`ARRAY_FORMAT_COLOR`, pivô aterrado, orçamento de triângulos) e auditoria visual Metal 4.0 aprovada |
| **M5 — Guerra Tier 3, Trens Blindados, 3 Rivais & Diplomacia** ✅ | `M5Components.cs` + `M5WarfareAndDiplomacySystem.cs` (`enableM5=false` padrão preserva hashes `M0a–M3`), corredores ferroviários + Trens Blindados (jogador e Consórcio incendiário) travando simetricamente se um trilho vira ruína, Tanques Médios + Tanque de Trincheira + Artilharia autopropulsada disparando às cegas no *blip* de Radar com dispersão determinística (`3` munição/salva), os **3 arquétipos rivais** ativos simultaneamente (*Nômades*, *Estados de Trincheira* com posto avançado capturável intacto por interdição + `+4` refugiados, *Consórcios Ferroviários*), diplomacia pragmática física (comboio real para Tributo Nômade / Trégua de Trincheira / Troca Ferroviária) e conflitos **Rival × Rival** (`tools/verify-m5.sh`) | Concluído: `26/26` `dotnet == csharpc 0.2.0-alpha` `PARITY_OK` (`M5_PARITY_HASH=0xE872100C8B3A9294`, `trainOp=1 salvos=2 deals=1 refugees=4 rvR=1 saveKB=215`), rodapé binário `CCM5` opcional mantendo `SAVE_BYTES=211132` no M0–M3 |
| **M6 — UX Steam, Saves em Disco, Settings & Achievements** ✅ | Menu brutalista de pausa/sistema (`F10` / `Esc` / `Menu`), `3` slots de save/load em disco `user://saves/slot_N.ccsv` (+ quicksave `Ctrl+S` / `Ctrl+L`), sliders de áudio (`Master`/`Wind`/`SFX` em `audio_controller.gd`), presets gráficos `High` vs. `Steam Deck` (desliga SSAO/Bloom e reduz partículas de neve), seletor dinâmico de idioma via `TranslationServer` (`strings.csv` inglês ativo), `IPlatformServices` com `6` Achievements sincronizados (`ACH_FIRST_BLIZZARD`, `ACH_RAID_REPELLED`, `ACH_BLUEPRINT_REBUILT`, `ACH_RAIL_SABOTAGE`, `ACH_DIPLOMACY_CONVOY`, `ACH_OUTPOST_INTERDICTED`) e `tools/verify-m6.sh` | Concluído: `M0a–M6` verdes com zero erros, round-trip em disco `slot_1.ccsv` bit-idêntico (`0,368 ms/frame`) e render Metal 4.0 |
| **M7 — Lookdev PBR Triplanar, Sastrugi & VFX de Combate** ✅ | `tools/assets/build_pbr_textures.py` (`5` PNGs seamless `512×512`: concreto, aço rebitado e normais sastrugi), `snow_ground.gdshader` contínuo sem costuras com grade só em build mode, `brutalist_pbr.gdshader` triplanar + contact AO + esquadrias 1940s, `vfx_smoke.gdshader`/`vfx_fire.gdshader`/`headlight_pool.gdshader`, `CombatVfxQueue.cs` não-hashed (`drain_combat_vfx`) e refinamento Blender (`16.112` tris, `white_v == 0`) | Concluído (`55d1ee7`): `tools/verify-m7.sh` (`loaded=5 headlights=16 combat_vfx=186 avg_ms=0.195`) e comparação Metal 4.0 contra `paintover_v2` |
| **M8 — Fronteira Infinita Procedural, *Sliding Window* & Fluxo de Partida** ✅ | `InfiniteFrontierSystem.cs` (`StreamFrontierAround` Zones `0 → 1 → 2+`, sincronização de `Snapshot` pós-stream), `WorldChunk.IsPopulated`, rodapé binário opcional `CCM8` em `SimSaveSerializer.cs`, métodos GDExtension `78..82`, *sliding window* dinâmico (`_win_origin_x/_y`) no `main.gd`, modal Título/Seed (`COLD CRANK`) e banner Vitória/Derrota (`Continue Endless` / `New Expedition`) | Concluído (`81989d5`): `29/29` `PARITY_OK` (`M8_PARITY_HASH=0x5B9237FFD7F01BB3`, `saveKB=897`) e `tools/verify-m8.sh` (`avg_ms=0.214`) |
| **M9 — Banco `.wav` Anos 1940, Soundscape Multi-Voz & Steam Depot 3 OS** ✅ | `tools/assets/build_audio_bank.py` (`14` WAVs `22050 Hz` mono, `703,9 KB`), `AudioCueKind.ArtilleryBoom`/`TrainHorn`, `audio_controller.gd` com 2 camas contínuas em loop (vento ártico + zumbido diesel) + pool SFX de 4 vozes sem *pitch-shift* em `2×/4×`, `SteamPlatformServices.cs` AOT-safe (`COLD_CRANK_STEAM_ENABLED=1`), `src/game/export_presets.cfg` (`win-x64`, `linux-x64`, `osx-arm64`), `tools/package-steam-depot.sh` e `tools/verify-m9.sh` | Concluído: `11/11` scripts (`M0a–M9`) verdes, `STEAM_DEPOT_STAGE_OK rid=osx-arm64 glb=49 tex=5 wav=14 native_bytes=884176`, `avg_ms=0.215` e CI 3 OS (`M0–M9 verify`) |

---

## 9. Checklist de Prontidão para Iniciar o Código (`M0`)

- `csharpc 0.2.0-alpha` restaurado declarativamente do **NuGet.org** via [`.config/dotnet-tools.json`](../.config/dotnet-tools.json) (`dotnet tool restore`) + **`Csharpc.Sdk 0.2.0-alpha`** (`<PackageReference Include="Csharpc.Sdk" Version="0.2.0-alpha" PrivateAssets="all" />`, publicado via `dotnet publish -c Release -p:PublishCsharpc=true`) + `llvm@18` / `clang` (no macOS sem `llvm@18`, `tools/verify-m0a.sh` e `tools/build-gdextension.sh` passam `--no-runtime-lto`; `Csharpc.Sdk 0.2.0-alpha` exige runtime `.NET 11.0.0+` GA, instalado em `$HOME/.dotnet11` localmente e no CI).
- `Godot 4 Standard` (edição C++ padrão — `4.7.2.stable` instalada localmente, não exige edição Mono/.NET!) + export templates para `win-x64`, `linux-x64` e `osx-arm64`.
- `Blender 5.3.0` (`tools/assets/build_brutalist_kit.py`) gerando `49` meshes `.glb` procedurais (`16.112` tris, zero texturas externas, vertex color linear + alpha de material) + `tools/assets/build_pbr_textures.py` (`5` texturas PBR `512×512`) + `tools/assets/build_audio_bank.py` (`14` WAVs mecânicos `703,9 KB`).
- Scripts de verificação (`11/11`): `tools/verify-m0a.sh` (`29/29` paridade `M0a–M8`, 7 hashes travados), `tools/build-gdextension.sh` (`NativeLib=Shared` + smoke `dlopen`/`LoadLibrary`), `tools/verify-m0b.sh` .. `tools/verify-m9.sh` e `tools/package-steam-depot.sh` (staging + manifesto JSON Steam nos 3 OS).
- `.NET SDK` instalado para IDE/Language Server e suíte diferencial de referência (`dotnet` vs. `csharpc`).
