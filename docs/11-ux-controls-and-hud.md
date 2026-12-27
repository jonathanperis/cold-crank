# 11 — UX, Controles Híbridos (City Builder × RTS), HUD e Overlays

Em **Cold Crank**, o jogador alterna o tempo todo entre planejar uma metrópole industrial (turnos, válvulas, oleodutos, *Blueprints*) e comandar tropas em combate urbano sob nevasca. A arquitetura de UX existe para garantir **zero colisão de intenção** entre os dois gêneros e **baixa fadiga cognitiva em escala ilimitada**.

---

## 1. Posicionamento Espacial (Decisão Fechada)

- **Construções em Grade Ortogonal (`90° / 45°`) com Snap Inteligente:**
  - Mantém a estética brutalista ordenada, simplifica colisões, cobertura de escombros e geração de *Flow Fields* por chunk.
  - Rotação em incrementos de `45°` (`R`) permite acompanhar avenidas diagonais e fronteiras sem perder o encaixe limpo.
- **Estradas, Oleodutos e Trilhos por Arraste Inteligente (*Spline / Smart Drag*):**
  - Desenhados por arraste contínuo com curvas suaves (especialmente para **Trilhos de Trem Blindado**) e **encaixe automático** em conectores de refinarias, tanques e estações.
  - Interseções de oleoduto sugerem encaixe rápido de **Válvulas de Isolamento** em 1 clique.

---

## 2. Mapa de Controles Híbridos (Zero Conflito)

### 2.1. Câmera e Controle de Tempo
| Ação | Atalho Padrão | Comportamento |
| :--- | :--- | :--- |
| Mover câmera (Pan) | `W A S D` / Setas / Borda | Deslocamento suave sobre chunks infinitos |
| Girar câmera `360°` | `Q / E` ou `Botão do Meio + Arrastar` | Essencial para inspecionar escombros e ruas atrás de blocos altos |
| Zoom Contínuo | `Scroll` | Vai do Zoom Tático (`45°`) até a Vista Estratégica de Metrópole (`80°`) |
| **Pausa Tática** | `Espaço` | Congela simulação (`0×`) permitindo dar todas as ordens civis e militares |
| Velocidades (`1× / 2× / 4×`) | `-` / `+` *(ou `Z / X / C`)* | Altera ritmo sem colidir com Grupos RTS (`1..9`) |

### 2.2. Seleção Inteligente e Separação City Builder × RTS
| Interação | Regra de Comportamento | Por que evita frustração |
| :--- | :--- | :--- |
| **Arrastar `LMB` (Box Select)** | Seleciona **exclusivamente Unidades Militares** (Infantaria, Milícia, Engenheiros de Combate, Tanques, Artilharia, Trens armados) | Nunca pega 50 operários civis ou prédios no meio de um tiroteio |
| **`Alt + Arrastar LMB`** | Seleciona **Veículos Civis e Equipes de Apoio** (Limpa-Neves, Tratores, *Half-Tracks* de carga/tanque, Engenheiros civis) | Permite micro-comandar entregas emergenciais ou purgas sem poluir a seleção militar |
| **Clique simples `LMB`** | Seleciona o alvo exato sob o cursor (Prédio, Ruína, Válvula, Distrito ou Unidade) | Inspeção imediata em 1 clique |
| **`RMB` com Unidade Selecionada** | **Ordem Contextual RTS:** Mover · Atacar · Ocupar Bunker/Ruína · Escoltar Comboio · Purgar Duto/Reparar *(se Engenheiro)* | Fluxo clássico e imediato de RTS |
| **`RMB` ou `Esc` em Modo Construção** | **Cancela imediatamente** o posicionamento de prédio/duto/trilho | Impede construir estruturas por acidente ao reagir a um ataque |
| **Grupos de Controle RTS** | `Ctrl + 1..9` (salvar) · `1..9` (selecionar) | Acesso instantâneo a pelotões móveis, baterias de artilharia e trens blindados |
| **Marcos & Balanço Global** | `N` | Abre/fecha o resumo de Marcos Estratégicos e balanço de turnos sem poluir o HUD fixo *(Diplomacia: `Y`)* |

> **Regra de Zero Colisão:** Em modo normal, `1..9` selecionam **Grupos de Controle RTS**; com o **Dock de Construção** aberto, `1..7` escolhem slots de construção; `WASD` + `Q/E` controlam a câmera; `Espaço` e `Z/X/C` (`-`/`+`) controlam o tempo; `N` (Marcos), `Y` (Diplomacia) e atalhos contextuais (`B`, `V`, `T`, `G`, `K`, `F`) nunca sobrepõem câmera nem grupos.

