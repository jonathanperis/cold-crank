# 03 — Destruição e Combate RTS

## 1. Combate no Mesmo Mapa

Em **Cold Crank**, o campo de batalha **é** a cidade. Esquadrões de infantaria, veículos blindados, baterias de artilharia e comboios rivais operam diretamente sobre as mesmas estradas, trilhos e distritos que mantêm a população viva.

Isso conecta diretamente tática militar e gestão urbana:
- **Alvos civis têm valor militar:** Cortar uma garagem de limpa-neves, uma torre de radar ou um oleoduto pode neutralizar um setor defensivo inteiro sem precisar destruir cada bunker frontalmente.
- **Combate consome a mesma população:** Cada soldado morto ou ferido é um trabalhador a menos nas refinarias, caldeiras ou tratores. Feridos retornam para os mesmos **hospitais** que já lutam contra surtos de hipotermia.
- **Logística militar é física:** Bunkers e baterias de artilharia consomem munição estocada localmente e precisam ser reabastecidos por caminhões meia-lagarta ou trens blindados.

---

## 2. Escopo da Destruição

- **Destruição total das edificações:** Toda estrutura construída sobre o mapa pode ser danificada e reduzida a escombros.
- **Terreno base estático (decisão fechada):** O relevo base não sofre deformação inicialmente. A mutabilidade do campo de batalha acontece na **camada de superfície**:
  - Acúmulo de neve (bloqueio de mobilidade)
  - Escombros de estruturas destruídas (cobertura e bloqueio)
  - Poças de diesel derramado e incêndios químicos

---

## 3. Destruição sem Frustração: Escombros e Plantas Fantasmas (*Blueprints*)

O maior risco de unir *City Builder* e *RTS destrutivo* é transformar cada ataque em um pesadelo burocrático de reconstruir dezenas de prédios manualmente. O sistema de ruínas e *Blueprints* resolve isso convertendo destruição em **decisão tática rápida**.

```mermaid
stateDiagram-v2
    [*] --> Operacional
    Operacional --> Danificada: Dano parcial
    Danificada --> Operacional: Reparo por engenheiros
    Danificada --> Ruina: Destruição total
    Operacional --> Ruina: Destruição direta

    state Ruina {
        [*] --> Escombros_e_Blueprint
        Escombros_e_Blueprint: Escombros físicos no chão\n+ Planta Fantasma (Blueprint)
    }

    Ruina --> Limpeza_e_Reconstrucao: 1. Reconstruir (prioridade na fila)
    Limpeza_e_Reconstrucao --> Operacional: Tratores limpam + Aço/Engenheiros

    Ruina --> Terreno_Livre: 2. Canibalizar (recupera aço rápido)
    Ruina --> Bunker_Improvisado: 3. Fortificar barato (linha de frente)
```

### Escombros com Valor Tático
Quando um prédio cai, seus escombros permanecem fisicamente no mapa:
- **Para veículos e logística:** Bloqueiam passagem e afunilam comboios ou blindados até serem removidos por tratores.
- **Para infantaria:** Funcionam como **cobertura tática**, transformando quarteirões bombardeados em zonas densas de combate urbano.

### Plantas Fantasmas (*Blueprints*)
- O molde original da construção destruída permanece registrado no chão automaticamente.
- Esse *Blueprint* alimenta uma **fila automática de recuperação**: **Operários** conseguem limpar escombros manualmente desde o Tier 1 (processo lento e exposto ao frio), enquanto **Tratores** (Tier 2) aceleram drasticamente a limpeza com proteção de cabine; em seguida, engenheiros + aço reconstroem o prédio sem o jogador precisar redesenhar o layout.
- O papel do jogador sobe de microgerenciamento para comando estratégico: **definir prioridades** (ex.: reconstruir primeiro a caldeira e o oleoduto, depois as habitações).

### Os 3 Destinos de uma Ruína
Em qualquer ruína, o jogador pode escolher entre três destinos:
1. **Reconstruir:** Mantém o *Blueprint* ativo na fila automática de limpeza e reconstrução.
2. **Canibalizar:** Desmonta os escombros rapidamente para recuperar **aço imediato** em situações de crise econômica ou cerco.
3. **Fortificar Barato:** Aproveita o concreto e o aço retorcido já presentes no local para erguer rapidamente um **bunker improvisado de linha de frente**, consolidando terreno disputado a baixo custo.

---

## 4. Interações Emergentes (Combate × Clima × Combustível)

### Incêndio Químico por Diesel Derramado
- Destruir um **tanque de reserva cheio** (ou veículo-tanque carregado) derrama diesel sobre a superfície e deflagra um incêndio químico cuja **duração e raio são estritamente proporcionais ao volume real de diesel armazenado** (impedindo o exploit de explodir tanques quase vazios como aquecedor ou fumaça barata).
- **Duplo efeito tático (com risco colateral):**
  - **Fumaça preta densa** que bloqueia linha de visão óptica (criando cortinas naturais para avanço ou recuo).
  - **Zona temporária de calor intenso**, derretendo neve ao redor — porém causando **dano térmico a prédios adjacentes e cidadãos que atravessem as chamas**.

### Nevasca, Visibilidade Zero e Guerra Eletrônica Rudimentar
- Durante nevascas severas, a visibilidade visual cai drasticamente.
- **Torres de Rádio / Radar** tornam-se alvos prioritários: sem elas, artilharias e defesas ficam cegas diante de ataques mecanizados que aproveitam a tempestade como cobertura.
- Veículos abastecidos apenas com **diesel comum** correm o risco de gelificar e imobilizar em pleno campo de batalha se ficarem expostos sem aditivos ou apoio térmico.

### Guerra de Interdição (Contagem Regressiva Tática)
- Graças às **válvulas de isolamento** e **tanques de reserva locais**, atacar a logística inimiga (ou defender a própria) cria objetivos dinâmicos claros:
  - Interceptar caminhões-tanque emergenciais tentando salvar um distrito isolado.
  - Escoltar limpa-neves sob fogo para reabrir uma estrada bloqueada antes que um bunker fique sem munição ou uma caldeira apague.

---

## 5. Status e Tópicos Restantes de Refinamento

- [x] **Facções Rivais:** Definidos os 3 arquétipos (*Nômades Motorizados*, *Estados Industriais de Trincheira* e *Consórcios Ferroviários*), simetria tática, presença híbrida e diplomacia pragmática leve em [06-rival-factions-and-units.md](06-rival-factions-and-units.md).
- [x] **Elenco Base de Unidades:** Definido com requisitos reais de tripulação, diesel e munição em [06-rival-factions-and-units.md](06-rival-factions-and-units.md).
- [x] **Visão e Detecção:** Definidas as 3 camadas (Óptica, Radar e Fumaça Química) + regra de Artilharia (barragem imprecisa no blip vs. tiro cirúrgico com observador) em [07-climate-and-visibility.md](07-climate-and-visibility.md).
- [x] **Cobertura, Alarme Civil e Destruição Parcial:** Definidas as 3 faixas de integridade (`Íntegro / Danificado / Crítico`), fila automática de reparo, Alarme Local e cobertura urbana em [08-command-and-urban-combat.md](08-command-and-urban-combat.md).
