# 02 — Recursos, Cadeias e Construções

## 1. Mecânica Central: Diesel no Frio Extremo

O combustível não é apenas uma barra de energia abstrata — ele é um **fluido físico sensível à temperatura**.

```mermaid
flowchart LR
    Crude["Petróleo Bruto"] --> Ref["Refinaria"]
    Ref --> Common["Diesel Comum<br/>(Barato / Gelifica em nevascas)"]
    Chem["Aditivos Químicos<br/>(Refino especializado)"] --> Blend["Refino / Aditivação"]
    Common --> Blend
    Blend --> Winter["Diesel Aditivado<br/>(Caro / Opera em frio extremo)"]
```

### Gelificação (Parafinização)
- Em condições normais de frio, o **Diesel Comum** mantém caldeiras, motores estacionários e veículos operando a custo menor.
- Durante **nevascas severas / quedas extremas de temperatura**, o diesel comum **gelifica (vira parafina)**, travando motores de veículos e entupindo oleodutos não protegidos.
- Para impedir o colapso da cidade e da frota no frio extremo, o jogador precisa combinar duas respostas:
  1. **Refino de Diesel Aditivado** (priorizando frotas críticas, limpa-neves, tanques de combate e rotas expostas).
  2. **Aquecimento constante da infraestrutura** (oleodutos aquecidos e cobertura térmica por caldeiras de distrito).

---

## 2. Recursos e Matriz Energética (4 Pilares Fechados)

**Decisão fechada — Diesel como energia única:** Não existe rede elétrica separada. Motores estacionários, caldeiras, radares e veículos consomem **Diesel** (ou calor gerado por ele), mantendo a fantasia dieselpunk pura e evitando duplicar infraestrutura de fios e oleodutos.

| Recurso | Papel no Gameplay | Transporte / Fluxo | Observações |
| :--- | :--- | :--- | :--- |
| **Petróleo Bruto** | Matéria-prima de toda a matriz energética | Oleodutos, caminhões-tanque ou trens | Base da expansão territorial |
| **Diesel Comum** | Combustível padrão para energia, aquecimento e frota | Oleodutos e veículos-tanque | Gelifica em frio extremo se não aquecido |
| **Diesel Aditivado** | Combustível premium imune à gelificação severa | Oleodutos e comboios | Vital para limpa-neves, logística crítica e veículos militares na nevasca |
| **Químicos** | **Insumo compartilhado** entre **Aditivos de Inverno** e **Munição** | Entrega física industrial | Gargalo estratégico central: em cerco durante nevasca, o jogador escolhe entre manter motores rodando ou canhões atirando |
| **Aço** | Construção, reparos, *retooling*, veículos e munição | Extração/Fundição ou **canibalização de ruínas** | Permite liquidez emergencial desmontando escombros |
| **Munição** | Sustento de bunkers, artilharia e blindados | **Entrega física obrigatória** até a posição | Fábricas de munição explodem em área se destruídas cheias |
| **Alimentos** | Sustenta fome, moral e **resistência ao frio** | **Estufas Industriais Aquecidas → Refeitório de Distrito** | Estufas exigem calor contínuo; se a caldeira falhar, a safra congela |
| **Mão de Obra (Cidadãos)** | Opera toda estrutura, veículo e unidade militar | Deslocamento físico individual (2×12h) | Pool único de 4 classes (detalhado em [04-citizens-and-workforce.md](04-citizens-and-workforce.md)) |

---

## 3. Categorias de Construções Já Mapeadas

### 3.1. Térmico & Combustível
Responsável por transformar petróleo em calor e movimento, protegendo os distritos contra hipotermia e gelificação.
- **Refinarias:** Convertem petróleo bruto em diesel comum e (via aditivação) diesel aditivado.
- **Caldeiras de Distrito:** Queimam combustível para gerar calor local e sustentar habitações, indústrias e rotas próximas.
- **Oleodutos Aquecidos:** Rede física de transporte contínuo de combustível entre extração, refino e consumo.
- **Tanques de Reserva Locais:** Armazenam combustível junto a distritos e frentes críticas; servem como amortecedor contra cortes de suprimento (mas oferecem risco de incêndio químico se destruídos cheios).
- **Válvulas de Isolamento:** Segmentam a rede de dutos para conter perdas e impedir que uma ruptura drene ou paralise toda a cidade.

### 3.2. Logística & Mobilidade
Na neve profunda, estrada fechada significa distrito morto. A mobilidade é um sistema ativo de manutenção.
- **Garagens de Limpa-Neves:** Obrigatórias para desobstruir vias durante e após nevascas. Sem elas, o tráfego civil, o abastecimento de munição e o reforço blindado atolam.
- **Pátios de Caminhões Meia-Lagarta (*Half-Tracks*):** Frota versátil para transporte de aço, munição, suprimentos e entregas emergenciais de diesel em terreno difícil.
- **Estações e Trilhos de Trem Blindado:** Espinha dorsal de longa distância para escala ilimitada — transportam alto volume de carga/combustível e oferecem resistência contra ataques de fronteira.

