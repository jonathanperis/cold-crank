# 06 — Facções Rivais, Diplomacia Pragmática e Elenco de Unidades

## 1. Filosofia de Rivais: Simetria Tática e Presença Híbrida

Em **Cold Crank**, facções rivais não existem apenas para gerar combate abstrato — cada arquétipo existe para **pressionar um ponto fraco específico** da cidade, da logística de diesel e do pool único de cidadãos.

### Decisões Estruturais Fechadas
1. **Simetria Tática (com Retaguarda Simplificada):**
   - **No campo de batalha e nas bases visíveis no mapa**, unidades e estruturas rivais obedecem às **mesmas regras físicas** do jogador: veículos precisam de diesel (e **gelificam** em nevascas sem aditivo), artilharia e bunkers dependem de **munição física**, trens param se o trilho romper e nevascas cegam rivais sem radar.
   - Isso garante que a **guerra de interdição funciona nos dois sentidos** — você pode cortar o oleoduto de uma base rival, explodir sua fábrica de munição ou travar uma coluna inimiga na nevasca.
   - Para preservar performance em mapas de escala ilimitada, apenas a rotina civil interna (turnos/fome/trajeto individual) das bases da IA é abstraída em taxas de produção e reserva de tropa.
2. **Presença Híbrida no Mapa:**
   - **Nômades Motorizados** operam a partir de **acampamentos móveis / depósitos periféricos rastreáveis** (que mudam de lugar ou podem ser caçados e destruídos).
   - **Estados Industriais de Trincheira** e **Consórcios Ferroviários** mantêm **distritos, oleodutos, trilhos e bases persistentes** no mapa — podendo ser cercados, cortados de suprimento, reduzidos a escombros ou conquistados.

---

## 2. Triângulo de Pressão das Facções sobre a Cidade

```mermaid
flowchart TD
    City["Sua Cidade Industrial<br/>(Diesel + Pool Único + Ruínas)"]
    Nomads["1. Nômades Motorizados<br/>Atacam bordas, limpa-neves,<br/>refugiados e nevascas"] -->|"Testam Radar, Válvulas<br/>e Escolta Logística"| City
    Trench["2. Estados de Trincheira<br/>Bombardeiam caldeiras, estufas,<br/>munição e trocas de turno"] -->|"Testam Hospitais, Químicos<br/>e Fortificação de Ruínas"| City
    Rail["3. Consórcios Ferroviários<br/>Disputam jazidas com trens blindados<br/>e guerra incendiária/fumígena"] -->|"Testam Expansão, Trilhos<br/>e Controle de Terreno"| City
```

---

## 3. Os 3 Arquétipos de Facções Rivais

### Resumo Comparativo
| Dimensão | 1. Nômades Motorizados | 2. Estados Industriais de Trincheira | 3. Consórcios Ferroviários |
| :--- | :--- | :--- | :--- |
| **Fantasia** | Comboios saqueadores de *half-tracks*, caminhões-tanque blindados e arados de gelo | Potências brutalistas de concreto, artilharia pesada e guerra de atrito | Megacorporações extrativistas em trilhos blindados com armas incendiárias |
| **Presença no Mapa** | Acampamentos móveis / depósitos temporários nas bordas e jazidas remotas | Distritos e linhas defensivas persistentes | Corredores ferroviários persistentes ligando jazidas de petróleo e químicos |
| **Alvos Prioritários** | Poços periféricos, limpa-neves, caminhões-tanque, comboios de refugiados, radares | Caldeiras centrais, estufas, fábricas de munição, trocas de turno | Jazidas disputadas, estações de trem, refinarias e corredores de acesso |
| **Clima Preferido** | **Pico de nevasca** (usam visibilidade zero e aditivos roubados) | **Clima aberto ou frio moderado** (melhor observação para artilharia) | **Qualquer clima** (trens com arado limpa-neve + fumaça química artificial) |
| **Fraqueza Sistêmica** | Sem base pesada; sofrem contra radar + patrulhas blindadas e trens armados | Dependentes de cadeias pesadas de munição e combustível na retaguarda | **Dependência total dos trilhos** — sabotar/bombardear a linha isola o trem blindado |

---

### 3.1. Nômades Motorizados Saqueadores
- **Perfil:** Bandos mecanizados sem cidade fixa que vivem de pilhar diesel, aço e suprimentos de assentamentos industriais. Operam frotas leves e médias de alta mobilidade adaptadas à neve.
- **Doutrina de Combate:**
  - Evitam casamatas e linhas de artilharia; sondam pontos cegos fora da cobertura de **Torres de Rádio/Radar**.
  - Preferem atacar durante **nevascas severas**, quando a visibilidade visual cai a zero e seus limpa-neves civis estão sobrecarregados.
  - **Mecânica de Saque Físico:** Caminhões saqueadores acoplam em tanques de reserva, poços periféricos ou comboios interceptados para **drenar diesel / roubar aço** e fugir de volta ao acampamento móvel.
  - Podem interceptar **comboios de refugiados** na fronteira, forçando o jogador a enviar escolta se quiser absorver nova população.
