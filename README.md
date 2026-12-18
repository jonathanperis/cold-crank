# Cold Crank

**City Builder / RTS Dieselpunk em um planeta congelado** — IP 100% original com estética industrial brutalista dos anos 1920–1950: aço rebitado, concreto pesado, óleo diesel, neve espessa e fumaça preta.

> **Status do Projeto:** Fase de **Game Design puro**. O foco atual é fechar sistemas, construções, cadeias de produção, rotina dos cidadãos e facções rivais antes de iniciar a implementação de código.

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
- **Sem código nesta fase:** arquitetura técnica está apenas estacionada como referência futura.

---

## Documentação de Game Design

| Documento | Conteúdo | Status |
| :--- | :--- | :--- |
| [docs/01-pillars-and-loop.md](docs/01-pillars-and-loop.md) | Identidade, pilares de design, *core loop* e tensões centrais | Consolidado (v1) |
| [docs/02-resources-and-buildings.md](docs/02-resources-and-buildings.md) | Mecânica do diesel no frio extremo, 4 pilares de recursos e resiliência de rede | Consolidado (v1) |
| [docs/03-destruction-and-combat.md](docs/03-destruction-and-combat.md) | Combate RTS no mesmo mapa, ruínas, *Blueprints* e interações emergentes | Consolidado (v1) |
| [docs/04-citizens-and-workforce.md](docs/04-citizens-and-workforce.md) | Rotina diária (2×12h), estados vitais, 4 classes de trabalhadores e crescimento populacional | Consolidado (v1) |
| [docs/05-building-tree.md](docs/05-building-tree.md) | Árvore completa (Tiers 1–3), 4 pilares industriais, *retooling* das fábricas duplas e hierarquia de vias | Consolidado (v1) |
| [docs/06-rival-factions-and-units.md](docs/06-rival-factions-and-units.md) | 3 arquétipos rivais, simetria tática, diplomacia pragmática leve e elenco base de unidades | Consolidado (v1) |

### Próxima Camada de Aprofundamento (Opcional antes de Prototipagem)
- **Ciclo Climático & Visibilidade:** Degraus de temperatura, gatilho de gelificação do diesel, previsão meteorológica por rádio e regras de visão vs. radar/fumaça.
- **Dano Parcial & Regras de Combate Urbano:** Degradação de estruturas danificadas e bônus de cobertura em escombros.
- **Vertical Slice / Fluxo dos Primeiros 30 Minutos:** O arco inicial de partida (*onboarding* natural de diesel → primeira nevasca → primeiro raid nômade) para guiar a futura prototipagem.

---

## Direção Técnica Estacionada (Apenas Referência Futura)

*Mantida aqui apenas para preservar alinhamento entre design e viabilidade quando a implementação começar:*
- **Stack prevista:** Godot 4 (.NET / C#) como camada visual/UI + simulação desacoplada em **C# puro com ECS** (Arch ou Flecs.NET).
- **Mundo e Performance:** Chunks procedurais estáticos + camada 2D de superfície (neve, escombros, diesel) + *Flow Fields* e grafos de estradas por chunk + *Heatmap* 2D de calor + `MultiMeshInstance3D`.
- **Modelo de Estados (ECS):** Composição por componentes (`TagOperational`, `NeedsRepair`, `RubbleState`, `GhostBlueprint`, `DieselReservoir`, `LogisticsRequest` com `AmountInTransit`).
