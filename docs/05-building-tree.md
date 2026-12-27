# 05 — Árvore Completa de Construções, Custos e Trade-offs

## 1. Matriz Industrial Unificada (4 Pilares, Diesel como Energia Única)

**Decisão fechada:** Não existe rede elétrica separada. O **Diesel** (queimado em motores estacionários, caldeiras e veículos) é a matriz energética única de *Cold Crank*, sustentando uma economia enxuta de **4 pilares físicos** interconectados:

```mermaid
flowchart LR
    Oil["Petróleo Bruto"] --> Ref1["Refinaria Básica"]
    Ref1 --> DCom["Diesel Comum<br/>(Energia / Calor / Frota)"]
    ChemSrc["Extração / Planta Química"] --> Chem["Químicos"]
    Chem -->|"Dilema de Inverno"| Blend["Refinaria de Aditivação"]
    DCom --> Blend
    Blend --> DAdd["Diesel Aditivado<br/>(Imune à Gelificação)"]
    Chem -->|"Dilema de Guerra"| AmmoFac["Fábrica de Munição"]
    Ore["Minério / Sucata<br/>(+ Canibalização de Ruínas)"] --> Steel["Fundição de Aço"]
    Steel -->|"Aço"| AmmoFac
    Steel -->|"Aço"| Dual["Fábrica de Produção Dupla<br/>(Tratores ↔ Tanques)"]
    Steel -->|"Aço"| Build["Construções & Reparos"]
    DCom -->|"Calor Contínuo"| Green["Estufa Industrial"]
    Green -->|"Ração Crua"| Canteen["Refeitório de Distrito"]
    Canteen -->|"Refeição Quente<br/>(+Moral, +Resist. Frio)"| Pop["Cidadãos (Pool Único)"]
```

> **Tensão Emergente de Ouro (Químicos Compartilhados):** A mesma cadeia de **Químicos** abastece o **Diesel Aditivado** (para a cidade não travar na nevasca) e a **Munição** (para segurar os rivais). Em um cerco durante nevasca severa, o jogador decide literalmente entre *manter os motores girando* ou *manter os canhões atirando*.

---

## 2. Progressão de Tiers e Convenções de Escala

### Desbloqueio por Pré-Requisito Industrial Orgânico (Sem "Pontos de Ciência")
**Decisão fechada:** Não existe barra abstrata de pontos de pesquisa. Os Tiers avançam conforme a cidade constrói a infraestrutura física que torna cada passo possível:
- **Tier 1:** Disponível desde o Minuto 0 (sobrevivência e base).
- **Tier 2:** Desbloqueado organicamente ao operar a infraestrutura-ponte (ex.: subir **Escola Técnica** habilita especialização/Hospital/Radar; subir **Planta Química** habilita Refinaria de Aditivação e Fábrica de Munição; Garagem + Fundição habilitam **Fábrica de Produção Dupla**).
- **Tier 3:** Desbloqueado ao operar a base industrial pesada do Tier 2 (**Refinaria de Aditivação + Fábrica de Produção Dupla + Escola Técnica**), habilitando **Trem Blindado**, **Caldeira Central**, **Refinaria Pesada**, **Casamata** e **Radar de Longo Alcance**.

### Convenções de Escala (Pré-Balanceamento Numérico)
Para evitar falsa precisão antes da fase de simulação/playtest, custos e consumos usam **faixas proporcionais**:
- **Custo em Aço:** `Mínimo` (infra modular) · `Baixo` · `Médio` · `Alto` · `Pesado`
- **Turnos:** `2×12h` (obrigatório para operar 24/7) · `1–2×12h` (flexível; pode rodar só 1 turno para poupar gente/diesel) · `Passivo` (sem equipe fixa)
- **Tripulação (por turno ativo):** `Op` (Operário) · `Eng` (Engenheiro) · `Mot` (Motorista) · `Sol` (Soldado)

---

## 3. Tier 1 — Sobrevivência & Base (O Acampamento Industrial)

Estruturas essenciais para estabelecer extração, aquecimento local, alimentação básica, limpeza de estradas e defesa imediata.

