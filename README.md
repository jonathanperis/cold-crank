# Cold Crank

**City Builder / RTS Dieselpunk em um planeta congelado** — IP 100% original com estética industrial brutalista dos anos 1920–1950: aço rebitado, concreto pesado, óleo diesel, neve espessa e fumaça preta.

> **Status do Projeto:** **Pré-Produção 100% concluída** (`13` documentos modulares + `49/49` turnaround concept sheets em `docs/concepts/assets/` + `9/9` plates PBR NB3 em `docs/concepts/raw/materials/`) + **Milestones `M0a → M9` + `49/49` Studio Hero Assets + HUD Brutalista 9/10 + Hardening Pós-Stress concluídos** (`39/39` testes determinísticos `dotnet == csharpc 0.2.1-alpha`, `10/10` gates headless Godot `4.7.2`, **`49/49` meshes `.glb` aprovados** em `docs/assets/INDEX.md` — `487.149` tris com projeção multi-view Option A 5 vistas, saves binários **`CCSV` v2 RLE determinísticos** + bounds/NaN hardening, hashing espacial O(1) + navegação determinística *Flow Field* / *A\**, logística física sem teletransporte, HUD multi-resolução `aspect="expand"` `1280×720` / `1280×800` / `1920×1080` / `2560×1080`, `14` áudios `.wav` mecânicos / `703,9 KB` com buses `Master/Ambience/SFX/UI` + ducking, menu Steam `F10`/`Esc`, saves `slot_N.ccsv`, preset `Steam Deck`, i18n inglês, `6` Achievements e pipeline de staging Steam depot 3 OS).

---

## Visão Geral (1 Página)

Em **Cold Crank**, você constrói e expande uma metrópole industrial sem limite artificial de escala em um planeta congelado, enquanto enfrenta facções rivais diretamente no mesmo mapa.

A sobrevivência e a guerra compartilham a mesma espinha dorsal física: **cidadãos individuais** e **logística de diesel sob frio extremo**. Não existe recrutamento mágico nem suprimento abstrato — o mesmo pool de trabalhadores opera refinarias, dirige limpa-neves e tripula tanques, e toda peça de artilharia ou caldeira de distrito depende de combustível e munição entregues fisicamente.

### Pilares de Design
1. **Escala Ilimitada:** Expansão urbana e industrial contínua, sem fronteira artificial de tamanho.
2. **Logística Granular por Cidadão:** Cada cidadão existe individualmente (deslocamento casa → trabalho → abrigo, fome, frio, moral). Convocar tropas desfalca diretamente a indústria e o aquecimento.
3. **Combate RTS no Mesmo Mapa:** Esquadrões, veículos blindados, artilharia e comboios lutam nas mesmas ruas e distritos onde a cidade opera.
4. **Destruição Total das Construções:** Tudo o que é construído sobre o terreno pode ser destruído, virando escombros táticos e gerando reconstrução automatizada por prioridade via *Blueprints*.

---

## Escopo Inicial

### O que ENTRA
- **Plataforma alvo:** Distribuição via **Steam para Windows (`win-x64`), Linux (`linux-x64 / SteamOS`) e macOS (`osx-arm64`)**, com Steam Cloud Saves portáveis e Achievements ligados aos Marcos Estratégicos.
- Sobrevivência térmica centrada na química e logística do **diesel no frio extremo** (diesel comum que gelifica vs. diesel aditivado), com **Diesel como energia única** (sem rede elétrica separada) em uma economia de **4 pilares físicos** (*Petróleo/Diesel, Aço, Químicos compartilhados entre Aditivos e Munição, Alimentos via Estufas + Refeitórios*).
- Cadeia física de logística urbana e militar: oleodutos aquecidos, tanques de reserva locais, limpa-neves, caminhões meia-lagarta (*half-tracks*) e trens blindados.
- Pool único de população em **4 classes** (*Operário, Engenheiro, Motorista, Soldado*) com turnos **2×12h**, Milícia de Emergência, Desmobilização e crescimento híbrido (refugiados + crescimento natural).
- Destruição total de edificações com **ruínas táticas**, **Plantas Fantasmas (*Blueprints*)** e 3 destinos para escombros (reconstruir, canibalizar ou fortificar).
- Falha em cascata controlada (válvulas de isolamento + tanques locais) que gera contagens regressivas táticas em vez de morte instantânea.
- **3 arquétipos rivais** (*Nômades Motorizados*, *Estados de Trincheira* e *Consórcios Ferroviários*) com simetria tática no mapa, diplomacia pragmática leve e interações emergentes de combate e clima.

