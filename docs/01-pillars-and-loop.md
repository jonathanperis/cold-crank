# 01 — Pilares de Design e Core Loop

## 1. Identidade e Ambientação

- **Gênero:** City Builder / RTS (Estratégia em Tempo Real).
- **Tema:** **Dieselpunk glacial** — uma civilização industrial pesada tentando sobreviver e guerrear em um planeta congelado.
- **Estética:** Brutalismo industrial das décadas de 1920–1950: concreto monolítico, chapas de aço rebitado, tubulações expostas, motores a diesel barulhentos, neve acumulada e colunas de fumaça preta.
- **Diretriz de IP:** Universo 100% original. A atmosfera remete à dureza da sobrevivência no gelo, mas toda a fantasia mecânica gira em torno de **combustão interna, química do diesel, logística pesada e guerra industrial** — sem qualquer uso de marcas, termos ou lore de terceiros.

---

## 2. Os 4 Pilares de Design

### Pilar 1: Escala Ilimitada
O jogador pode expandir a malha urbana, as linhas férreas e os distritos industriais sem limite artificial de mapa ou de tamanho de cidade.
- **Implicação de design:** Sistemas de logística, aquecimento e reconstrução devem funcionar por **distritos, rotas e prioridades**, evitando microgerenciamento punitivo conforme a cidade cresce.

### Pilar 2: Logística Granular por Cidadão
Cada cidadão é um agente físico individual com trajeto real (`casa → trabalho → abrigo`) e estados próprios de **fome, frio e moral**.
- **Sem recrutamento mágico:** Existe um único pool populacional. As mesmas pessoas operam refinarias, limpam estradas com tratores, reparam dutos e tripulam veículos de combate.
- **Implicação de design:** Mobilizar um pelotão ou uma companhia blindada tem custo econômico e térmico imediato — fábricas desaceleram, caldeiras ficam subguarnecidas e a cidade sente a falta de cada soldado enviado ao front.

### Pilar 3: Combate RTS no Mesmo Mapa
Não há separação entre "mapa da cidade" e "arena de batalha". Grupos rivais atacam, cercam e disputam território no mesmo espaço físico onde a infraestrutura civil opera.
- **Implicação de design:** O urbanismo é também arquitetura militar. O posicionamento de refinarias, tanques de reserva, hospitais, trilhos e estradas define tanto a eficiência civil quanto a defensabilidade sob ataque.

### Pilar 4: Destruição Total das Construções
Qualquer estrutura construída pelo jogador (ou por rivais) sobre o terreno pode ser danificada e completamente destruída.
- **Decisão fechada:** O terreno base em si **não** é deformável inicialmente; a destruição atua sobre todas as construções e sobre a camada de superfície (escombros, acúmulo de neve e diesel derramado).
- **Implicação de design:** Perder estruturas faz parte do ritmo normal do jogo, e não de um "game over" frustrante — daí a existência de escombros úteis, *Blueprints* automáticos e reconstrução baseada em prioridades (detalhados em [03-destruction-and-combat.md](03-destruction-and-combat.md)).

---

## 3. Core Gameplay Loop

```mermaid
flowchart LR
    A["Extrair & Refinar<br/>(Petróleo → Diesel Comum / Aditivado)"] --> B["Aquecer & Abrir Rotas<br/>(Caldeiras, Oleodutos, Limpa-Neves)"]
    B --> C["Expandir Indústria & População<br/>(Habitação, Fábricas Duplas, Logística)"]
    C --> D["Enfrentar Clima & Rivais<br/>(Nevascas, Combate RTS, Interdição)"]
    D --> E["Conter Crises & Reconstruir<br/>(Válvulas, Reservas, Escombros/Blueprints)"]
    E --> A
```

### Ciclo de Curto Prazo (Minuto a Minuto)
1. Manter estradas transitáveis com limpa-neves e garantir fluxo físico de combustível e munição.
2. Responder a rupturas locais (cortes de oleoduto, incêndios químicos, escaramuças de fronteira) usando caminhões-tanque, engenheiros e tropas de reação rápida.
3. Ajustar prioridades de limpeza e reconstrução sobre *Blueprints* após ataques.

### Ciclo de Médio Prazo (Nevascas e Campanhas)
1. Preparar a cidade para frentes frias severas: estocar **diesel aditivado**, encher tanques de reserva locais e aquecer corredores logísticos críticos.
2. Alternar **fábricas de produção dupla** entre economia (tratores/logística) e guerra (tanques/veículos militares) conforme a pressão rival aumenta ou recua.
3. Gerenciar baixas humanas e casos de hipotermia nos hospitais sem quebrar a força de trabalho.

### Ciclo de Longo Prazo (Expansão Continental)
1. Conectar novos distritos e jazidas distantes via malha rodoviária mantida e **trens blindados**.
2. Consolidar fronteiras contra facções rivais distintas, convertendo ou reconstruindo zonas disputadas.

---

## 4. Tensões Centrais (Trade-offs)

| Tensão | Polo A | Polo B | Consequência Jogável |
| :--- | :--- | :--- | :--- |
| **Pool de Cidadãos** | Manter trabalhadores na indústria, logística e aquecimento | Convocar tropas e tripulações para o combate | Mobilização excessiva pode congelar a própria cidade antes do inimigo chegar |
| **Combustível** | Diesel Comum (mais barato/abundante) | Diesel Aditivado (resiste ao frio extremo) | Economizar no refino funciona em clima ameno, mas trava motores e dutos na nevasca |
| **Químicos** | Produzir Aditivos para Diesel de Inverno | Produzir Munição física para o front | Em cerco durante nevasca, você escolhe entre manter os motores girando ou os canhões atirando |
| **Fábricas Duplas** | Produzir tratores, limpa-neves e caminhões civis | Reconfigurar linha para tanques e veículos militares | Expansão logística e poder bélico competem pelo mesmo parque industrial |
| **Urbanismo** | Cidade compacta (mais fácil de aquecer e proteger) | Cidade espalhada (reduz dano em área de artilharia e incêndios) | Concentração térmica cria alvos lucrativos para bombardeio inimigo |
| **Ruínas de Combate** | Reconstruir a estrutura original via *Blueprint* | Canibalizar por aço imediato ou fortificar como bunker | Decisão tática em tempo real entre longo prazo econômico e sobrevivência imediata |

---

## 5. Status dos Tópicos de Fundação

- [x] **Rotina diária do cidadão e classes de trabalhadores:** Definido em [04-citizens-and-workforce.md](04-citizens-and-workforce.md) (turnos 2×12h, 4 estados vitais, 4 classes, milícia/desmobilização e crescimento híbrido).
- [x] **Ciclo climático e gelificação:** Definido em [07-climate-and-visibility.md](07-climate-and-visibility.md) (4 degraus de temperatura, *Cold Crank*, recuperação ativa + degelo lento e previsão escalonada por rádio).
- [x] **Arco da partida, condições de vitória/derrota e Matriz Mestre:** Definidos em [09-match-arc-and-foundation-matrix.md](09-match-arc-and-foundation-matrix.md) (Sandbox Infinito com Marcos Estratégicos, derrota sem prédio central mágico e 12 invariantes de design).
