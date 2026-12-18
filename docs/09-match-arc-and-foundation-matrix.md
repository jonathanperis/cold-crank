# 09 — Arco da Partida e Matriz Mestre da Fundação

Este documento fecha a etapa de **Game Design de Fundação** de **Cold Crank**, conectando o ritmo prático da partida (do minuto zero ao jogo infinito) com a **Matriz Mestre da Fundação** e os **12 Invariantes de Design** que guiarão toda a futura fase técnica e de prototipagem.

---

## Parte 1 — O Arco da Partida

### 1.1. Estrutura Espacial: Mapa Procedural Infinito em Anéis de Risco
O mundo é gerado proceduralmente em **chunks infinitos** sem fronteira artificial, organizado por **gradientes de risco e recompensa** conforme a distância do núcleo inicial:

| Zona / Distância do Núcleo | Jazidas & Recursos | Pressão Rival | Logística Exigida |
| :--- | :--- | :--- | :--- |
| **Zona 0 — Núcleo Inicial** | Jazidas moderadas de Petróleo e Aço (com exaustão progressiva até ~15–20%) | Apenas batedores e raids leves de **Nômades Motorizados** | Estradas compactadas/concreto, corredores aquecidos, limpa-neves |
| **Zona 1 — Cinturão Industrial** | Jazidas mais ricas de Petróleo, Aço e primeiras jazidas de **Químicos** | Acampamentos **Nômades**, primeiros trilhos de **Consórcios Ferroviários** e postos avançados de **Estados de Trincheira** | Oleodutos aquecidos, *half-tracks* de transporte de pessoal, Torres de Radar |
| **Zona 2+ — Fronteira Profunda (Infinita)** | Jazidas de altíssima vazão e complexos rivais persistentes capturáveis | **Estados de Trincheira** fortificados, **Trens Blindados** de Consórcios, raids pesados de Nômades e **conflitos Rival × Rival** | **Trens Blindados** (carga, passageiros e apoio de fogo), políticas de Distrito e múltiplas frentes |

### 1.2. Kit Inicial (Minuto 0)
O jogador começa com um comboio expedicionário assentado próximo a uma jazida inicial de Petróleo e outra de Aço:
- **Núcleo de Expedição:** Estrutura inicial temporária com calor básico de emergência e pequeno estoque de Diesel Comum, Aço e Ração (autonomia de ~2–3 ciclos antes da primeira queda de temperatura).
- **População Inicial (~40–60 cidadãos):** Maioria **Operários** + pequeno núcleo inicial de **Engenheiros**, **Motoristas** e **Soldados** (evita travamento inicial e permite operar imediatamente o primeiro limpa-neve, o *half-track* e a primeira defesa).
- **Frota Inicial:** 1 Limpa-Neve + 1 *Half-Track* logístico.

### 1.3. Os Primeiros 30 Minutos (*Vertical Slice* de Design)
Este arco define exatamente o conjunto mínimo de sistemas que o primeiro protótipo jogável precisa validar (usando a escala de referência **`1 dia in-game 24h ≈ 6–8 min reais em 1×`**, totalizando ~4–5 dias in-game em 30 minutos):

1. **Minutos 0–10 (*Frio Moderado: `-10°C` a `-20°C`*):**
   - Conectar Poço de Petróleo → Refinaria Básica → Caldeira de Distrito + Bloco Habitacional + Estufa Industrial + Refeitório + Fundição de Aço + Garagem de Limpa-Neves.
   - *O que o jogador aprende:* Turnos `2×12h`, deslocamento físico, calor local e estradas abertas.
2. **Minutos 10–20 (*Primeiro Frio Intenso: `-25°C` a `-35°C` + Batedores Nômades*):**
   - Motores parados sofrem *Cold Crank*; estradas exigem limpa-neves; batedores Nômades testam a borda.
   - *O que o jogador aprende:* Instalar **Válvulas de Isolamento** (com prioridades), **Tanques de Reserva Locais**, **Paiol de Milícia / Bunker** e subir a primeira **Torre de Rádio/Radar**.
