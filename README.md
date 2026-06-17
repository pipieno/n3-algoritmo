# SeatSmart AI — Organização Inteligente de Alunos em Sala

Sistema baseado em **agentes inteligentes** que sugere a melhor posição de cada
aluno na sala de aula, considerando critérios físicos, pedagógicos e
comportamentais. A otimização usa a heurística **Hill Climbing**.

> Ferramenta de **apoio** à decisão do professor/coordenador — não substitui o
> julgamento humano, apenas oferece uma sugestão otimizada e justificada.

## Critérios considerados

| Critério | Entrada | Regra aplicada |
|----------|---------|----------------|
| Dificuldade de visão | 1 a 10 | Quanto maior, mais perto do quadro (frente) |
| Altura | 1 a 10 | Quanto maior, mais para o fundo (não atrapalha colegas) |
| Cadeirante | sim/não | Assento de corredor (acessível) |
| Autista | sim/não | Canto/lateral, ambiente mais calmo |
| Preferência de assento | frente/meio/fundo | Tenta colocar o aluno na zona desejada |
| Compatibilidade | amigos / conflitos | Aproxima amigos e separa conflitos (vizinhança) |

## Log dos agentes

Ao organizar, a interface mostra um **log dos cálculos**:

- **Otimizador**: tabela de reinícios do Hill Climbing (pontuação inicial →
  final) e a **trajetória** do melhor reinício — cada troca de alunos e o ganho
  obtido até chegar ao ótimo local.
- **Avaliador**: pontuação detalhada por critério de cada aluno (visão, altura,
  cadeirante, autista, preferência, relacionamento, penalidade e total).
- **Restrições**: lista de violações de regras obrigatórias (ou confirmação de
  que todas foram atendidas).

## Arquitetura de agentes

- **Agente Avaliador** (`AgenteAvaliador`): pontua uma configuração da sala de
  acordo com os critérios acima.
- **Agente de Restrições** (`AgenteRestricoes`): valida regras **obrigatórias**
  (cadeirante no corredor; baixa visão na frente). Violações são fortemente
  penalizadas.
- **Agente Otimizador** (`AgenteOtimizador`): aplica **Hill Climbing** com
  reinícios aleatórios — parte de uma configuração inicial e troca alunos de
  lugar enquanto a pontuação melhorar.
- **Agente Explicador** (`AgenteExplicador`): gera a justificativa em linguagem
  natural de cada posição.

## Como executar

Requer apenas **Python 3.10+** (nenhuma dependência externa).

```bash
python3 script.py
```

Depois abra <http://localhost:8000> no navegador.

Para usar outra porta: `PORT=9000 python3 script.py`.

## Como usar

1. Cadastre cada aluno (nome, altura, visão, cadeirante, autista, preferência e
   compatibilidade) — ou clique em **Carregar exemplo**.
2. (Opcional) Marque **Definir tamanho manualmente** para fixar fileiras e
   colunas. Sem isso, a sala é dimensionada automaticamente. Lugares que
   sobrarem aparecem como **"vazio"**; se a sala for menor que a turma, o
   sistema avisa.
3. Clique em **Organizar sala**.
3. Veja o **mapa da sala** e as **justificativas** geradas pelo agente explicador.

## Estrutura do projeto

```
script.py              # servidor HTTP + API (biblioteca padrão)
seatsmart/
  agents.py            # os 4 agentes + Hill Climbing + orquestrador
  exemplos.py          # alunos de exemplo (um por critério)
static/
  index.html           # interface
  style.css            # estilos
  app.js               # lógica do front-end
```

## API

- `GET /api/exemplo` → lista de alunos de exemplo.
- `POST /api/organizar` → recebe `{"alunos": [...]}`, devolve o mapa da sala,
  a pontuação e as justificativas.