---

## 3. Estética e Layout do HUD (<15% da Tela)

**Estética fechada — Industrial Brutalista Limpo:** Molduras finas em aço escovado escuro (`#1A1F24`), tipografia técnica limpa, mostradores analógicos sutis (termômetro e pressão de diesel) e disciplina cromática idêntica ao mundo (`Âmbar` = Calor/Diesel Comum · `Ciano` = Aditivado/Químicos · `Vermelho` = Crise).

```text
+-----------------------------------------------------------------------------------+
| [Diesel C/A | Aço | Quím | Alim | Mun]   [ -42°C | DIA 08:30 | || 1x 2x 4x ]      |
| [Op  Eng  Mot  Sol | Moral ████░ ]       [ Previsão Rádio: ❄ -> ❄❄ -> 🌪 -> ❄ ]   |
|                                                                           [ ! ]   |
|                                                                           [ ! ]   |
|                                                                           [ ▲ ]   |
|                         ÁREA DE GAMEPLAY LIVRE (>85%)                             |
|                                                                                   |
|                                                                                   |
| [F1][F2][F3][F4][F5]                                                              |
| +-------------+   +-----------------------------------------------------------+   |
| |  MINIMAPA   |   |  DOCAGEM CONTEXTUAL (Alterna conforme seleção):           |   |
| |   RADAR     |   |  • Sem seleção: Barra de Construção (5 categorias)        |   |
| |  (Chunks)   |   |  • Prédio/Ruína: Turnos / Prioridade / Retooling / 3 Dest.|   |
| +-------------+   |  • Tropas: Ordens RTS / Cobertura / Diesel-Mun-Ração      |   |
|                   +-----------------------------------------------------------+   |
+-----------------------------------------------------------------------------------+
```

### Detalhamento dos 5 Blocos do HUD
1. **Topo Esquerdo (Recursos & Pool Único):** Mostra os 4 Pilares + Munição com setas de tendência por turno (`▲ / ▼`) e contagem das 4 classes (`livres / total`) + barra fina de Moral Global.
2. **Topo Centro (Clima, Turnos & Tempo):** Termômetro analógico compacto, degrau térmico atual, relógio `DIA / NOITE` (`2×12h`), controles de Pausa/Velocidade e **Fita de Previsão do Rádio** (expande de 1 turno para 3–4 ou 6+ conforme Torres de Rádio/Radar ativas).
3. **Borda Direita (Pilha de Alertas Hierarquizados):**
   - **Vermelho (Crítico):** Caldeira <15% de reserva, Hospital lotado, Infra Crítica sob ataque, Trem imobilizado, Fábrica de Munição em estado Crítico. Clique salta câmera direto para o evento.
   - **Âmbar (Atenção):** Nevasca prevista em 36h, Jazida em piso residual, *Retooling* pronto, Refugiados na borda e **Chamado de Rádio Diplomático** (tributo/trégua/pedágio rival — clicar abre card direto de decisão, evitando aba fixa de diplomacia 4X no HUD).
   - **Informativos:** Não entram na pilha (ficam silenciosos no mundo/overlay).
4. **Base Esquerda (Minimapa Radar + 5 Overlays `F1–F5`):** Exibe contornos de distritos, manchas de calor âmbar, varredura de radar ciano e blips rivais vermelhos.
5. **Base Centro/Direita (Docagem Contextual Única):**
   - *Sem seleção:* 5 abas compactas de construção (`Térmico` · `Logística` · `Indústria/Sobrevivência` · `Militar` · `Vias & Distritos`).
   - *Prédio selecionado:* Integridade (`Íntegro/Danificado/Crítico`), chave de turnos (`1× / 2× / Dobrado`), Prioridade (`Crítico/Normal/Baixo`) e ação especial (ex.: botão `T` **Retooling Civil ↔ Militar** na Fábrica Dupla, `V` **Injetar Aditivado** na Válvula, **`P` Purgar (Eng)** ou `G` **Alarme Local** no Distrito).
   - *Cidadão selecionado (Inspetor Individual estilo RCT):* Abre cartão lateral compacto à esquerda exibindo **nome, idade, classe, traços individuais, 5 vitais, histórico pessoal, últimos 4 pensamentos datados** e botão **`[Seguir Câmera]`** para acompanhar o cidadão caminhando pela cidade; abaixo da faixa de previsão (`48h`), o botão clicável **`Vozes`** resume os pensamentos mais frequentes da cidade e salta/seleciona um cidadão afetado em 1 clique.
   - *Ruína selecionada:* 3 botões grandes e imediatos — **`[B]` Reconstruir** · **`[K]` Canibalizar (+Aço)** · **`[F]` Fortificar (Bunker)**.
   - *Unidades selecionadas:* Ações RTS (Mover/Atacar/Manter Posição/Abrigar/Escoltar) + 3 micro-medidores físicos (**Diesel · Munição · Ração/Fadiga**).