### O que NÃO ENTRA (Decisões Fechadas)
- **Sem deformação do terreno base inicialmente:** apenas o que é construído sobre o terreno é destrutível (a superfície dinâmica cobre neve, escombros e diesel derramado).
- **Sem recrutamento ou logística mágica:** tropas não surgem do nada e recursos/munições não se teletransportam.
- **Sem "espiral da morte" instantânea:** cortar um oleoduto ou destruir uma caldeira cria urgência tática gerenciável, não colapso imediato irrecuperável.
- **Sem uso de marcas ou lore de terceiros:** IP 100% original (inspiração atmosférica em sobrevivência glacial, sem vínculo com *Frostpunk* ou outras franquias).
- **Sem multiplayer na fundação:** Escopo **100% Single-Player** com **Pausa Tática completa (`0× / 1× / 2× / 4×`)** para privilegiar escala ilimitada e profundidade sistêmica.
- **Sem código nesta fase:** arquitetura técnica está apenas estacionada como referência futura.

---

## Documentação de Game Design

| Documento | Conteúdo | Status |
| :--- | :--- | :--- |
| [docs/01-pillars-and-loop.md](docs/01-pillars-and-loop.md) | Identidade, pilares de design, *core loop* e tensões centrais | Consolidado (v2) |
| [docs/02-resources-and-buildings.md](docs/02-resources-and-buildings.md) | Mecânica do diesel no frio extremo, 4 pilares, tubulação unificada, prioridades e exaustão de jazidas | Consolidado (v2) |
| [docs/03-destruction-and-combat.md](docs/03-destruction-and-combat.md) | Combate RTS no mesmo mapa, ruínas, *Blueprints* e interações emergentes | Consolidado (v2) |
| [docs/04-citizens-and-workforce.md](docs/04-citizens-and-workforce.md) | Rotina diária (2×12h), estados vitais, 4 classes, anti-softlock e crescimento populacional | Consolidado (v2) |
| [docs/05-building-tree.md](docs/05-building-tree.md) | Árvore completa (Tiers 1–3), 4 pilares industriais, *retooling* das fábricas duplas e hierarquia de vias | Consolidado (v2) |
| [docs/06-rival-factions-and-units.md](docs/06-rival-factions-and-units.md) | 3 arquétipos rivais, simetria tática, diplomacia, herança de bases, mundo vivo e elenco de unidades | Consolidado (v2) |
| [docs/07-climate-and-visibility.md](docs/07-climate-and-visibility.md) | 4 degraus térmicos, *Cold Crank*, recuperação de gelificação, previsão por rádio e regras de visão/radar/artilharia | Consolidado (v2) |
| [docs/08-command-and-urban-combat.md](docs/08-command-and-urban-combat.md) | Modelo Single-Player, Pausa Tática, Políticas de Distrito, Alertas, Alarme Civil e Dano Parcial | Consolidado (v2) |
| [docs/09-match-arc-and-foundation-matrix.md](docs/09-match-arc-and-foundation-matrix.md) | **Matriz Mestre da Fundação** (10 subsistemas + 12 invariantes), Arco dos 30 min, Chunks Infinitos e Vitória/Derrota | Consolidado (v2) |
| [docs/10-art-direction-and-camera.md](docs/10-art-direction-and-camera.md) | Direção de Arte, Câmera 3D Top-Down, Escala Diorama, Paleta 60-30-10 e galeria de Concept Arts (`docs/concepts/`) | Consolidado (v2) |
| [docs/11-ux-controls-and-hud.md](docs/11-ux-controls-and-hud.md) | UX, Controles Híbridos (City Builder × RTS), Layout de HUD Brutalista Limpo, 5 Overlays (`F1–F5`) e Mockup | Consolidado (v2) |
| [docs/12-audio-and-soundscape.md](docs/12-audio-and-soundscape.md) | Direção de Áudio, Trilha Industrial Adaptativa, Sinais Mecânicos/Rádio 1940s e Mixagem por Zoom/Escala | Consolidado (v2) |
| [docs/13-technical-architecture-ecs.md](docs/13-technical-architecture-ecs.md) | Arquitetura Técnica (`csharpc` LLVM 18 AOT + GDExtension + Godot 4 Standard), ECS/SoA AOT-safe, Steam 3 OS e Plano M0–M3 | Consolidado (v2) |