3. **Minutos 20–30 (*Primeira Nevasca Severa: `-40°C` a `-50°C`*):**
   - Torre de Rádio avisa com 36–48h de antecedência → jogador constrói **Planta Química + Refinaria de Aditivação + Hospital**, purga segmentos críticos com **Diesel Aditivado**, encara o primeiro dilema de **Químicos (Aditivado vs. Munição)** e repele um raid nômade em baixa visibilidade (com destruição real gerando escombros + *Blueprint*).
   - *Resultado:* Em 30 minutos o jogador viveu **100% da identidade central de Cold Crank**.

### 1.4. Condições de Vitória e Derrota
- **Vitória (Sandbox Infinito com Marcos Estratégicos):**
  - Não existe fim forçado. A partida é guiada por **Marcos Estratégicos** progressivos (ex.: *Sobreviver ao 1º Zero Branco*, *Operar Malha de Trem Blindado entre 3 Distritos*, *Conquistar ou Subjugar uma Base Rival Persistente*, *Atingir 1.000 / 5.000 Cidadãos*).
  - Cumprir o Marco principal da sessão registra vitória, mas o jogador pode **continuar expandindo infinitamente**.
- **Derrota (Sem "Prédio Central Mágico"):**
  - Perder o núcleo inicial ou um distrito inteiro **não encerra a partida** se houver população e capacidade evacuadas em outro distrito.
  - A derrota ocorre exclusivamente por **colapso populacional/operacional total** (sem cidadãos ativos/vivos ou incapacidade absoluta de sustentar calor e abrigo).

---

## Parte 2 — Matriz Mestre da Fundação de *Cold Crank*

### 2.1. Diagrama Sistêmico Unificado

```mermaid
flowchart TD
    Clima["CLIMA & VISIBILIDADE<br/>(4 Degraus, Cold Crank, Previsão Rádio)"] -->|"Gelifica Comum / Fecha Vias /<br/>Cega Visão Óptica"| Diesel["MATRIZ ENERGÉTICA & 4 PILARES<br/>(Diesel Único, Dutos Unificados,<br/>Químicos: Aditivado vs. Munição)"]
    Clima -->|"Hipotermia & Sobrecarga"| Pop["CIDADÃOS & POOL ÚNICO<br/>(Turnos 2x12h, 4 Classes,<br/>Hospitais, Milícia/Desmobilização)"]
    Diesel -->|"Calor, Estufas, Mobilidade<br/>e Munição Física"| Pop
    Diesel -->|"Retooling, Válvulas,<br/>Incêndios Químicos"| Combate["COMBATE RTS & DESTRUIÇÃO<br/>(Dano em 3 Faixas, Escombros,<br/>Blueprints, Alarme Civil)"]
    Pop -->|"Tripulação Compartilhada<br/>(Mot + Sol + Eng)"| Combate
    Rivais["3 ARQUÉTIPOS RIVAIS<br/>(Nômades, Trincheira, Consórcios)<br/>Simetria Tática + Diplomacia + Mundo Vivo"] -->|"Interdição, Artilharia,<br/>Fumaça e Saque"| Combate
    Combate -->|"Captura Intacta, Ruínas,<br/>Sobreviventes e Jazidas"| Comando["COMANDO EM ESCALA ILIMITADA<br/>(Single-Player, Pausa 0x-4x,<br/>Políticas de Distrito, Alertas)"]
    Comando -->|"Prioridades, Válvulas,<br/>Evacuação e Retooling"| Diesel
    Comando -->|"Expansão em Chunks<br/>e Trens Blindados"| Rivais
```

### 2.2. Tabela Mestre dos 10 Subsistemas da Fundação

