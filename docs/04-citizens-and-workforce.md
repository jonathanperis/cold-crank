# 04 — Cidadãos, Rotina Diária e Classes de Trabalhadores

## 1. Princípio Fundamental: Pool Único e Presença Física

Em **Cold Crank**, não existe abstração entre "população civil" e "exército". Todo cidadão é um agente físico único no mapa que caminha, embarca em veículos, sente frio, sente fome, adoece, luta e morre.

- **Sem recrutamento mágico:** Cada soldado em um bunker ou piloto em um tanque saiu fisicamente de um bloco habitacional e deixou de operar uma caldeira, refinaria ou limpa-neve.
- **Urbanismo é logística humana:** Distância entre habitação, trabalho, refeitório e hospital gera tempo real de deslocamento e exposição térmica.

---

## 2. Rotina Diária e Regime de Turnos

### Regime de 2 Turnos de 12h (Dia / Noite) e Escala Temporal
A cidade opera em um ciclo previsível de **2 turnos fixos de 12 horas** (Turno Dia e Turno Noite), com referência inicial de **`1 dia in-game (24h) ≈ 6 a 8 minutos reais em velocidade 1×`** (`1 turno de 12h ≈ 3–4 min`; `36h de alerta de rádio ≈ 9–12 min`; `30 min reais ≈ 4–5 dias`):

- **Infraestrutura Crítica (24/7):** Caldeiras de distrito, refinarias, hospitais, torres de rádio/radar, postos de guarda e bunkers exigem **os dois turnos preenchidos** para não parar. Se uma caldeira ou oleoduto parar na virada da noite em nevasca, o diesel começa a gelificar.
- **Indústria / Obras Flexíveis (1 ou 2 turnos):** Extração secundária, fábricas fora de crise e canteiros podem operar em **1 turno (12h)** para economizar mão de obra e combustível, ou dobrar para 2 turnos (com duas equipes) quando a produção precisa acelerar.
- **Turno Dobrado de Emergência (24h):** O jogador pode ordenar que a equipe atual permaneça no posto por um segundo turno seguido em emergências (ex.: nevasca severa ou cerco).
  - **Custo:** Queima rapidamente **Moral** e acumula **Fadiga**, elevando a chance de acidentes industriais (enviando feridos ao hospital) e queda de eficiência após o pico.

```mermaid
flowchart LR
    Home["Bloco Habitacional<br/>(Aquecimento + Descanso)"] --> Commute1["Trajeto de Ida<br/>(A pé ou Transporte de Pessoal)"]
    Commute1 --> Shift["Turno de 12h<br/>(Trabalho / Guarnição / Combate)"]
    Shift -->|"Emergência ativada"| Double["Turno Dobrado (+12h)<br/>(-Moral, +Fadiga, Risco de Acidente)"]
    Double --> Feed["Alimentação<br/>(Refeitório ou Casa)"]
    Shift -->|"Fim normal"| Feed
    Feed --> Commute2["Trajeto de Volta"]
    Commute2 --> Home
    Commute1 -.->|"Hipotermia / Ferimento"| Hosp["Hospital<br/>(Operado por Engenheiros)"]
    Shift -.->|"Combate / Acidente / Frio"| Hosp
    Hosp -->|"Recuperado"| Home
```

### Atraso Orgânico na Troca de Turno
A troca de turno acontece **fisicamente no posto**:
- Se uma nevasca fecha a estrada ou um bombardeio cria escombros no caminho, o turno seguinte atrasa.
- Enquanto a equipe substituta não chega (ou chega com hipotermia), o posto perde rendimento ou fica momentaneamente subguarnecido — criando consequências reais para logística obstruída sem penalidades artificiais.

### Rotina em Campanha e Guarnição Avançada (Soldados sob Fogo)
Tropas em bunkers avançados, artilharia ou colunas blindadas **não abandonam o posto no meio de um combate** para caminhar até o Refeitório:
- **Ração de Campanha:** Entregue fisicamente junto com a munição para bunkers, casamatas, trens e *half-tracks* de apoio.
- **Fadiga de Front:** Enquanto houver ração e abrigo/cabine, o soldado mantém o posto continuamente durante cercos, mas acumula **Fadiga de Front** (queda gradual de Moral e precisão), incentivando o jogador a **rotacionar pelotões no Quartel** entre batalhas.