### Roteiro de Pré-Produção (Concluído)
- ~~**Etapa 1 — Câmera, Escala & Direção de Arte + Concept Arts:**~~ Concluído em [docs/10-art-direction-and-camera.md](docs/10-art-direction-and-camera.md).
- ~~**Etapa 2 — UX, Controles Híbridos (City Builder × RTS), HUD & Overlays:**~~ Concluído em [docs/11-ux-controls-and-hud.md](docs/11-ux-controls-and-hud.md).
- ~~**Etapa 3 — Direção de Áudio & Paisagem Sonora:**~~ Concluído em [docs/12-audio-and-soundscape.md](docs/12-audio-and-soundscape.md).
- ~~**Etapa 4 — Arquitetura Técnica (ECS C# + Godot 4) & Plano do Vertical Slice Greybox:**~~ Concluído em [docs/13-technical-architecture-ecs.md](docs/13-technical-architecture-ecs.md).

---

## Referência Técnica Rápida (Detalhada em `docs/13`)
- **Compilação & Stack:** **100% do código C# compilado pelo [`csharpc`](https://github.com/jonathanperis/csharpc)** (Roslyn + LLVM 18 `-O2` LTO) como `NativeLib=Shared` (**GDExtension C-ABI**) carregado pelo **Godot 4 Standard** (sem runtime Mono/.NET embutido).
- **Simulação & ECS:** `ColdCrank.Simulation` 100% desacoplada em **ECS / SoA próprio AOT-safe** (structs *unmanaged*, zero reflexão) a **`10 Hz` fixos** (+ interpolação `60+ FPS`), validada com paridade diferencial `dotnet` == `csharpc`.
- **Plataformas & Distribuição:** **Steam (`win-x64` · `linux-x64 / SteamOS` · `osx-arm64`)** via `IPlatformServices` desacoplado, shaders `.gdshader` portáveis (Vulkan + Metal), saves portáveis (`InvariantCulture` / `CCSV` v1) e **inglês como idioma base com i18n completo** (`src/game/localization/strings.csv` → `TranslationServer` + `LocalizationTable` AOT-safe).
- **Mundo e Performance:** Chunks procedurais `64×64` + 3 grids 2D planos (`SurfaceGrid`, `ThermalGrid`, `VisibilityGrid`) + *Segment-Based Fluid Solver* + *A\** hierárquico / *Flow Fields* + `MultiMeshInstance3D`.
- **Status Atual (`M0a → M9` + `49/49` Studio Hero + Hardening concluídos):** **`39/39` `PARITY_OK` (`dotnet == csharpc 0.2.1-alpha`)**, `10/10` gates headless Godot `4.7.2` (`m0b → m9`), **`49/49` Studio Hero `.glb` aprovados** (`487.149` tris, `docs/assets/INDEX.md`), saves portáveis **`CCSV` v2 RLE determinísticos** (compressão por plano + validação de bounds/`NaN`), **hashing espacial O(1)** + navegação **`FlowFieldCache` / `A*`**, logística física sem teletransporte, **`14` samples `.wav` industriais anos 1940** (`703,9 KB`) com buses `Master/Ambience/SFX/UI` + ducking, HUD brutalista 9/10 multi-resolução (`aspect="expand"`), fronteira infinita procedural (`64×64` + *sliding window* + modo Sandbox sem auto-vitória passiva), Guerra Tier 3, menu Steam `F10`/`Esc`, adapter `SteamPlatformServices` (`COLD_CRANK_STEAM_ENABLED=1`) e `tools/package-steam-depot.sh`.

---

## License

Cold Crank is dual-licensed:
- **Source code:** [`MIT`](LICENSE-MIT) OR [`Apache-2.0`](LICENSE-APACHE) (at your option).
- **Original game assets, 3D models, audio, concept art, and lore:** [`CC BY-NC-SA 4.0`](LICENSE-ASSETS).
- **Third-party fonts:** Barlow Condensed under the SIL Open Font License 1.1 (`src/game/assets/fonts/OFL.txt`).

See [`LICENSE`](LICENSE) for exact scope boundaries.