| # | Subsistema | Decisões Fechadas | Regras-Chave & Tensão Central | Proteção Anti-Frustração / Anti-Softlock | Referência |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Escopo & Tempo** | 100% Single-Player; IP 100% original; Pausa Tática (`0× / 1× / 2× / 4×`); Terreno base estático | Profundidade sistêmica em escala ilimitada sem teste de APM nem custo de netcode PvP | Pausa livre para gerenciar múltiplas frentes, válvulas, *Blueprints* e *retooling* | [README](../README.md), [08](08-command-and-urban-combat.md) |
| **2** | **Mundo & Expansão** | Mapa procedural infinito em chunks; anéis crescentes de risco/recompensa; jazidas com exaustão progressiva | Jazidas caem gradualmente até piso residual (**~15–20%**), forçando expansão, oleodutos longos e **Trens Blindados** | Base antiga nunca seca a zero de surpresa; derrota só por colapso humano total (sem prédio central mágico) | [02](02-resources-and-buildings.md), [09](09-match-arc-and-foundation-matrix.md) |
| **3** | **Clima & Gelificação** | 4 degraus (`-10°C` a `-60°C+`); mecânica *Cold Crank*; previsão escalonada por Rádio/Radar (1 → 3–4 → 6+ turnos) | Diesel Comum gelifica em Nevasca Severa; motores ligados resistem +1 degrau; Radar vale tanto para meteorologia quanto para guerra | Engenheiro purga na crise; após a tempestade há **degelo natural lento**; veículos gelificados ainda giram torre/atiram | [07](07-climate-and-visibility.md) |
| **4** | **Energia & 4 Pilares** | **Diesel como energia única** (sem rede elétrica); 4 pilares (*Petróleo/Diesel, Aço, Químicos, Alimentos*) | **Químicos compartilhados** entre **Diesel Aditivado** e **Munição**; Estufas têm **inércia térmica** antes de congelar; Refeitórios geram estoque tampão e bônus térmico/moral | Economia enxuta sem espaguete de fios nem morte instantânea da safra | [02](02-resources-and-buildings.md), [05](05-building-tree.md) |
| **5** | **Rede de Fluidos & Logística** | Tubulação unificada por segmento; 3 prioridades (*Crítico/Normal/Baixo*); Válvulas + Tanques Locais; Limpa-Neves + *Half-Tracks* + Trens | Purga sazonal de Comum → Aditivado no mesmo duto; corte de duto gera contagem regressiva tática; Garagem/Pátio T1 reparam e repõem veículos leves | Zero espaguete de dutos paralelos; racionamento automático salva Caldeiras/Hospitais/Limpa-Neves primeiro; zero softlock veicular no T1 | [02](02-resources-and-buildings.md), [05](05-building-tree.md) |
| **6** | **Cidadãos & Força de Trabalho** | Pool único físico; turnos `2×12h` (`~6–8 min/dia em 1×`) + Turno Dobrado; 4 estados vitais; 4 classes + Milícia + Desmobilização + **Ração de Campanha** | Engenheiros cobrem Aditivos, Radar, Reparo **e Hospitais**; Tanques roubam **Motoristas** dos limpa-neves; tropas em combate acumulam **Fadiga de Front** (sem largar posto sob fogo) | **Dupla válvula anti-softlock:** escolas operam sem instrutor a ~25% + aquisição cara via refugiados/Consórcios; crescimento híbrido | [04](04-citizens-and-workforce.md) |
| **7** | **Construções & Retooling** | Árvore em 3 Tiers (**desbloqueio orgânico por infra, sem pontos de ciência**); Fábricas Duplas (*Retooling* ~1 turno + aço); hierarquia de vias | Cada estrutura de Tier 3 traz risco proporcional (Caldeira Central = alvo catastrófico; Fábrica de Munição = explosão em área) | *Retooling* acelera com Engenheiros; Garagem/Pátio T1 cobrem bootstrap civil antes da Fábrica Dupla | [05](05-building-tree.md) |
| **8** | **Destruição, Dano & Combate Urbano** | Destruição total de construções; dano em 3 faixas (`Íntegro / Danificado / Crítico`); Escombros + *Blueprints* (limpeza manual por Operários no T1, Tratores no T2); Alarme Local civil | Infantaria ganha cobertura pesada em escombros; incêndio químico proporcional ao volume real de diesel (+ dano térmico colateral); Artilharia no blip faz barragem imprecisa | Reparo automático e fila de *Blueprints* por prioridade; Caldeiras/Hospitais/Radares mantêm operação sob Alarme Local por padrão | [03](03-destruction-and-combat.md), [07](07-climate-and-visibility.md), [08](08-command-and-urban-combat.md) |
| **9** | **Comando em Larga Escala** | Políticas de Distrito livres (*Ruínas, Nevasca, Prioridade, Postura Militar*); Hierarquia de Alertas em 3 níveis | Transição natural de microgerenciamento inicial para comando estratégico de metrópole multi-distrito | Auto-Reconstruir/Fortificar e Auto-Aditivado eliminam fadiga de cliques em escala ilimitada | [08](08-command-and-urban-combat.md) |
| **10** | **Rivais, Diplomacia & Mundo Vivo** | 3 arquétipos (*Nômades, Estados de Trincheira, Consórcios Ferroviários*); simetria tática no mapa; diplomacia brutal leve; herança física | Cada rival ataca um pilar diferente; **guerra de interdição permite captura intacta de bases**; rivais também brigam entre si | Cadência escalonada (só Nômades leves no Tier 1); tributo/trégua física permite comprar tempo em crise climática | [06](06-rival-factions-and-units.md) |