| Construção | Categoria | Aço | Turnos & Tripulação | Diesel / Calor | Trade-off Principal | Perfil de Ruína |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Poço de Petróleo** | Térmico / Comb. | Baixo | `1–2×12h` · `Op` | Autossustentado (risco de gelificar duto na saída) | Precisa ser construído sobre jazida (muitas vezes exposta na borda do território) | Risco moderado de incêndio químico; devolve baixo aço |
| **Refinaria Básica** | Térmico / Comb. | Médio | `2×12h` · `Op` | Queima fração do petróleo; produz Diesel Comum | Barata e rápida para subir, mas **não produz aditivado** (vulnerável a nevascas severas) | **Alto risco de incêndio químico**; devolve médio aço |
| **Caldeira de Distrito** | Térmico / Comb. | Médio | `2×12h` · `Op` | Consome Diesel Comum (ou Aditivado em frio extremo) | Raio médio: fácil de descentralizar e isolar, mas exige mais operários que uma caldeira central | Incêndio breve; bom bloqueio de via; fortificação regular |
| **Oleoduto Padrão** | Térmico / Comb. | Mínimo | `Passivo` | Tubulação unificada (Comum ou Aditivado por segmento); **gelifica Comum em nevasca** | Barato para expandir rápido; pode ser purgado com Aditivado antes da nevasca via válvulas | Ruptura drena segmento até a válvula mais próxima |
| **Válvula de Isolamento** | Térmico / Comb. | Mínimo | `Passivo` *(reparo: Eng)* | Define **prioridade (Crítico/Normal/Baixo)** e isola segmentos de fluido | Custa pouco, mas cada válvula bem posicionada salva um distrito inteiro de secar ou misturar fluido em crise | Pequeno escombro; prioridade máxima de reparo |
| **Tanque de Reserva Local** | Térmico / Comb. | Baixo | `Passivo` | Armazena Diesel Comum ou Aditivado | Cria a **contagem regressiva tática** quando um duto rompe, mas se explodir cheio vira **incêndio químico** denso (fumaça + calor) | **Incêndio químico garantido se cheio**; não fortificável |
| **Extrator / Fundição de Aço** | Indústria | Médio | `1–2×12h` · `Op` | Consome Diesel Comum (motores pesados) | Base de toda expansão e reconstrução; alto consumo de mão de obra operária | **Excelente canibalização** (alto retorno de aço) |
| **Estufa Industrial Aquecida** | Sobrevivência | Médio | `2×12h` · `Op` | **Consumo contínuo de calor/diesel** *(c/ inércia térmica)* | Produz alimento localmente; se a caldeira apagar, inicia **contagem regressiva de resfriamento** (inércia térmica) antes de perder a safra — evita espiral da morte instantânea | Baixo aço; pouca cobertura (estrutura leve) |
| **Bloco Habitacional Brutalista** | Sobrevivência | Médio | `Passivo` | Exige cobertura térmica de caldeira | Alta densidade populacional em concreto pesado, mas bombardeio em bairro lotado gera baixas civis massivas | **Ótima cobertura / fortificação barata para bunker** |
| **Refeitório de Distrito** | Sobrevivência | Baixo | `1–2×12h` · `Op` | Baixo consumo de calor | Converte ração em refeição quente (+Moral e +Resistência ao Frio) e mantém **estoque tampão de ração** para vários ciclos + prepara **Ração de Campanha** | Cobertura moderada; devolve baixo aço |
| **Garagem de Limpa-Neves** | Logística | Médio | `2×12h` · `Mot` + `Op` | Frota consome Diesel (Aditivado na nevasca) | Mantém vias abertas, **repara e repõe lentamente Limpa-Neves leves no Tier 1** (anti-softlock); disputa Motoristas com blindados | Médio aço; bloqueia acesso viário se destruída |
| **Pátio de *Half-Tracks*** | Logística | Médio | `1–2×12h` · `Mot` + `Op` | Frota consome Diesel | Entrega física de aço, munição, ração de campanha e diesel emergencial; **repara e monta lentamente *half-tracks* básicos no Tier 1** | Risco moderado de incêndio (veículos abastecidos) |
| **Paiol de Milícia** | Militar | Baixo | `Passivo` *(ativa em crise)* | Nenhum | Permite convocação instantânea de Operários locais como **Milícia**; estoque leve de munição | Pequena explosão secundária se estocado |
| **Bunker Básico** | Militar | Baixo | `2×12h` · `Sol` *(ou Milícia)* | Exige entrega física de munição e aquecimento local | Barato e pode ser erguido direto sobre ruínas (*Fortificar Barato*), mas vulnerável a artilharia pesada | Escombro denso; fácil de refortificar |

---

## 4. Tier 2 — Inverno Pesado & Guerra Urbana (A Metrópole Blindada)

Estruturas que habilitam química de inverno, especialização das 4 classes, produção de veículos pesados e combate sob visibilidade zero.