### Mobilidade de Pessoal em Escala Ilimitada
Para conciliar **Escala Ilimitada** (Pilar 1) com **Trajeto Físico** (Pilar 2), o deslocamento de cidadãos evolui em camadas:
1. **A pé (curta distância):** Viável dentro do distrito, especialmente ao longo de ruas cobertas por caldeiras / corredores aquecidos. Fora de zonas térmicas, o cidadão acumula frio rapidamente.
2. **Transporte Coletivo Rodoviário (média distância):** Caminhões meia-lagarta (*half-tracks*) configurados em rotas de transporte levam equipes inteiras para jazidas, refinarias periféricas e frentes de combate com proteção térmica na cabine.
3. **Vagões de Pessoal em Trem Blindado (longa distância):** Essenciais para conectar distritos remotos em grandes mapas, protegendo trabalhadores contra nevascas e ataques de interdição.

---

## 3. Os 4 Estados Vitais (e Retroalimentação)

| Estado | Como Varia | Efeitos no Gameplay |
| :--- | :--- | :--- |
| **Frio / Hipotermia** | Cai ao ar livre, em prédios sem calor ou em combate exposto; recupera em blocos habitacionais aquecidos, cabines de veículos e próximo a fontes de calor | 4 estágios: *Confortável* → *Com Frio* (-velocidade e -produção) → *Congelamento* (precisa de abrigo/hospital) → *Hipotermia Severa* (incapacitado no chão; risco de morte sem resgate/hospital). |
| **Fome / Nutrição** | Consumida ao fim do turno (em casa ou refeitório de distrito) | Fome reduz velocidade de deslocamento, derruba moral e **reduz a resistência ao frio** — uma população mal alimentada entra em hipotermia muito mais cedo. |
| **Saúde / Ferimentos** | Atingida por combate, acidentes de turno dobrado ou hipotermia severa | Exige leito no **Hospital** e atendimento de **Engenheiros**. Enquanto internado, o cidadão sai do pool produtivo e militar. |
| **Moral / Disciplina** | Sobe com casa aquecida, alimentação regular e defesas bem-sucedidas; cai com frio, fome, baixas de colegas e turnos dobrados | Moral baixa reduz cadência industrial, derruba a **coesão em combate** (soldados recuam/perdem precisão sob fogo pesado) e, em níveis críticos, leva trabalhadores a recusar turnos dobrados. |

### Cadeia de Pressão Sistêmica (Sem Morte Instantânea)
Os estados formam um ciclo claro de aviso antes do colapso:
> *Estrada bloqueada → Atraso de comida/combustível → Fome + Frio → Aumento de casos de Hipotermia → Lotação nos Hospitais → Engenheiros desviados da indústria/reparos → Gargalo no Diesel Aditivado.*

O jogador enxerga os sintomas cedo e decide onde intervir (abrir rota com limpa-neves, racionar, priorizar hospital ou desmobilizar tropas).

### 3.1. Individualidade Estilo *RollerCoaster Tycoon* (Perfil, Traços, Pensamentos e *Vozes da Cidade*)
Para dar alma a cada habitante sem quebrar a **escala ilimitada** nem gerar fadiga de microgestão, todo cidadão carrega um perfil individual compacto (`CitizenProfileComponent`, struct *unmanaged* zero-allocation):
- **Identidade e Histórico:** nome completo determinístico (`1.024` combinações dieselpunk), idade e contadores pessoais (`turnos concluídos`, `sopas quentes`, `episódios de hipotermia` e `purgas de Cold Crank`).
- **Traços com Impacto Real na Simulação:** pares compatíveis como *Sangue Frio* (`×0,72` perda térmica) vs. *Friorento* (`×1,38` e busca abrigo antes), *Fôlego de Ferro*, *Apetite Forte*, *Metódico* (purga `20%` mais rápido), *Estoico* vs. *Crítico Vocal* (limiar individual de moral para **recusar Turno Dobrado**) e *Veterano*.
- **Diário Circular de Pensamentos (4 slots datados):** registra eventos reais vividos por aquele indivíduo (atraso na neve, sopa quente no refeitório, hipotermia, recusa de dobra, purga de duto, previsão de nevasca, promoção na escola técnica).
- **Ponte Macro (*Vozes da Cidade*):** um histograma agregado (`ThoughtHistogram[16]`) espelha o painel de pensamentos de *RollerCoaster Tycoon* — o jogador acompanha os problemas dominantes da população num único botão e, com 1 clique, salta e segue a câmera em um cidadão vivendo exatamente aquele problema.