---

### 2.3. Os 12 Invariantes de Design (Contratos Invioláveis antes do Código)

Qualquer mecânica, unidade, prédio ou decisão de implementação futura **deve respeitar todos os 12 invariantes abaixo**:

1. **IP 100% Original:** Estética dieselpunk brutalista glacial (1920–1950); zero termos, símbolos ou lore de terceiros.
2. **Diesel como Energia Única:** Jamais introduzir rede elétrica paralela; toda energia e calor nasce do Diesel e da sua química térmica.
3. **Presença Física Real:** Cidadãos, combustível, aço, munição e tributos diplomáticos nunca se teletransportam — sempre ocupam espaço, rotas e tempo de trânsito.
4. **Pool Humano Único:** Toda unidade militar nasce do mesmo cidadão que trabalha na cidade; baixas e internações em hospitais impactam diretamente a economia.
5. **Químicos como Dilema Central:** A mesma cadeia química sempre tensiona sobrevivência climática (*Diesel Aditivado*) contra poder de fogo (*Munição*).
6. **Tubulação Unificada + Falha Controlada:** Um único sistema de dutos segmentado por válvulas e tanques locais; nenhuma ruptura única pode matar instantaneamente um distrito.
7. **Destruição Sem Burocracia:** Tudo construído sobre o terreno base estático é destrutível, gera escombros úteis e alimenta reconstrução/reparo automático por prioridade.
8. **Sem Prédio Central Mágico:** Nenhum prédio único define derrota; enquanto houver população e capacidade para manter calor/abrigo em qualquer distrito, a cidade vive.
9. **Simetria Tática Rival:** No mapa visível e no combate, unidades e bases rivais sofrem gelificação, dependem de munição física, oleodutos, trilhos e radares.
10. **Zero Softlock Econômico ou Humano:** Jazidas preservam piso residual (~15–20%) e centros de formação operam lentamente mesmo sem instrutor.
11. **Escalabilidade Cognitiva (Distritos + Pausa):** Toda mecânica adicionada deve funcionar bem com 50 cidadãos **e** com 5.000 cidadãos via Políticas de Distrito e Pausa Tática.
12. **Clima Legível e Antecipável:** Regras climáticas disparam em 4 degraus claros e recompensam infraestrutura de Rádio/Radar com antecedência estratégica real.