- **Contrajogo:** Expandir cobertura de **Radar**, instalar **Válvulas de Isolamento**, manter pequenos pelotões móveis de *half-tracks*/tanques leves em prontidão, usar **Trens Blindados** em rotas longas e rastrear o acampamento móvel para eliminá-lo.

### 3.2. Estados Industriais de Trincheira
- **Perfil:** Repúblicas e sindicatos militares brutalistas organizados como espelho sombrio da própria cidade do jogador — constroem concreto pesado, casamatas, baterias de artilharia e frotas lentas de blindados.
- **Doutrina de Combate:**
  - Guerra metodológica de atrito: avançam passo a passo sob barragem de artilharia pesada e infantaria de linha.
  - **Aproveitamento de Ruínas:** Quando reduzem um quarteirão seu a escombros, enviam infantaria e engenheiros para **fortificar a ruína** e transformá-la em cabeça de ponte.
  - **Foco em Pontos de Colapso:** Priorizam destruir **Caldeiras Centrais**, **Estufas** (para matar a safra congelada), **Fábricas de Munição** (buscando reação em cadeia explosiva) e áreas habitacionais durante a **troca de turno** para sobrecarregar seus **Hospitais** e drenar **Engenheiros**.
  - Forçam o jogador ao dilema de **Químicos** (fabricar mais munição para contra-bateria vs. diesel aditivado para aguentar a próxima nevasca).
- **Contrajogo:** Descentralizar caldeiras, fortificar ruínas estratégicas primeiro, reconfigurar **Fábricas Duplas** (*retooling*) para tanques pesados/contra-bateria e executar ataques de flanco contra os **oleodutos e depósitos de munição** do próprio Estado rival.

### 3.3. Consórcios Ferroviários (*Barões do Trilho*)
- **Perfil:** Companhias extrativistas militarizadas que não buscam destruir sua cidade por ideologia, mas **monopolizar as jazidas de petróleo e químicos** do mapa através de linhas férreas blindadas.
- **Doutrina de Combate:**
  - Avançam construindo **trilhos blindados** diretamente até jazidas disputadas, trazendo **Trens Blindados** como fortalezas móveis de apoio de fogo e extração.
  - **Guerra Incendiária e Fumígena:** Empregam lança-chamas pesados, projéteis incendiários e granadas de fumaça de óleo — provocando **incêndios químicos artificiais** que bloqueiam a linha de visão de bunkers e blindados, derretem posições defensivas e negam passagem de infantaria.
  - Se você constrói perto de uma jazida que eles reivindicam, emitem ultimato (ou cobram pedágio) antes de enviar o trem de assalto.
- **Contrajogo:** **Guerra de sabotagem ferroviária** — bombardear trilhos à frente e atrás do Trem Blindado para imobilizá-lo, usar artilharia/tanques pesados para quebrar vagões armados e impedir que engenheiros inimigos reparem a linha sob fogo.

---

## 4. Diplomacia Brutal e Pragmática (Sem Virar 4X)

Não existem árvores diplomáticas complexas, votos ou alianças sentimentais. A diplomacia em *Cold Crank* é **curta, seca, operacional e sempre lastreada em entrega física de recursos** (via rádio + comboio ou trem):

| Interação | Principal Alvo | Como Funciona | Risco / Trade-off |
| :--- | :--- | :--- | :--- |
| **Tributo de Sobrevivência** | Nômades Motorizados | Pagar carregamento físico de **Diesel (Comum ou Aditivado)** ou **Aço** para cancelar ou adiar um raid durante uma nevasca severa | Salva sua cidade na crise imediata, mas **fortalece a frota nômade** para o próximo ciclo |
| **Trégua de Inverno / Fronteira** | Estados de Trincheira | Acordo temporário de cessar-fogo em um setor (muitas vezes exigindo ceder uma jazida ou entregar químicos/aço) | Compra tempo para fazer *retooling* das fábricas ou enfrentar outra facção; pode ser quebrado se você demonstrar fraqueza |
| **Pedágio / Troca Ferroviária** | Consórcios Ferroviários | Pagar taxa por passagem ou trocar excedentes físicos (ex.: Aço/Alimento por **Químicos** ou **Petróleo**) via estação de fronteira | Permite cobrir gargalos críticos sem guerra imediata, mas financia a expansão dos trilhos corporativos pelo mapa |

---

## 5. Elenco Base de Unidades (Tripulação, Combustível e Papel)

Todas as unidades do jogador nascem do **pool único de cidadãos** (Quartel / Paiol / Fábrica de Produção Dupla / Estação de Trem) e exigem logística real:

| Unidade | Origem | Tripulação | Combustível & Munição | Papel Tático & Interação com Sistemas |
| :--- | :--- | :--- | :--- | :--- |
| **Milícia de Emergência** | Paiol de Milícia *(instantâneo)* | Operários locais | Sem diesel; munição leve | Defesa desesperada de último segundo; baixa moral, congela rápido e paralisa a fábrica de origem |
| **Esquadrão de Infantaria** | Quartel | `Soldados` | Sem diesel; munição leve | Ocupa bunkers, **usa escombros como cobertura máxima**, segura terreno urbano e captura/fortifica ruínas |
| **Engenheiros de Combate** | Escola Técnica + Quartel | `Engenheiros` | Sem diesel; cargas leves | Reparam oleodutos, trilhos e veículos **sob fogo**; convertem ruínas em bunkers rápido; plantam cargas contra trilhos/dutos rivais |
| **Half-Track Armado** | Fábrica Dupla *(Modo Militar)* | `Motorista` + `Soldados` | Diesel *(Aditivado na nevasca)* + munição | Escolta rápida de comboios/refugiados, caça a Nômades, transporte blindado e aquecido de infantaria |
| **Tanque Médio** | Fábrica Dupla *(Modo Militar)* | `Motorista` + `Soldados` | Diesel *(Aditivado na nevasca)* + munição média | Espinha dorsal móvel: quebra bloqueios, responde a incursões e flanqueia baterias inimigas; disputa Motoristas com limpa-neves |
| **Tanque Pesado / Quebra-Cerco** | Fábrica Dupla *(Tier 2/3, Modo Militar)* | `Motorista` + `Soldados` | Alto consumo de Diesel + munição pesada | Demole casamatas, esmaga ruínas fortificadas e enfrenta Estados de Trincheira frente a frente; lento em neve não limpa |
| **Artilharia Autopropulsada / Bateria** | Fábrica Dupla / Construção Fixa | `Soldados` *(+ `Motorista` se móvel)* | **Altíssimo consumo físico de munição** | Destrói estruturas, faz contra-bateria e corta trilhos à distância; inútil sem cadeia constante de entrega de munição |
| **Trem Blindado** | Estação de Trem *(Tier 3)* | `Motorista` + `Soldados` *(+ `Engenheiro` opc.)* | Alto Diesel; vagões modulares (carga, pessoal, canhão, limpa-neve) | Plataforma estratégica de escala ilimitada: combina logística massiva, transporte seguro de turnos e poder de fogo pesado sobre trilhos |

> **Nota sobre Veículos Civis sob Fogo:** Limpa-Neves, Tratores de Escombros e *Half-Tracks* de Carga/Tanque não são unidades de combate, mas operam no mesmo campo de batalha — precisando de escolta e rotas protegidas para manter a cidade viva durante cercos.

---

## 6. Cadência de Entrada, Mundo Vivo e Herança de Bases

### 6.1. Cadência de Entrada por Fase da Partida
Para não sufocar o jogador cedo demais e manter a escala ilimitada interessante no longo prazo:
- **Tier 1 (Início):** Apenas batedores e raids leves de **Nômades Motorizados** nas bordas (ensinam Radar, Válvulas, Limpa-Neves e Escolta).
- **Tier 2 (Primeira Expansão):** Conforme a exaustão progressiva das jazidas iniciais empurra o jogador para fora do núcleo, surgem os primeiros **Consórcios Ferroviários** (disputando jazidas de petróleo/químicos) e fronteiras dos **Estados Industriais de Trincheira**.
- **Tier 3 (Escala Ilimitada):** Os 3 arquétipos escalam conforme a distância do núcleo e o peso industrial/térmico da metrópole, abrindo frentes renovadas indefinidamente.

### 6.2. Herança Física de Bases Derrotadas (Prêmio à Guerra de Interdição)
- **Destruição Total:** Arrasar uma base rival com artilharia rende **jazidas livres**, **trilhos reparáveis** e grandes volumes de **escombros canibalizáveis** em aço.
- **Captura Intacta por Interdição:** Se o jogador neutraliza a base rival cortando seus oleodutos/combustível ou forçando rendição/congelamento sem arrasar a infraestrutura, pode **ocupar e integrar estruturas intactas** (refinarias, estações de trem, casamatas e trilhos) à sua própria malha.
- **Absorção de Sobreviventes:** População sobrevivente de distritos rivais conquistados pode ser integrada ao seu pool como **Refugiados/Operários**, entrando com **Moral inicialmente baixa** e exigindo imediatamente habitação aquecida e alimentação para se estabilizar (risco logístico imediato em troca de ganho demográfico).

### 6.3. Mundo Vivo (Conflito Rival × Rival)
- Facções rivais também interagem entre si no mapa: **Nômades** atacam comboios ou trilhos desprotegidos de **Consórcios** e retaguardas de **Estados de Trincheira**; Consórcios e Estados disputam jazidas limítrofes.
- Isso permite leitura estratégica do mapa (atacar um Estado enquanto Nômades perturbam sua logística ou explorar o caos de uma nevasca severa).