| Construção | Categoria | Aço | Turnos & Tripulação | Diesel / Calor | Trade-off Principal | Perfil de Ruína |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Planta Química** | Térmico / Ind. | Alto | `2×12h` · `Op` + `Eng` | Alto consumo de Diesel + calor estável | Gera **Químicos** (gargalo compartilhado entre Aditivos e Munição); exige Engenheiros raros | **Incêndio químico tóxico/fumaça densa** ao cair |
| **Refinaria de Aditivação** | Térmico / Comb. | Alto | `2×12h` · `Op` + `Eng` | Alto consumo energético | Produz **Diesel Aditivado** (salva a frota e oleodutos na nevasca severa), mas consome Químicos e Engenheiros | **Incêndio químico severo**; alvo prioritário de rivais |
| **Oleoduto Aquecido** | Térmico / Comb. | Baixo | `Passivo` | Consome pequena fração do próprio fluxo térmico | Impede gelificação mesmo transportando Diesel Comum em longas distâncias, mas custa bem mais aço que o duto padrão | Ruptura exige Engenheiro e aço extra para reconstruir |
| **Hospital** | Sobrevivência | Alto | `2×12h` · `Eng` | **Exige calor estável obrigatório** | Trata **hipotermia + feridos de guerra**; disputa Engenheiros com Refino de Aditivos, Radar e Reparos sob fogo | Concreto resistente; boa cobertura urbana se cair |
| **Escola Técnica** | Formação | Médio | `1–2×12h` · `Eng` *(opc. s/ instrutor a ~25%)* | Calor padrão | Converte Operários em **Engenheiros** (treinamento longo); instrutor acelera 4× (anti-softlock garantido) | Médio aço; perda interrompe reposição de especialistas |
| **Centro de Condução** | Formação | Médio | `1–2×12h` · `Mot` *(opc. s/ instrutor a ~25%)* | Consome Diesel (treinamento prático) | Converte Operários em **Motoristas** (treinamento médio); essencial antes de expandir frota civil ou blindada | Devolve médio aço |
| **Quartel** | Formação / Mil. | Médio | `1–2×12h` · `Sol` *(opc. s/ instrutor a ~25%)* | Calor padrão | Converte Operários em **Soldados** treinados e gerencia desmobilização/re-mobilização rápida | **Excelente fortificação barata** se destruído |
| **Fábrica de Munição** | Militar / Ind. | Alto | `1–2×12h` · `Op` + `Eng` | Consumo médio de Diesel | Consome **Aço + Químicos** para produzir munição física (disputa Químicos com Diesel Aditivado) | **Explosão massiva** se destruída com estoque cheio (dano em área nos prédios vizinhos!) |
| **Fábrica de Produção Dupla** | Indústria / Mil. | Alto | `1–2×12h` · `Op` + `Eng` | Alto consumo de Diesel | Alterna entre **Veículos Civis** (tratores, limpa-neves, *half-tracks*) e **Blindados** (tanques) via **Retooling** | **Altíssimo retorno de aço** na canibalização |
| **Estação de Transporte de Pessoal** | Logística | Baixo | `2×12h` · `Mot` | Frota consome Diesel | Cria linhas dedicadas de *half-tracks* aquecidos levando trabalhadores entre habitação e distritos distantes | Baixo aço; atrasa trocas de turno se cair |
| **Torre de Rádio / Radar** | Militar | Médio | `2×12h` · `Eng` | Consumo contínuo de Diesel | **Vital na nevasca** (revela inimigos em visibilidade zero e dá alerta antecipado de frentes frias); frágil e muito visada | Estrutura metálica baixa cobertura; rápida de reconstruir |
| **Bateria de Artilharia** | Militar | Alto | `2×12h` · `Sol` | Baixo (reparo/posicionamento) | Fogo indireto devastador sobre escombros e colunas inimigas, mas consome **muita munição física** e é vulnerável a contra-bateria | Alto aço na canibalização; deixa posição entrincheirada |

---

## 5. Tier 3 — Escala Ilimitada & Fronte Total (Império Dieselpunk)

Estruturas de alto custo e alto impacto para sustentar cidades continentais e guerra prolongada — cada uma traz um **risco estrutural proporcional ao seu poder**.