### 3.3. Indústria & Sobrevivência
Sustentam a população, produzem a frota pesada e absorvem os custos humanos da guerra e do clima.
- **Blocos Habitacionais Brutalistas:** Abrigo térmico e ponto de origem da rotina diária dos cidadãos.
- **Hospitais:** Atendem simultaneamente **vítimas de hipotermia** e **feridos de guerra**. Nevascas durante ataques criam sobrecarga hospitalar imediata.
- **Fábricas de Produção Dupla:** Linhas industriais pesadas capazes de alternar entre **veículos civis** (tratores de limpeza/construção, limpa-neves, carga) e **blindados militares** (tanques e veículos de combate).

### 3.4. Militar & Fronteira
Protegem a infraestrutura produtiva e estendem controle territorial sob baixa visibilidade.
- **Torres de Rádio / Radar:** Vitais durante nevascas de visibilidade zero para detectar aproximação de comboios, infantaria e artilharia inimiga.
- **Baterias de Artilharia:** Fogo indireto de longo alcance; dependem de entrega física constante de munição e proteção contra contra-bateria.
- **Bunkers:** Posições defensivas fortificadas (construídas ou convertidas a partir de ruínas) que exigem abastecimento físico de munição e guarnição vinda do pool de cidadãos.

---

## 4. Rede de Fluidos, Exaustão de Jazidas e Resiliência

### 4.1. Tubulação Unificada por Segmento (Zero Espaguete)
- **Decisão fechada:** Não existem dois tipos paralelos de tubulação para Diesel Comum e Aditivado. **Qualquer oleoduto transporta Diesel**; cada segmento isolado por **Válvulas de Isolamento** assume o fluido predominante injetado nele (com leitura visual clara por cor/medidor nas válvulas e tanques).
- **Manobra Sazonal:** Em clima ameno, um distrito roda com Diesel Comum barato; quando o boletim de rádio anuncia **Nevasca Severa**, o jogador abre a válvula do reservatório/refinaria de **Diesel Aditivado** para purgar e proteger os segmentos críticos sem reconstruir a malha.

### 4.2. Racionamento Automático em 3 Prioridades
Cada válvula de setor ou consumidor pesado possui **3 níveis de prioridade** configurados uma única vez:
1. **Crítico:** Caldeiras de Distrito, Hospitais, Garagens de Limpa-Neves, Torres de Radar e Pátios de Combate.
2. **Normal:** Estufas, Refinarias, Fábricas de Munição e Fábricas de Produção Dupla.
3. **Baixo:** Indústria secundária de expansão e estoques excedentes.
- Quando a oferta cai abaixo da demanda (ex.: poço destruído), a rede corta automaticamente de *Baixo → Normal → Crítico*, protegendo a sobrevivência básica antes do colapso.

### 4.3. Exaustão Progressiva de Jazidas (Motor da Escala Ilimitada)
- Jazidas de **Petróleo, Minério/Aço e Químicos** não são infinitas a 100% nem secam bruscamente a zero.
- Elas operam em vazão plena por um longo período e depois entram em **exaustão progressiva até um piso residual (~15–20%)**.
- **Consequência de design:** A cidade inicial nunca morre de surpresa por esgotamento súbito, mas crescer e sustentar guerras exige expandir oleodutos, construir **Trens Blindados** e disputar novas jazidas com **Consórcios Ferroviários**.

### 4.4. Falha em Cascata Controlada (Sem "Espiral da Morte")
Um princípio central de *Cold Crank* é transformar falhas de infraestrutura em **problemas táticos jogáveis**:

1. **Ruptura contida:** Quando um oleoduto ou caldeira é destruído em combate, **válvulas de isolamento** impedem que o colapso se propague imediatamente para toda a malha.
2. **Contagem regressiva tática:** **Tanques de reserva locais** mantêm o distrito operando por tempo limitado enquanto exibem claramente a autonomia restante.
3. **Resposta ativa sob fogo:** O jogador ganha uma janela clara para reagir — despachando **caminhões-tanque emergenciais** por rotas abertas por limpa-neves, enviando **engenheiros** para reparar a ruptura ou evacuando/realocando o distrito.

---

## 5. Catálogo Completo e Tópicos Fechados

- [x] **Árvore completa de construções (Tiers 1–3), custos relativos, tripulação e perfis de ruína:** Detalhado em [05-building-tree.md](05-building-tree.md).
- [x] **Mecânica de troca nas Fábricas Duplas:** *Retooling* (~1 turno + pequeno custo de aço, acelerável por Engenheiros) em [05-building-tree.md](05-building-tree.md).
- [x] **Cadeias secundárias e matriz energética:** Diesel como energia única; 4 pilares físicos (Petróleo/Diesel, Aço, Químicos compartilhados e Alimentos via Estufas + Refeitórios).
- [x] **Hierarquia de vias:** Compactada, Concreto, Corredor Aquecido e Trilhos de Trem Blindado em [05-building-tree.md](05-building-tree.md).
