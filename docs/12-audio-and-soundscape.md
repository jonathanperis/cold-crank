# 12 — Direção de Áudio e Paisagem Sonora

Em **Cold Crank**, o áudio não é pano de fundo — ele atua como **extensão auditiva do HUD** quando a nevasca derruba a visibilidade óptica para quase zero, além de ancorar o peso físico do dieselpunk brutalista (1920–1950).

---

## 1. Assinatura Sonora Central

- **O Som *Cold Crank*:** Motor diesel pesado lutando para dar partida no frio extremo (*giro metálico lento e pesado → tosse de escape → explosão grave contínua ao pegar*, ou *engasgo seco seguido de silêncio* quando o combustível gelifica).
- **Textura Geral:** Aço rebitado, válvulas hidráulicas, vento uivando em concreto, óleo fervendo/queimando, esteiras esmagando neve compactada e rádio analógico de válvula com estática — **zero sintetizadores futuristas ou eletrônica moderna**.

---

## 2. Trilha Musical Adaptativa (Decisão Fechada)

**Estilo:** **Industrial Melancólico com Metais e Cordas Graves + Percussão Mecânica** (ferro, bigorna abafada, ritmo de pistão dos anos 1920–1950).

| Estado da Partida | Perfil Musical | Comportamento no Mix |
| :--- | :--- | :--- |
| **Frio Moderado / Construção** | Minimalista e espaçoso — drones graves de cordas baixas + pausas longas de silêncio | Deixa a cidade industrial e o vento respirarem em primeiro plano |
| **Frio Intenso / Nevasca Severa** | Pulso mecânico lento e metálico + metais graves sustentados | Aumenta tensão proporcional ao degrau térmico |
| **Combate RTS / Cerco** | Percussão pesada ritmada + ataques de metais graves | Entra com *crossfade* rápido quando unidades engajam ou Alarme Local dispara |
| **Zero Branco (`-60°C+`)** | Sub-graves opressores + melodia esparsa e solitária em corda grave | Contraste dramático com o rugido abafado da tempestade |

---

## 3. Sinais Funcionais e Rádio Analógico (Decisão Fechada)

**Modelo Híbrido Pragmático:** Toda comunicação crítica funciona primeiro por **sinais mecânicos universais** (permitindo validação completa já no *greybox* sem depender de dublagem), complementados por **chamadas curtas de Rádio Analógico 1940s** (com filtro passa-banda + estática) apenas para eventos-chave.

| Evento de Gameplay | Sinal Mecânico (Base Obrigatória) | Chamada Curta de Rádio (Camada Final) |
| :--- | :--- | :--- |
| **Troca de Turno (`2×12h`)** | Apito grave de fábrica/caldeira (2 tons distintos: Dia vs. Noite) | — *(puramente diegético)* |
| **Previsão de Nevasca / Zero Branco** | Sequência curta em código Morse + chiado de barômetro | *"Frente severa em 36 horas — preparar aditivado."* |
| **Gelificação (*Cold Crank*)** | Engasgo metálico + estalo seco de gelo na tubulação | *"Pressão zerada — linha gelificada!"* |
| **Ruptura de Duto / Reserva Baixa** | Válvula apitando sob pressão + clique rítmico da contagem regressiva | *"Tanque local em reserva crítica."* |
| **Detecção no Radar (Nevasca)** | Ping analógico seco de radar (tom mais grave para massa pesada/trem) | *"Contato blindado no radar — setor norte."* |
| **Alarme Local / Ataque ao Distrito** | Sirene industrial rotativa curta (2 ciclos, sem loop irritante) | *"Setor sob fogo — civis em abrigo!"* |
| **Chamado Diplomático Rival** | Estática de rádio + 3 bipes de frequência externa | Transmissão curta filtrada característica da facção |
| **Trem Blindado (Partida / Bloqueio)** | Buzina diesel profunda de dois tons / frenagem metálica brusca | *"Linha férrea interrompida!"* |

---

## 4. Mixagem Dinâmica por Zoom e Escala Ilimitada

Para impedir que uma metrópole com 5.000 cidadãos e 200 prédios estoure canais de áudio ou vire ruído branco caótico, o sistema adota **5 Buses (`Master`, `Ambience`, `SFX`, `UI`, `Music`) com *Ducking*, filtro low-pass em pausa e Agregação por Densidade**:

