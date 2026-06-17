"""
SeatSmart AI - Agentes inteligentes.

Sistema baseado em agentes para organizar alunos em sala de aula.
Cada agente tem uma funcao especifica:

- AgenteAvaliador  : analisa as caracteristicas dos alunos e pontua uma
                     configuracao da sala (criterios pedagogicos/fisicos +
                     compatibilidade entre colegas).
- AgenteRestricoes : verifica regras OBRIGATORIAS (hard constraints), como
                     cadeirante em assento acessivel e aluno com baixa visao
                     na frente. Violacoes geram forte penalizacao.
- AgenteOtimizador : usa a heuristica Hill Climbing para melhorar a
                     distribuicao dos alunos, trocando alunos de lugar.
- AgenteExplicador : gera a justificativa de cada posicao escolhida.

A sala e representada como uma grade (linhas x colunas).
A linha 0 e a fileira da FRENTE (mais perto do quadro).

Todos os agentes registram seus calculos em um "log" (trace) que e devolvido
ao front-end, permitindo acompanhar as decisoes passo a passo.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Optional


# --------------------------------------------------------------------------- #
# Modelo de dados
# --------------------------------------------------------------------------- #
@dataclass
class Aluno:
    """Representa um aluno e suas caracteristicas de entrada."""
    id: int
    nome: str
    altura: int                 # 1 (baixo) a 10 (alto)
    visao: int                  # 1 (enxerga bem) a 10 (muita dificuldade)
    cadeirante: bool            # precisa de assento acessivel (corredor)
    autista: bool               # prefere ambiente mais calmo (cantos/laterais)
    preferencia: str            # "indiferente" | "frente" | "meio" | "fundo"
    amigos: list[str] = field(default_factory=list)     # senta perto de
    conflitos: list[str] = field(default_factory=list)  # separar de

    @staticmethod
    def from_dict(i: int, d: dict) -> "Aluno":
        pref = str(d.get("preferencia", "indiferente")).lower()
        if pref not in ("indiferente", "frente", "meio", "fundo"):
            pref = "indiferente"
        return Aluno(
            id=i,
            nome=str(d.get("nome", f"Aluno {i + 1}")).strip() or f"Aluno {i + 1}",
            altura=_clamp(int(d.get("altura", 5)), 1, 10),
            visao=_clamp(int(d.get("visao", 5)), 1, 10),
            cadeirante=bool(d.get("cadeirante", False)),
            autista=bool(d.get("autista", False)),
            preferencia=pref,
            amigos=[str(x) for x in d.get("amigos", [])],
            conflitos=[str(x) for x in d.get("conflitos", [])],
        )


@dataclass
class Sala:
    """Grade de assentos. linhas x colunas. Linha 0 = frente (quadro)."""
    linhas: int
    colunas: int

    @property
    def total_assentos(self) -> int:
        return self.linhas * self.colunas


def _clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, v))


def dimensionar_sala(qtd_alunos: int) -> Sala:
    """Define uma grade proxima de um quadrado que comporte todos os alunos."""
    qtd_alunos = max(qtd_alunos, 1)
    colunas = max(2, math.ceil(math.sqrt(qtd_alunos)))
    linhas = math.ceil(qtd_alunos / colunas)
    return Sala(linhas=linhas, colunas=colunas)


def altura_em_metros(valor: int) -> str:
    """Converte a altura (1 a 10) para metros aproximados.

    Ancoras definidas: 1 -> 1,45 m e 5 -> 1,75 m (passo de 7,5 cm por ponto).
    """
    mm = 1450 + (_clamp(valor, 1, 10) - 1) * 75   # altura em milimetros
    cm = (mm + 5) // 10                            # arredonda para cm (half-up)
    return f"{cm / 100:.2f}".replace(".", ",") + " m"


def _metade_frente(sala: Sala) -> int:
    """Ultima linha ainda considerada 'frente' (metade dianteira da sala)."""
    return max(0, (sala.linhas - 1) // 2)


def _zona(linha: int, sala: Sala) -> str:
    """Classifica a linha em frente / meio / fundo (para preferencia)."""
    if sala.linhas <= 1:
        return "frente"
    terco = sala.linhas / 3.0
    if linha < terco:
        return "frente"
    if linha < 2 * terco:
        return "meio"
    return "fundo"


def _vizinhos(assento: int, sala: Sala) -> list[int]:
    """Assentos vizinhos (cima/baixo/esquerda/direita)."""
    linha, coluna = divmod(assento, sala.colunas)
    res = []
    if linha > 0:
        res.append((linha - 1) * sala.colunas + coluna)
    if linha < sala.linhas - 1:
        res.append((linha + 1) * sala.colunas + coluna)
    if coluna > 0:
        res.append(assento - 1)
    if coluna < sala.colunas - 1:
        res.append(assento + 1)
    return res


# --------------------------------------------------------------------------- #
# Agente de Restricoes (regras obrigatorias) (reativo simples)
# --------------------------------------------------------------------------- #
class AgenteRestricoes:
    """Verifica regras obrigatorias. Cada violacao gera forte penalizacao."""

    PENALIDADE = 1000  # peso alto para tornar a violacao "proibida" na pratica
    VISAO_CRITICA = 8  # a partir desse valor o aluno PRECISA ficar na frente

    def violacoes(self, aluno: Aluno, linha: int, coluna: int, sala: Sala) -> list[str]:
        problemas: list[str] = []

        # Regra 1: cadeirante deve ficar no corredor (coluna da ponta) para acesso.
        if aluno.cadeirante and coluna not in (0, sala.colunas - 1):
            problemas.append("cadeirante fora de assento acessivel (corredor)")

        # Regra 2: aluno com dificuldade visual critica deve ficar na frente.
        if aluno.visao >= self.VISAO_CRITICA and linha > _metade_frente(sala):
            problemas.append("aluno com baixa visao longe do quadro")

        return problemas

    def penalidade(self, aluno: Aluno, linha: int, coluna: int, sala: Sala) -> float:
        return self.PENALIDADE * len(self.violacoes(aluno, linha, coluna, sala))


# --------------------------------------------------------------------------- #
# Agente Avaliador (pontuacao por criterios) ( baseado em utilidade)
# --------------------------------------------------------------------------- #
class AgenteAvaliador:
    """
    Pontua o quanto cada aluno esta bem posicionado.
    Quanto maior a pontuacao, melhor a configuracao.
    """

    PESO_VISAO = 12        # recompensa visao alta perto da frente
    PESO_ALTURA = 10       # recompensa aluno alto perto do fundo
    PESO_CADEIRANTE = 8    # recompensa cadeirante no corredor e na frente
    PESO_AUTISTA = 8       # recompensa autista em canto/lateral (calmo)
    PESO_PREFERENCIA = 6   # recompensa atender a preferencia de zona
    PESO_AMIZADE = 5       # bonus por amigo ao lado
    PESO_CONFLITO = 9      # penalidade por conflito ao lado

    def __init__(self, restricoes: Optional[AgenteRestricoes] = None):
        self.restricoes = restricoes or AgenteRestricoes()

    def componentes_individuais(self, aluno: Aluno, linha: int, coluna: int,
                                sala: Sala) -> dict:
        """Pontos que dependem APENAS da posicao do aluno (sem vizinhos)."""
        frente = 1.0 if sala.linhas == 1 else 1 - (linha / (sala.linhas - 1))
        fundo = 1.0 - frente
        na_ponta = coluna in (0, sala.colunas - 1)
        no_canto = na_ponta and linha in (0, sala.linhas - 1)

        comp = {
            "visao": self.PESO_VISAO * (aluno.visao / 10.0) * frente,
            "altura": self.PESO_ALTURA * (aluno.altura / 10.0) * fundo,
            "cadeirante": 0.0,
            "autista": 0.0,
            "preferencia": 0.0,
        }

        if aluno.cadeirante:
            comp["cadeirante"] = (self.PESO_CADEIRANTE if na_ponta else 0.0) \
                + self.PESO_CADEIRANTE * 0.5 * frente

        if aluno.autista:
            if no_canto:
                comp["autista"] = self.PESO_AUTISTA
            elif na_ponta:
                comp["autista"] = self.PESO_AUTISTA * 0.6

        if aluno.preferencia != "indiferente":
            comp["preferencia"] = self.PESO_PREFERENCIA \
                if _zona(linha, sala) == aluno.preferencia else 0.0

        comp["penalidade"] = -self.restricoes.penalidade(aluno, linha, coluna, sala)
        return comp

    def relacionamento_aluno(self, mapa: list[Optional[Aluno]], assento: int,
                             sala: Sala) -> float:
        """Pontos de compatibilidade do aluno com seus vizinhos."""
        aluno = mapa[assento]
        if aluno is None:
            return 0.0
        total = 0.0
        for v in _vizinhos(assento, sala):
            vizinho = mapa[v]
            if vizinho is None:
                continue
            if vizinho.nome in aluno.amigos:
                total += self.PESO_AMIZADE
            if vizinho.nome in aluno.conflitos:
                total -= self.PESO_CONFLITO
        return total

    def pontuar_aluno(self, mapa, assento: int, sala: Sala) -> float:
        aluno = mapa[assento]
        if aluno is None:
            return 0.0
        linha, coluna = divmod(assento, sala.colunas)
        comp = self.componentes_individuais(aluno, linha, coluna, sala)
        return sum(comp.values()) + self.relacionamento_aluno(mapa, assento, sala)

    def pontuar_configuracao(self, mapa: list[Optional[Aluno]], sala: Sala) -> float:
        total = 0.0
        for assento, aluno in enumerate(mapa):
            if aluno is None:
                continue
            linha, coluna = divmod(assento, sala.colunas)
            total += sum(self.componentes_individuais(aluno, linha, coluna, sala).values())
        # Relacionamento: soma de pares adjacentes (cada par contado uma vez).
        for assento, aluno in enumerate(mapa):
            if aluno is None:
                continue
            for v in _vizinhos(assento, sala):
                if v <= assento:
                    continue
                vizinho = mapa[v]
                if vizinho is None:
                    continue
                if vizinho.nome in aluno.amigos or aluno.nome in vizinho.amigos:
                    total += self.PESO_AMIZADE
                if vizinho.nome in aluno.conflitos or aluno.nome in vizinho.conflitos:
                    total -= self.PESO_CONFLITO
        return total


# --------------------------------------------------------------------------- #
# Agente Otimizador (Hill Climbing) (baseado em objetivos + utilidade)
# --------------------------------------------------------------------------- #
class AgenteOtimizador:
    """
    Heuristica Hill Climbing.

    Inicia com uma organizacao inicial e faz pequenas alteracoes (trocar dois
    alunos de lugar). A troca so e mantida se melhorar a pontuacao geral.
    Usa reinicios aleatorios (random restart) para escapar de otimos locais.

    Registra um log com a trajetoria das trocas do melhor reinicio.
    """

    def __init__(self, avaliador: AgenteAvaliador, *, reinicios: int = 12,
                 max_iteracoes: int = 500, semente: Optional[int] = None):
        self.avaliador = avaliador
        self.reinicios = reinicios
        self.max_iteracoes = max_iteracoes
        self.rng = random.Random(semente)

    def organizar(self, alunos: list[Aluno], sala: Sala):
        melhor_mapa: list[Optional[Aluno]] = []
        melhor_pont = -math.inf
        melhor_traj: list[dict] = []
        resumo_reinicios: list[dict] = []

        for r in range(self.reinicios):
            mapa = self._estado_inicial(alunos, sala)
            inicial = self.avaliador.pontuar_configuracao(mapa, sala)
            mapa, pont, traj = self._subir_a_colina(mapa, sala)
            resumo_reinicios.append({
                "reinicio": r + 1,
                "inicial": round(inicial, 2),
                "final": round(pont, 2),
                "trocas": len(traj),
            })
            if pont > melhor_pont:
                melhor_pont = pont
                melhor_mapa = mapa
                melhor_traj = traj

        log = {
            "reinicios_total": self.reinicios,
            "resumo_reinicios": resumo_reinicios,
            "melhor_pontuacao": round(melhor_pont, 2),
            "trajetoria": melhor_traj,
        }
        return melhor_mapa, melhor_pont, log

    def _estado_inicial(self, alunos: list[Aluno], sala: Sala) -> list[Optional[Aluno]]:
        mapa: list[Optional[Aluno]] = list(alunos) + [None] * (sala.total_assentos - len(alunos))
        self.rng.shuffle(mapa)
        return mapa

    def _subir_a_colina(self, mapa: list[Optional[Aluno]], sala: Sala):
        atual = self.avaliador.pontuar_configuracao(mapa, sala)
        trajetoria: list[dict] = []

        for it in range(self.max_iteracoes):
            melhor_troca = None
            melhor_pont = atual
            n = len(mapa)

            # Procura a melhor troca de dois assentos (vizinhanca do estado).
            for a in range(n):
                for b in range(a + 1, n):
                    if mapa[a] is None and mapa[b] is None:
                        continue
                    mapa[a], mapa[b] = mapa[b], mapa[a]
                    p = self.avaliador.pontuar_configuracao(mapa, sala)
                    mapa[a], mapa[b] = mapa[b], mapa[a]  # desfaz
                    if p > melhor_pont:
                        melhor_pont = p
                        melhor_troca = (a, b)

            if melhor_troca is None:
                break  # otimo local: nenhuma troca melhora

            a, b = melhor_troca
            na = mapa[a].nome if mapa[a] else "(vazio)"
            nb = mapa[b].nome if mapa[b] else "(vazio)"
            mapa[a], mapa[b] = mapa[b], mapa[a]
            trajetoria.append({
                "iteracao": it + 1,
                "troca": f"{na} <-> {nb}",
                "ganho": round(melhor_pont - atual, 2),
                "pontuacao": round(melhor_pont, 2),
            })
            atual = melhor_pont

        return mapa, atual, trajetoria


# --------------------------------------------------------------------------- #
# Agente Explicador (Reativo simples)
# --------------------------------------------------------------------------- #
class AgenteExplicador:
    """Gera a justificativa (em "linguagem natural") de cada posicao escolhida."""

    def __init__(self, restricoes: Optional[AgenteRestricoes] = None):
        self.restricoes = restricoes or AgenteRestricoes()

    def explicar(self, mapa, assento: int, sala: Sala) -> list[str]:
        aluno = mapa[assento]
        linha, coluna = divmod(assento, sala.colunas)
        motivos: list[str] = []
        na_ponta = coluna in (0, sala.colunas - 1)
        frente = linha <= _metade_frente(sala)

        if aluno.visao >= 6:
            motivos.append(
                f"dificuldade de visao alta ({aluno.visao}/10): posicionado "
                + ("na frente, perto do quadro" if frente else "o mais a frente possivel")
            )
        if aluno.altura >= 7:
            motivos.append(
                f"aluno alto ({aluno.altura}/10, ~{altura_em_metros(aluno.altura)}): "
                "posicionado mais ao fundo para nao atrapalhar a visao dos colegas"
            )
        if aluno.cadeirante:
            motivos.append(
                "cadeirante: posicionado no corredor (assento acessivel)"
                if na_ponta else "cadeirante: precisa de assento de corredor"
            )
        if aluno.autista:
            motivos.append(
                "autista: posicionado em canto/lateral, ambiente mais calmo"
                if na_ponta else "autista: prefere canto/lateral"
            )
        if aluno.preferencia != "indiferente":
            ok = _zona(linha, sala) == aluno.preferencia
            motivos.append(
                f"preferencia '{aluno.preferencia}': {'atendida' if ok else 'nao atendida'} "
                f"(ficou na zona '{_zona(linha, sala)}')"
            )

        # Compatibilidade com vizinhos.
        for v in _vizinhos(assento, sala):
            vizinho = mapa[v]
            if vizinho is None:
                continue
            if vizinho.nome in aluno.amigos:
                motivos.append(f"sentado ao lado do colega compativel: {vizinho.nome}")
            if vizinho.nome in aluno.conflitos:
                motivos.append(f"ATENCAO - ao lado de colega em conflito: {vizinho.nome}")

        for v in self.restricoes.violacoes(aluno, linha, coluna, sala):
            motivos.append(f"ATENCAO - regra nao atendida: {v}")

        if not motivos:
            motivos.append("sem restricoes especificas; posicao livre")
        return motivos


# --------------------------------------------------------------------------- #
# Orquestrador (coordena os agentes)
# --------------------------------------------------------------------------- #
@dataclass
class Resultado:
    sala: Sala
    grade: list[list[Optional[dict]]]
    pontuacao: float
    explicacoes: list[dict]
    log: dict


class SeatSmart:
    """Coordena os quatro agentes para produzir o mapa final da sala."""

    def __init__(self, semente: Optional[int] = 42):
        self.restricoes = AgenteRestricoes()
        self.avaliador = AgenteAvaliador(self.restricoes)
        self.otimizador = AgenteOtimizador(self.avaliador, semente=semente)
        self.explicador = AgenteExplicador(self.restricoes)

    def organizar(self, alunos_dict: list[dict],
                  linhas: Optional[int] = None,
                  colunas: Optional[int] = None) -> Resultado:
        alunos = [Aluno.from_dict(i, d) for i, d in enumerate(alunos_dict)]

        # Tamanho da sala: manual (se linhas e colunas vierem) ou automatico.
        if linhas and colunas:
            sala = Sala(linhas=int(linhas), colunas=int(colunas))
            if sala.total_assentos < len(alunos):
                raise ValueError(
                    f"Sala {sala.linhas}x{sala.colunas} tem {sala.total_assentos} "
                    f"lugares, mas ha {len(alunos)} alunos. Aumente a sala."
                )
        else:
            sala = dimensionar_sala(len(alunos))

        mapa, pontuacao, log_otim = self.otimizador.organizar(alunos, sala)

        grade: list[list[Optional[dict]]] = [
            [None for _ in range(sala.colunas)] for _ in range(sala.linhas)
        ]
        explicacoes: list[dict] = []
        detalhamento: list[dict] = []  # log do agente avaliador (calculo por aluno)
        violacoes_finais: list[dict] = []

        for assento, aluno in enumerate(mapa):
            if aluno is None:
                continue
            linha, coluna = divmod(assento, sala.colunas)
            grade[linha][coluna] = {
                "nome": aluno.nome,
                "altura": aluno.altura,
                "visao": aluno.visao,
                "cadeirante": aluno.cadeirante,
                "autista": aluno.autista,
                "preferencia": aluno.preferencia,
            }
            explicacoes.append({
                "nome": aluno.nome,
                "linha": linha + 1,
                "coluna": coluna + 1,
                "motivos": self.explicador.explicar(mapa, assento, sala),
            })

            comp = self.avaliador.componentes_individuais(aluno, linha, coluna, sala)
            rel = self.avaliador.relacionamento_aluno(mapa, assento, sala)
            comp_arred = {k: round(v, 2) for k, v in comp.items()}
            comp_arred["relacionamento"] = round(rel, 2)
            detalhamento.append({
                "nome": aluno.nome,
                "posicao": f"fileira {linha + 1}, coluna {coluna + 1}",
                "componentes": comp_arred,
                "total": round(sum(comp.values()) + rel, 2),
            })

            v = self.restricoes.violacoes(aluno, linha, coluna, sala)
            if v:
                violacoes_finais.append({"nome": aluno.nome, "violacoes": v})

        log = {
            "otimizador": log_otim,
            "avaliador": detalhamento,
            "restricoes": violacoes_finais,
        }

        return Resultado(sala=sala, grade=grade, pontuacao=round(pontuacao, 2),
                         explicacoes=explicacoes, log=log)