---

## 4. As 4 Classes de Trabalhadores

O jogo mantém exatamente **4 classes** — enxuto o suficiente para leitura rápida em larga escala, mas profundo nos gargalos de alocação.

```mermaid
flowchart LR
    Base["Operário<br/>(Cidadão Base)"] -->|"Treino longo<br/>(Escola Técnica)"| Eng["Engenheiro<br/>(Aditivos, Radar, Reparo, Hospital)"]
    Base -->|"Treino médio<br/>(Garagem / Pátio)"| Drv["Motorista<br/>(Limpa-Neves, Caminhões, Trens, Tanques)"]
    Base -->|"Treino militar<br/>(Quartel)"| Sol["Soldado<br/>(Infantaria, Bunkers, Artilharia, Torre de Tanque)"]
    Base -.->|"Convocação instantânea<br/>(Paiol / Bunker)"| Mil["Milícia de Emergência<br/>(Operário armado c/ penalidades)"]
    Mil -.->|"Fim da crise"| Base
    Sol -.->|"Desmobilização<br/>(Reserva Civil)"| Base
```

### 4.1. Operário (Base Industrial)
- **Origem:** Todo cidadão adulto saudável começa como Operário.
- **Funções:** Operação padrão de caldeiras, refinarias (diesel comum), extração, fábricas de linha, carga/descarga manual, obras básicas e suporte logístico.
- **Papel no design:** Massa crítica da economia e reservatório de onde todas as especializações e a milícia emergencial são retiradas.

### 4.2. Engenheiro (Especialista Técnico e Médico)
- **Formação:** Treinamento longo (estrutura técnica dedicada). Recurso humano mais caro e difícil de repor.
- **Funções:**
  - **Química & Energia:** Refino de **diesel aditivado** (obrigatório para o frio extremo).
  - **Infraestrutura sob Fogo:** Reparo rápido de oleodutos, válvulas de isolamento e coordenação de reconstrução de *Blueprints*.
  - **Detecção:** Operação de **torres de rádio / radar** (vitais na nevasca).
  - **Medicina de Guerra e Inverno:** Operação dos **Hospitais** (hipotermia + feridos de combate).
- **Dilema central:** Manter apenas 4 classes torna o Engenheiro o principal gargalo de crise — durante uma nevasca com ataque inimigo, o jogador precisa decidir se seus engenheiros salvam vidas no hospital, mantêm o radar/aditivos rodando ou correm sob fogo para fechar uma ruptura de oleoduto.

### 4.3. Motorista (Operador de Máquinas e Veículos)
- **Formação:** Treinamento médio (garagem / escola de condução).
- **Funções Civis:** Dirige **limpa-neves**, **tratores de limpeza de escombros**, **caminhões meia-lagarta** (carga, combustível emergencial e transporte de pessoal) e **locomotivas de trem blindado**.
- **Funções Militares:** Atua como **piloto e mecânico de bordo** em tanques e veículos blindados (incluindo manter motores rodando no frio).
- **Dilema central:** Veículos de combate disputam diretamente os mesmos motoristas da logística urbana. Tripular uma nova companhia de tanques esvazia limpa-neves e caminhões-tanque se o jogador não planejou a formação antes.

### 4.4. Soldado (Combatente e Guarnição)
- **Formação:** Treinamento militar (quartel / campo de instrução).
- **Funções:** Infantaria de linha de frente, guarnição de **bunkers**, operação de **baterias de artilharia** e função de **artilheiro/comandante** em tanques e trens blindados.
- **Diferenciais vs. Milícia:** Melhor disciplina sob artilharia, uso eficiente de cobertura em escombros, maior precisão e melhor resistência ao frio em posições avançadas.
- **Desmobilização:** Fora de combate ativo (ou durante crises severas de inverno), Soldados podem ser **desmobilizados** de volta ao pool civil para reforçar caldeiras e indústria, mantendo sua instrução registrada (ou com retreinamento rápido ao retornar às armas — *calibragem fina a definir*).