| Bus / Camada | Prioridade | Estratégia de Escala Ilimitada | Comportamento por Zoom (`45° → 80°`) |
| :--- | :---: | :--- | :--- |
| **1. `Master`** | **Saída Final** | Limiter global e volume mestre do jogador | — |
| **2. `UI` (Alertas & Interface)** | **Máxima** *(aplica ducking suave nos demais)* | Fila anti-spam com *cooldown* por tipo de evento (nunca toca 5 sirenes juntas) | Volume constante em qualquer zoom |
| **3. `SFX` (Combate & Eventos 3D)** | **Alta** | 16 vozes `AudioStreamPlayer3D` com limite de polifonia + distância real; artilharia ganha atraso e eco grave conforme distância | Nítido no Zoom Tático (`45°`); filtrado para impacto grave distante no Zoom Estratégico (`80°`) |
| **4. `Ambience` (Cidade, Motores & Clima)** | **Média** | **Agregação por Distrito/Chunk:** intensidade ajustada pela densidade industrial no raio da câmera | Detalhe de passos, esteiras e válvulas em `45°`; funde em ronco industrial + vento glacial em `80°` |
| **5. `Music` (Trilha Adaptativa)** | **Base** | 4 stems horizontais exatos (`8.000s` / `352.800` amostras, loop circular sem cliques) | Recua automaticamente durante alertas de rádio e explosões |

### Escala Sonora dos 4 Degraus Climáticos
1. **Frio Moderado:** Vento leve entre concreto, estalos raros de metal frio.
2. **Frio Intenso:** Assobio contínuo nas tubulações e chaminés; ruído de neve sendo raspada por limpa-neves.
3. **Nevasca Severa:** Ruído de vento pesado com filtro passa-baixa abafando sons distantes (reforça auditivamente a perda de visibilidade óptica!).
4. **Zero Branco:** Pressão sub-grave constante + estalos agudos de geada; qualquer disparo ou sirene corta o fundo com contraste máximo.

### Comportamento de Áudio na Pausa Tática (`0×`) e Velocidades (`2× / 4×`)
- **Em Pausa Tática (`0×`):** Aplica filtro *low-pass* suave (`750 Hz` pausado / `20.5 kHz` ativo) nos buses `Ambience`, `SFX` e `Music` (sem corte seco abrupto), mantendo apenas vento distante abafado, música ambiente recuada e cliques metálicos nítidos de UI/planejamento — dando confirmação auditiva clara de tempo pausado. Um `AudioEffectLimiter` no bus `Master` (`ceiling = -0.8 dB`, `threshold = -3.0 dB`) impede saturação em salvas simultâneas.
- **Em `2×` e `4×`:** **Nunca** acelerar o *pitch* de efeitos sonoros ou música (evita distorção artificial); apenas ajustar *cooldowns* dos sinais de turno e manter o mix em tempo real estável.

### Nota de Implementação Atual (`$0.00` DSP Pipeline)
- Os `32` arquivos WAV (`44.1 kHz`, `16-bit PCM`, zero *clipping*) — incluindo os `4` stems adaptativos exatos (`8.000s` / `352.800` amostras, loop circular sem cliques) — são atualmente sintetizados de forma determinística via NumPy/DSP (filtros Butterworth e síntese aditiva) em `tools/assets/build_studio_audio.py`, com `AudioEffectLowPassFilter` em pausa (`750 Hz`), *ducking* dinâmico de UI/explosões e mixagem por zoom já ativos no `audio_controller.gd`. A gravação de sessão orgânica de violoncelo/metais ao vivo permanece como tarefa externa pré-lançamento.

---

## 5. Assinatura Auditiva das 3 Facções Rivais
- **Nômades Motorizados:** Motores irregulares/barulhentos de escapamento aberto + buzinas estridentes saindo de dentro do vento da nevasca.
- **Estados Industriais de Trincheira:** Trovão rítmico de artilharia pesada ao longe + apitos militares secos + marcha cadenciada.
- **Consórcios Ferroviários:** Buzina de locomotiva monumental + rugido contínuo de lança-chamas e sibilo de bombas de fumaça química.