---

## 4. Os 5 Overlays Táticos (`F1–F5`)

Cada overlay responde a uma pergunta estratégica específica em 1 segundo e funciona em qualquer nível de zoom (inclusive no Zoom Estratégico de Metrópole):

| Tecla | Overlay | O que Destaca no Mapa | Quando o Jogador Usa |
| :---: | :--- | :--- | :--- |
| **`F1`** | **Calor (*Heatmap*)** | Gradiente âmbar (quente) → azul escuro (congelante); bordas de Estufas e Habitações em risco piscam | Antes da nevasca ou após bombardeio de Caldeira |
| **`F2`** | **Rede de Diesel & Válvulas** | Oleodutos coloridos por fluido (`Âmbar` = Comum · `Ciano` = Aditivado · `Geada branco-azul piscante` = Gelificado), prioridade `1/2/3` nas válvulas e contagem regressiva dos Tanques Locais | Purga sazonal para Aditivado e resposta a rupturas sob fogo |
| **`F3`** | **Mobilidade, Neve & Escombros** | Vias transitáveis vs. obstruídas por neve/escombros, rotas dos limpa-neves, filas de tratores e integridade dos trilhos | Durante nevascas ou após bombardeio para reabrir corredores de turno/munição |
| **`F4`** | **Visão, Radar & Cobertura** | Raios ciano das Torres de Radar, visão óptica atual (encolhida na nevasca), zonas opacas de fumaça química e bônus de cobertura em escombros | Posicionamento de bunkers, artilharia, batedores e defesa contra Nômades/Consórcios |
| **`F5`** | **Distritos & Políticas** | Delimitação visual dos Distritos, estado de **Alarme Local / Evacuação**, política de ruínas (`Auto-Reconstruir / Auto-Fortificar`) e fila global de *Blueprints* | Gestão em escala ilimitada com múltiplos distritos |

---

## 5. Mockup Visual do HUD (`docs/concepts/07-hud-mockup.jpg`)

![Mockup Visual do HUD Industrial Brutalista](concepts/07-hud-mockup.jpg)

- Valida a ocupação enxuta (<15% da tela) em aço escovado escuro: recursos + 4 classes no topo esquerdo, termômetro `-42°C` + relógio `2×12h` + controles `1×/2×/4×` + previsão de rádio no topo centro, alertas críticos/atenção empilhados à direita, minimapa de radar com `F1–F5` na base esquerda e docagem contextual limpa na base centro.
- *Notas de implementação (fidelidade aos Invariantes):*
  - Atalhos da docagem inferior seguem o mapa sem colisão da Seção 2 (`B/V/T/G/K/F`), deixando `WASD/Q/E` exclusivos para câmera e `1..9` exclusivos para Grupos RTS.
  - Em conformidade com o **Invariante #2 (Diesel como energia única)**, o build 3D e os ícones finais não devem conter postes/fios elétricos nas ruas nem símbolo de raio elétrico no alerta de *Cold Crank* (usar ícone de pistão/manivela congelada).

### Status de Implementação (1:1 Riveted Brutalist HUD)
- Implementado em `src/game/assets/ui/` (atlas `HudAtlas` gerado por `tools/assets/build_ui_pack.py` + `build_hud_atlas.py`, **`47` assets 3D runtime**), `src/game/scripts/ui/climate_gauge_cluster.gd` (mostrador analógico `-42°C` + disco `2×12h` + controles `|| / 1× / 2× / 4×` + previsão `+12h..+48h`), `src/game/scripts/ui/crt_radar_minimap.gd` (radar CRT interativo + `F1–F5`) e tela título limpa (`GameplayHudRoot` oculto atrás do painel rebitado).