### 4.5. Milícia de Emergência (Estado Temporário do Operário)
- **Como funciona:** Quando um setor da cidade é invadido de surpresa, o jogador pode acionar convocação de emergência em paióis ou bunkers próximos.
- **Efeito:** Operários locais largam imediatamente seus postos civis, pegam armas e assumem defesa de emergência.
- **Trade-off:** Resposta instantânea que pode salvar um distrito, mas a Milícia tem moral frágil, menor eficácia em combate, congela mais rápido em campo aberto e **paralisa na hora** as fábricas/caldeiras de onde saiu.

### 4.6. Proteção Anti-Softlock de Especialistas
Como a **Escola Técnica**, o **Centro de Condução** e o **Quartel** normalmente usam um instrutor da respectiva classe, perder os últimos especialistas em um bombardeio poderia travar a cidade permanentemente. Duas válvulas de segurança impedem esse softlock:
1. **Formação Autodidata (Sem Instrutor):** Qualquer centro de formação continua operando mesmo sem instrutor da classe, mas a **~25% da velocidade normal** (*treinamento por manuais técnicos/prática de campo*).
2. **Aquisição Externa em Crise:** Comboios raros de refugiados podem trazer especialistas isolados, e trocas de emergência de alto custo com **Consórcios Ferroviários** permitem recrutar especialistas externos em aço/diesel.

### Matriz de Tripulação Compartilhada (Resumo)
| Ativo / Estrutura Crítica | Operários | Engenheiros | Motoristas | Soldados |
| :--- | :---: | :---: | :---: | :---: |
| Caldeira de Distrito | Principal | — | — | — |
| Refinaria (Diesel Comum → Aditivado) | Base | Obrigatório p/ Aditivado | — | — |
| Hospital | — | Obrigatório | — | — |
| Torre de Rádio / Radar | — | Obrigatório | — | — |
| Garagem de Limpa-Neves / Caminhões | Suporte | — | Obrigatório | — |
| Trator de Limpeza de Escombros | — | — | Obrigatório | — |
| Bunker / Bateria de Artilharia | — *(ou Milícia)* | — | — | Obrigatório |
| Tanque / Blindado | — | — | Obrigatório (piloto) | Obrigatório (torre) |
| Trem Blindado | — | Opcional (reparo) | Obrigatório (locomotiva) | Obrigatório (vagões armados) |

---

## 5. Dinâmica Populacional (Crescimento Híbrido)

Para sustentar uma cidade de **escala ilimitada** sem quebrar o peso de cada perda humana, a população cresce por duas vias complementares:

1. **Comboios de Refugiados e Migrantes (Motor Principal de Expansão):**
   - Atraídos periodicamente para a cidade quando ela oferece **calor estável, excedente de comida, abrigo disponível e segurança**.
   - **Presença física:** Chegam pelas bordas do mapa/rotas de fronteira — exigindo estradas desobstruídas por limpa-neves e, às vezes, escolta contra saqueadores até os blocos habitacionais.
   - Chegam majoritariamente como Operários (com eventuais especialistas raros em comboios especiais).
2. **Crescimento Natural Lento (Base de Longo Prazo):**
   - Blocos habitacionais bem aquecidos, com alimentação estável e baixa pressão hospitalar geram crescimento demográfico gradual ao longo do tempo.
   - Mantém o valor estratégico de proteger os bairros civis: perder um bloco habitacional cheio em bombardeio destrói tanto força de trabalho imediata quanto capacidade futura de reposição.

---

## 6. Conexões com Outros Documentos

- **Árvore de Construções ([05-building-tree.md](05-building-tree.md)):** Integra **Estufas + Refeitórios**, **Escola Técnica** (Engenheiros), **Centro de Condução** (Motoristas), **Quartel/Paiol** (Soldados e Milícia) e **Estações de Transporte de Pessoal**.
- **Facções Rivais ([06-rival-factions-and-units.md](06-rival-factions-and-units.md)):** Nômades interceptam comboios de refugiados na fronteira, enquanto Estados de Trincheira bombardeiam horários de troca de turno para sobrecarregar Hospitais e drenar Engenheiros.
