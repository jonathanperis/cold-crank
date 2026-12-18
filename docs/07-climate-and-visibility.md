# 07 — Clima, Gelificação do Diesel e Regras de Visibilidade

## 1. Escala de Temperatura (4 Degraus Legíveis em Combate)

Embora a interface exiba temperatura em °C, as regras mecânicas operam em **4 degraus discretos** para leitura imediata durante crises e combates RTS:

| Faixa | Temperatura | Efeito no Diesel Comum | Neve & Mobilidade | Visibilidade Óptica | Exposição Civil |
| :--- | :---: | :--- | :--- | :---: | :--- |
| **1. Frio Moderado** | `-10°C` a `-20°C` | Fluxo 100% normal em dutos e motores | Acúmulo leve; estradas de concreto operam livremente | 100% | Trajetos curtos a pé seguros |
| **2. Frio Intenso** | `-25°C` a `-35°C` | Perde vazão em oleodutos padrão; motores desligados falham na partida (**Cold Crank**) | Limpa-neves obrigatórios nas artérias principais | ~75% | Trajeto longo a pé causa *Com Frio* |
| **3. Nevasca Severa** | `-40°C` a `-50°C` | **GELIFICA** em dutos padrão sem cobertura térmica e veículos/motores expostos | Estradas não limpas fecham rápido; nevasca cobre avanços nômades | ~25% | Fora de corredor aquecido causa *Congelamento* rápido |
| **4. Zero Branco** *(Evento Extremo)* | `-60°C` ou menos | Até duto aquecido entra no limite se caldeira próxima cair; **Aditivado obrigatório** em campo | Consumo térmico e acúmulo de neve no pico; crise sistêmica total | ~10% *(quase zero)* | Exposição prolongada leva rapidamente a *Hipotermia Severa* |

---

## 2. Mecânica-Assinatura: *Cold Crank* e Recuperação da Gelificação

### Partida a Frio (*Cold Crank*)
- Veículos abastecidos com **Diesel Comum** que permanecem **ligados (em movimento ou marcha lenta aquecida)** resistem a **1 degrau extra de frio** às custas de consumo contínuo de combustível.
- Se um veículo ou motor estacionário com Diesel Comum ficar **desligado/parado sem abrigo térmico**, o combustível gelifica no sistema e trava a partida (*Cold Crank*).

### Ciclo de Recuperação (Ativa na Crise + Degelo Lento Pós-Nevasca)
```mermaid
stateDiagram-v2
    [*] --> Fluxo_Normal
    Fluxo_Normal --> Vazao_Reduzida: Frio Intenso (-25°C a -35°C)
    Vazao_Reduzida --> Gelificado: Nevasca Severa sem Aditivado/Calor
    Fluxo_Normal --> Gelificado: Queda súbita / Caldeira apagada

    state Gelificado {
        [*] --> Travado
        Travado: Oleoduto interrompe fluxo (aciona tanque reserva)\nVeículo perde mobilidade (torre ainda atira c/ munição)
    }

    Gelificado --> Fluxo_Normal: Purga ativa por Engenheiro (imediata na crise)
    Gelificado --> Fluxo_Normal: Calor local restabelecido / Incêndio próximo
    Gelificado --> Degelo_Lento: Temperatura retorna a Frio Moderado
    Degelo_Lento --> Fluxo_Normal: Degelo natural gradual (sem micro eterno)
```

- **Em Oleodutos:** A gelificação interrompe o fluxo no segmento afetado e dispara a contagem regressiva dos **Tanques de Reserva Locais**. Durante a tempestade, **Engenheiros** podem purgar/aquecer o trecho sob fogo. Passada a nevasca, segmentos gelificados derretem gradualmente sozinhos para evitar microgerenciamento burocrático pós-crise.
- **Em Veículos de Combate / Logística:** Um tanque ou *half-track* gelificado **perde mobilidade**, mas **não vira sucata instantânea** — tanques ainda conseguem girar torre e disparar enquanto tiverem munição. Para recuperar movimento durante o frio extremo, precisa de **purga/reboque por Engenheiro ou veículo de apoio**.

---

## 3. Previsão Meteorológica Escalonada por Infraestrutura

O planejamento de *retooling* (~12h nas Fábricas Duplas), enchimento de tanques de **Diesel Aditivado** e negociação de tributos com Nômades depende diretamente da infraestrutura de rádio da cidade:

| Nível de Infraestrutura | Antecedência da Previsão | Inteligência Adicional |
| :--- | :---: | :--- |
| **Sem Torre de Rádio** | **~1 turno (12h)** | Apenas sinais ambientais básicos (queda barométrica/vento) — resposta puramente reativa |
| **Torre de Rádio / Radar (Tier 2)** | **3 a 4 turnos (36–48h)** | Mostra degrau de temperatura esperado e duração aproximada na linha do tempo |
| **Radar de Longo Alcance (Tier 3)** | **6+ turnos (72h+)** | Previsão estendida + detecção precoce de comboios nômades se formando na cauda da nevasca |

> **Implicação estratégica:** Perder suas Torres de Rádio/Radar em um ataque inimigo não apenas cega sua defesa na tempestade atual — também **cega seu planejamento econômico** para a próxima frente fria.

---

## 4. As 3 Camadas de Percepção (Óptica × Radar × Fumaça Química)

| Camada | O que Revela | Afetada por Nevasca? | Afetada por Fumaça de Diesel? | Uso em Combate |
| :--- | :--- | :---: | :---: | :--- |
| **Visão Óptica** *(Unidades, Bunkers, Torres)* | Identificação completa do alvo e coordenadas exatas | **Sim** (cai até ~10% no Zero Branco) | **Sim (100% bloqueada)** | Tiro direto preciso e observação para artilharia cirúrgica |
| **Radar / Rádio** *(Torres Tier 2 e 3)* | **Blips de contato** (posição, direção e classe de massa: *leve / blindado / trem*) | **Não** (ignora neve e noite) | **Não** (ondas de rádio atravessam fumaça comum) | Alerta antecipado, vetorização de patrulhas e fogo de barragem |
| **Incêndio Químico** *(Tanque cheio / Consórcios)* | Cria **cortina opaca de fumaça** + **bolsão temporário de calor intenso** | Fumaça dispersa um pouco mais rápido sob vento extremo | — | Cega bunkers/tanques sem radar, derrete neve local e causa dano térmico a quem atravessa as chamas |

### Regra de Artilharia × Radar
- **Sem Observador Visual (apenas Blip de Radar):** Baterias de Artilharia **podem disparar**, mas em **modo de Barragem / Área (dispersão larga)**. Serve para suprimir colunas grandes, atrasar avanços ou punir aglomerações, ao custo de **alto gasto físico de munição**.
- **Com Observador Visual (Infantaria, *Half-Track* batedor ou Bunker com linha de visão):** A artilharia converte para **Fogo Cirúrgico** (alta precisão contra alvos específicos como tanques pesados, caldeiras ou trilhos).
- **Consequência de design:** Mantém o Radar indispensável na nevasca **sem eliminar o papel tático de batedores e infantaria avançada** em campo aberto.
