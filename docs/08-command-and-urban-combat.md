# 08 — Comando em Larga Escala e Combate Urbano

## 1. Modelo de Jogador e Controle de Tempo (Decisões Fechadas)

- **Escopo de Jogadores:** **100% Single-Player** na fundação do jogo. Isso viabiliza escala ilimitada com cidadãos individuais, diplomacia sistêmica e pausa tática completa sem as restrições de sincronização PvP.
- **Controle de Tempo:** **Pausa Tática completa + velocidades variáveis (`0× / 1× / 2× / 4×`)**.
  - O jogador pode pausar livremente para inspecionar gargalos de diesel, ajustar prioridades de válvulas, ordenar *retooling*, planejar reconstrução de *Blueprints* e coordenar múltiplas frentes RTS sem que o jogo vire teste de velocidade de cliques (APM).

---

## 2. Automação por Distrito (Escalabilidade sem Fadiga Cognitiva)

No início da partida, o jogador pode operar estruturas individualmente. Conforme a cidade cresce em escala ilimitada, o comando sobe para o nível de **Distritos (Setores)** através de **4 Políticas de Distrito** liberadas livremente:

| Política de Distrito | Opções | Uso Típico |
| :--- | :--- | :--- |
| **Destino Padrão de Ruínas** | `Auto-Reconstruir` · `Auto-Fortificar` · `Manual` | Distritos civis internos usam *Auto-Reconstruir*; distritos de fronteira usam *Auto-Fortificar* para virar linha defensiva sob ataque |
| **Protocolo de Nevasca** | `Auto-Injetar Aditivado` · `Manual` | Quando a Torre de Rádio prevê **Nevasca Severa**, válvulas do setor purgam automaticamente com Diesel Aditivado |
| **Prioridade Logística** | `Crítico` · `Normal` · `Baixo` | Unifica prioridade de **diesel**, **limpa-neves** e **tratores de limpeza de Blueprints** em um único controle |
| **Postura Militar do Setor** | `Guarnição Fixa` · `Patrulha & Escolta` | Define se as forças locais seguram bunkers/artilharia ou patrulham rotas e escoltam comboios/refugiados na área |

---

## 3. Hierarquia de Alertas (Anti-Fadiga em Mapas Grandes)

Para impedir que alertas rotineiros mascarem crises reais em uma metrópole extensa, a interface opera em **3 níveis estritos**:

1. **Crítico (Vermelho — Alerta sonoro + atalho de salto de câmera):**
   - Caldeira com reserva abaixo de ~15% · Hospital em lotação máxima · Infraestrutura Crítica sob ataque · Trem Blindado imobilizado · Fábrica de Munição em integridade crítica.
2. **Atenção (Âmbar — Fila lateral discreta):**
   - Previsão de Nevasca Severa (36–48h) · Jazida entrando em piso residual · *Retooling* concluído · Comboio de refugiados avistado na borda · Proposta/ultimato rival no rádio.
3. **Informativo (Silencioso / Overlay de Mapa):**
   - *Blueprints* concluídos · Degelo pós-nevasca concluído · Reparos rotineiros finalizados.

---

## 4. Comportamento Civil sob Fogo (Alarme & Abrigo)

Para evitar civis caminhando no meio de barragens de artilharia sem paralisar a cidade inteira ao primeiro tiro na fronteira, cada Distrito opera em **3 estados de segurança**:

1. **Normal:** Rotina padrão `2×12h`; civis apenas desviam de incêndios químicos ativos e vias bloqueadas por escombros.
2. **Alarme Local** *(dispara automaticamente na zona atingida ou manualmente pelo jogador no Distrito)*:
   - Civis não-combatentes interrompem deslocamentos externos e se abrigam no **Bloco Habitacional ou prédio de concreto mais próximo** (protegidos contra fogo leve e estilhaços; vulneráveis apenas se a estrutura ruir).
   - **Exceção vital por padrão:** **Caldeiras de Distrito, Hospitais e Torres de Rádio/Radar continuam operando sob Alarme Local** para impedir que o distrito congele ou fique cego durante o combate — o jogador mantém um comando explícito para evacuar também esses postos se o setor estiver perdido.
3. **Evacuação de Distrito** *(ordem manual)*:
   - Retira sistematicamente moradores e trabalhadores do setor condenado (a pé ou via *half-tracks*/trens de pessoal), preservando o pool humano para reconstrução na retaguarda.

---

## 5. Dano Parcial, Reparo Automático e Cobertura Urbana

### 5.1. As 3 Faixas de Integridade Estrutural
Antes de virar **Ruína (`0%`)**, toda construção passa por 3 estados legíveis (mapeados diretamente para o componente futuro `NeedsRepair`):

| Integridade | Estado | Efeito Operacional & Térmico | Ação de Reparo |
| :--- | :--- | :--- | :--- |
| **100% – 70%** | **Íntegro** | Operação e isolamento térmico a 100% | Reparo leve de baixa prioridade |
| **69% – 30%** | **Danificado** | Eficiência cai para **~70%**; **perde isolamento térmico** (exige mais calor / vaza calor); tanques e dutos sofrem **vazamento lento** de diesel | Entra na **fila automática de reparo** (Engenheiros + Aço), respeitando a Prioridade Logística do Distrito |
| **29% – 1%** | **Crítico** | **Operação parada** por risco estrutural; **Tanques cheios e Fábricas de Munição** entram em **alerta iminente de incêndio/explosão** ao próximo acerto | Prioridade máxima de salvamento antes do colapso em escombros |
| **0%** | **Ruína** | Escombros físicos + *Blueprint* (3 destinos: Reconstruir, Canibalizar ou Fortificar) | Segue Política de Ruínas do Distrito |

### 5.2. Cobertura Urbana e Papel da Infantaria (Anti-Spam de Tanques)
- **Escombros e Ruínas Fortificadas** fornecem **redução pesada de dano contra tiro direto** para Infantaria e **bloqueiam fisicamente blindados** até tratores limparem o trecho.
- Infantaria abrigada em concreto/bunkers mantém proteção térmica; em campo aberto na nevasca, depende de *half-tracks* aquecidos ou proximidade de caldeiras/incêndios.
- **Consequência tática:** Evita que tanques puros resolvam tudo sozinhos — tomar ou defender um distrito urbano exige armas combinadas (*Infantaria + Artilharia + Tratores/Engenheiros + Blindados*).
