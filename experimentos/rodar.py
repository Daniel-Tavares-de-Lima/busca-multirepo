# Experimentos: compara busca ingênua e KMP só por número de comparações.
#
# Uso (da raiz do projeto, com os 3 repositórios já cadastrados nos commits de corpus.json):
#     python experimentos/rodar.py [--home PASTA]
# Gera CSVs e corpus.json em experimentos/resultados/.
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from busca import arquivos  # noqa: E402
from busca.algoritmos import ALGORITMOS, Contador  # noqa: E402
from busca.repositorios import Cadastro, home_padrao  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "resultados"
FRACOES_N = [0.02, 0.05, 0.10, 0.25, 0.50, 1.00]

BASE_FREQUENTE = "@pytest.mark.parametrize"
FAMILIAS_M = {
    "frequente": [BASE_FREQUENTE[:m] for m in (1, 2, 4, 8, 16, 24)],
    "ausente": [BASE_FREQUENTE[: m - 1] + "\u00fe" for m in (1, 2, 4, 8, 16, 24)],
    "raro": ["TODO", "Traceback", "Content-Type", "ResourceWarning", "NotImplementedError"],
    "repetitivo": [" " * 4, " " * 8, " " * 16, "=" * 20, "-" * 40],
}
PADROES_N = {
    "frequente": "def test_",
    "raro": "Traceback",
    "ausente": "qzxjvkwyp",
    "repetitivo": " " * 8,
}


def carregar(home):
    cad = Cadastro(home)
    esperado = {c["id"]: c for c in json.loads((Path(__file__).parent / "corpus.json").read_text())}
    cadastrados = {r["id"]: r for r in cad.listar()}
    for rid, c in esperado.items():
        r = cadastrados.get(rid)
        if r is None or r["commit"] != c["commit"]:
            sys.exit(f"{rid} não está cadastrado no commit {c['commit']}. Veja o README.")
    lidos, ignorados = [], {}
    for rid in esperado:
        ignorados[rid] = 0
        for a in arquivos.listar_arquivos(rid, str(cad.pasta_de(cadastrados[rid]))):
            if a.texto is None:
                ignorados[rid] += 1
            else:
                lidos.append(a)
    return esperado, lidos, ignorados


def ordem_estavel(arqs):
    return sorted(arqs, key=lambda a: hashlib.sha1(f"{a.repo}:{a.caminho}".encode()).hexdigest())


def referencia(padrao, texto):
    # Oráculo só para conferir os resultados; não faz parte da ferramenta.
    achados, i = [], texto.find(padrao)
    while i != -1:
        achados.append(i)
        i = texto.find(padrao, i + 1)
    return achados


def medir(padrao, textos):
    por_alg = {}
    for nome, (preparar, buscar) in ALGORITMOS.items():
        cont = Contador()
        prep = preparar(padrao, cont)
        por_alg[nome] = ([buscar(padrao, t, prep, cont) for t in textos], cont)
    iguais = por_alg["naive"][0] == por_alg["kmp"][0]
    oraculo = por_alg["kmp"][0] == [referencia(padrao, t) for t in textos]
    z = sum(len(p) for p in por_alg["kmp"][0])
    n, k = por_alg["naive"][1], por_alg["kmp"][1]
    return {
        "N": sum(len(t) for t in textos),
        "k": len(textos),
        "m": len(padrao),
        "z": z,
        "prep_naive": n.prep,
        "busca_naive": n.busca,
        "prep_kmp": k.prep,
        "busca_kmp": k.busca,
        "total_naive": n.total,
        "total_kmp": k.total,
        "mesmo_conjunto": iguais,
        "confere_referencia": oraculo,
    }


CAMPOS = ["serie", "familia", "padrao", "N", "k", "m", "z", "prep_naive", "busca_naive",
          "prep_kmp", "busca_kmp", "total_naive", "total_kmp", "mesmo_conjunto", "confere_referencia"]


def gravar(nome, linhas):
    with open(SAIDA / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)


def linha(serie, familia, padrao, textos):
    r = medir(padrao, textos)
    print(f"{serie:7} {familia:10} m={r['m']:<3} N={r['N']:<8} z={r['z']:<7} "
          f"naive={r['total_naive']:<9} kmp={r['total_kmp']:<9} ok={r['mesmo_conjunto'] and r['confere_referencia']}",
          flush=True)
    return {"serie": serie, "familia": familia, "padrao": json.dumps(padrao, ensure_ascii=True), **r}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=None)
    args = ap.parse_args()
    SAIDA.mkdir(exist_ok=True)
    corpus, lidos, ignorados = carregar(args.home or home_padrao())
    ordenados = ordem_estavel(lidos)
    todos = [a.texto for a in ordenados]

    info = {
        "repositorios": [
            {**c, "arquivos_pesquisados": sum(1 for a in lidos if a.repo == rid),
             "arquivos_ignorados": ignorados[rid],
             "caracteres": sum(len(a.texto) for a in lidos if a.repo == rid)}
            for rid, c in corpus.items()
        ],
        "total_arquivos": len(lidos),
        "total_caracteres": sum(len(t) for t in todos),
    }
    (SAIDA / "corpus.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")

    linhas_m = [linha("m", fam, p, todos) for fam, ps in FAMILIAS_M.items() for p in ps]
    gravar("serie_m.csv", linhas_m)

    linhas_n = []
    for frac in FRACOES_N:
        sub = todos[: max(1, round(len(todos) * frac))]
        for fam, p in PADROES_N.items():
            linhas_n.append(linha("N", fam, p, sub))
    gravar("serie_N.csv", linhas_n)

    linhas_r = []
    combos = {"flask": ["pallets/flask"], "requests": ["psf/requests"], "click": ["pallets/click"],
              "flask+requests": ["pallets/flask", "psf/requests"], "todos": list(corpus)}
    for nome, ids in combos.items():
        sub = [a.texto for a in ordenados if a.repo in ids]
        for fam, p in PADROES_N.items():
            r = linha("repos:" + nome, fam, p, sub)
            linhas_r.append(r)
    gravar("serie_repos.csv", linhas_r)

    tudo = linhas_m + linhas_n + linhas_r
    ruins = [l for l in tudo if not (l["mesmo_conjunto"] and l["confere_referencia"])]
    resumo = f"{len(tudo)} configurações; divergências: {len(ruins)}\n"
    (SAIDA / "verificacao.txt").write_text(resumo, encoding="utf-8")
    print(resumo, end="")
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()