| Construção | Categoria | Aço | Turnos & Tripulação | Diesel / Calor | Trade-off Principal | Perfil de Ruína |
| :--- | :--- | :---: | :--- | :--- | :--- | :--- |
| **Estação e Trilhos de Trem Blindado** | Logística / Mil. | Pesado | `2×12h` · `Mot` + `Sol` (+ `Op`) | Alto consumo de Diesel (Aditivado recomendado) | Única forma escalável de ligar distritos muito distantes com alto volume de carga, trabalhadores e poder de fogo; trilho rompido paralisa toda a linha até engenheiros repararem | Escombro pesado; vagões destruídos viram barricadas de aço |
| **Caldeira Central de Alta Pressão** | Térmico / Comb. | Pesado | `2×12h` · `Op` + `Eng` | Alta eficiência por área (economiza diesel e operários) | Aquece vários quarteirões de uma vez, mas cria um **ponto único de falha catastrófico** se atingida por artilharia pesada | **Explosão térmica / incêndio**; exige plano de válvulas e reservas |
| **Refinaria Pesada Integrada** | Térmico / Comb. | Pesado | `2×12h` · `Op` + `Eng` | Alta vazão de Comum + Aditivado juntos | Compacta espaço e reduz logística interna de dutos, mas concentra toda a matriz de combustível em um alvo gigantesco | **Incêndio químico gigantesco** (cortina de fumaça sobre todo o setor) |
| **Casamata de Concreto Reforçado** | Militar | Alto | `2×12h` · `Sol` | Munição física pesada + aquecimento interno | Aguenta bombardeio de artilharia e ancora linhas de frente permanentes; custo alto e imóvel (se contornada, fica inútil) | **Ruína quase impenetrável** (cobertura máxima para infantaria) |
| **Radar de Longo Alcance** | Militar | Alto | `2×12h` · `Eng` | Alto consumo de Diesel | Detecta comboios, trens e artilharia rival muito além da fronteira mesmo em tempestade severa; exige proteção dedicada contra raids e contra-bateria | Estrutura pesada; perda cega todo o teatro de operações |

---

## 6. Mecânica de Retooling — Fábricas de Produção Dupla

A **Fábrica de Produção Dupla** existe para que o jogador **reaja às estações e às guerras** sem precisar construir dois parques industriais redundantes:

- **Modos de Operação:**
  - **Modo Civil:** Tratores de limpeza de escombros, Limpa-Neves pesados, Caminhões Meia-Lagarta (*half-tracks*) de carga/combustível/pessoal.
  - **Modo Militar:** Tanques médios/pesados, *Half-Tracks* blindados de combate, Artilharia autopropulsada (detalhados em [06-rival-factions-and-units.md](06-rival-factions-and-units.md)).
- **Custo de Conversão (Retooling):**
  - Exige **~1 turno (12h)** de parada produtiva + **pequeno custo de Aço** para trocar gabaritos e linhas de montagem.
  - Alocar **Engenheiros extras** na fábrica durante a troca acelera significativamente o *retooling*.
- **Por que funciona:** Muito mais barato e rápido do que erguer uma fábrica dedicada do zero, mas lento o bastante para punir falta de previsão — o jogador precisa usar a **Torre de Rádio/Radar** para ler a aproximação de rivais ou nevascas e virar a chave da fábrica **antes** da crise bater.

---

## 7. Hierarquia de Vias e Corredores

Em um planeta congelado, a estrada é tão importante quanto o prédio:

| Tipo de Via | Custo | Comportamento na Nevasca | Uso Ideal |
| :--- | :---: | :--- | :--- |
| **Via Compactada (Neve/Terra)** | Mínimo | Fecha rápido na nevasca; exige passagem frequente de limpa-neves | Expansão inicial e acessos temporários |
| **Estrada de Concreto Reforçado** | Baixo | Maior velocidade para *half-tracks* e tanques; limpeza mais rápida por limpa-neves | Artérias urbanas e rotas de munição/combustível |
| **Corredor Aquecido (Caldeira / Duto)** | Médio | Reduz drasticamente o acúmulo de neve e **protege cidadãos a pé do frio** | Trajetos curtos entre Blocos Habitacionais, Refeitórios e Indústria |
| **Trilho de Trem Blindado** | Alto | Resistente a neve leve (locomotiva equipada com arado limpa-neve frontal); vulnerável a sabotagem/artilharia | Eixos de longa distância na escala ilimitada |

---

## 8. Conexão com Facções Rivais

Com a economia fechada em **4 pilares** e alvos de alto risco bem marcados (Fábricas de Munição que explodem em área, Estufas que congelam se a caldeira cair, Plantas Químicas que travam Aditivos + Munição, Trilhos e Torres de Radar), os 3 arquétipos rivais detalhados em [06-rival-factions-and-units.md](06-rival-factions-and-units.md) exploram exatamente esses pontos fracos distintos da cidade.

---

## 9. Nota de Reconciliação com o Build Atual (`src/ColdCrank.Simulation/Data/BuildingCatalog.cs`)

As tabelas acima preservam o catálogo conceitual completo do GDD. No vertical slice atual (`25` estruturas jogáveis + `3` vias construíveis):
- **Consolidados em estruturas ativas:** *Pátio de Half-Tracks* e *Bateria de Artilharia* são produzidos na **Fábrica de Produção Dupla** (após *retooling* / Tier 3); **Estação de Transporte** é coberta pelos *Half-Tracks* logísticos/combate e linhas de **Estação de Trem Blindado**.
- **Pós-Vertical-Slice (expansão futura):** *Caldeira Central de Alta Pressão*, *Refinaria Pesada Integrada* e *Radar de Longo Alcance* ainda não possuem entradas próprias em `BuildingCatalog.cs`.
