# Busca ingênua e KMP. Cada um tem preparar() e buscar(); toda comparação
# entre caracteres soma em cont.prep ou cont.busca.


class Contador:
    __slots__ = ("prep", "busca")

    def __init__(self):
        self.prep = 0
        self.busca = 0

    @property
    def total(self):
        return self.prep + self.busca


def checar_padrao(padrao):
    if not padrao:
        raise ValueError("padrão vazio")


def ingenuo_preparar(padrao, cont):
    checar_padrao(padrao)
    return None


def ingenuo_buscar(padrao, texto, prep, cont):
    m = len(padrao)
    n = len(texto)
    achados = []
    comparacoes = 0
    for inicio in range(n - m + 1):
        j = 0
        while j < m:
            comparacoes += 1
            if texto[inicio + j] != padrao[j]:
                break
            j += 1
        if j == m:
            achados.append(inicio)
    cont.busca += comparacoes
    return achados


def kmp_preparar(padrao, cont):
    # tabela de prefixos
    checar_padrao(padrao)
    m = len(padrao)
    pi = [0] * m
    comparacoes = 0
    k = 0
    for i in range(1, m):
        while True:
            comparacoes += 1
            if padrao[k] == padrao[i]:
                k += 1
                break
            if k == 0:
                break
            # falhou: recua para a borda anterior
            k = pi[k - 1]
        pi[i] = k
    cont.prep += comparacoes
    return pi


def kmp_buscar(padrao, texto, pi, cont):
    m = len(padrao)
    achados = []
    comparacoes = 0
    k = 0
    for i, c in enumerate(texto):
        while True:
            comparacoes += 1
            if padrao[k] == c:
                k += 1
                break
            if k == 0:
                break
            # falhou: o padrão recua, o texto não
            k = pi[k - 1]
        if k == m:
            achados.append(i - m + 1)
            # recua pela borda para pegar ocorrências sobrepostas
            k = pi[k - 1]
    cont.busca += comparacoes
    return achados


ALGORITMOS = {
    "naive": (ingenuo_preparar, ingenuo_buscar),
    "kmp": (kmp_preparar, kmp_buscar),
}