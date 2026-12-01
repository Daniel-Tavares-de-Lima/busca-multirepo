# Aplica o algoritmo a vários arquivos e soma os totais.
from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, field
from typing import List

from .algoritmos import ALGORITMOS, Contador


@dataclass
class Ocorrencia:
    repo: str
    caminho: str
    linha: int
    coluna: int
    conteudo: str


@dataclass
class Resultado:
    por_arquivo: dict = field(default_factory=dict)
    por_repo: dict = field(default_factory=dict)
    pesquisados: int = 0
    ignorados: Counter = field(default_factory=Counter)
    chars: int = 0
    cont: Contador = field(default_factory=Contador)
    ocorrencias: List[Ocorrencia] = field(default_factory=list)

    @property
    def total(self):
        return sum(self.por_repo.values())

    @property
    def total_ignorados(self):
        return sum(self.ignorados.values())


def validar_padrao(padrao):
    if not padrao:
        raise ValueError("padrão vazio")
    if "\n" in padrao or "\r" in padrao:
        raise ValueError("o padrão não pode conter quebra de linha")


def inicios_de_linha(texto):
    inicios = [0]
    for i, c in enumerate(texto):
        if c == "\n":
            inicios.append(i + 1)
    return inicios


def localizar(texto, inicios, pos):
    # posição (base 0) -> linha, coluna e conteúdo da linha (base 1)
    idx = bisect_right(inicios, pos) - 1
    ini = inicios[idx]
    fim = inicios[idx + 1] - 1 if idx + 1 < len(inicios) else len(texto)
    linha = texto[ini:fim]
    if linha.endswith("\r"):
        linha = linha[:-1]
    return idx + 1, pos - ini + 1, linha


def pesquisar(padrao, algoritmo, arquivos, repos=(), ao_achar=None):
    # arquivos: itens com repo, caminho, texto e motivo (motivo só se foi ignorado)
    validar_padrao(padrao)
    preparar, buscar = ALGORITMOS[algoritmo]
    res = Resultado()
    for r in repos:
        res.por_repo[r] = 0
    prep = preparar(padrao, res.cont)
    for arq in arquivos:
        res.por_repo.setdefault(arq.repo, 0)
        if arq.texto is None:
            res.ignorados[arq.motivo] += 1
            continue
        res.pesquisados += 1
        res.chars += len(arq.texto)
        posicoes = buscar(padrao, arq.texto, prep, res.cont)
        if not posicoes:
            continue
        res.por_arquivo[(arq.repo, arq.caminho)] = len(posicoes)
        res.por_repo[arq.repo] += len(posicoes)
        inicios = inicios_de_linha(arq.texto)
        for p in posicoes:
            linha, coluna, conteudo = localizar(arq.texto, inicios, p)
            oc = Ocorrencia(arq.repo, arq.caminho, linha, coluna, conteudo)
            if ao_achar is None:
                res.ocorrencias.append(oc)
            else:
                ao_achar(oc)
    return res