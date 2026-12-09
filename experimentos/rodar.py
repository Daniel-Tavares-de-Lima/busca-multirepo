# Experimentos: compara busca ingênua e KMP só por número de comparações.
#
# Uso (da raiz do projeto, com os 3 repositórios já cadastrados nos commits de corpus.json):
#     python experimentos/rodar.py [--home PASTA]
# Gera CSVs, corpus.json e o gráfico de comparações por N em experimentos/resultados/.
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from busca import ALGORITMOS, Cadastro, Contador, home_padrao, listar_arquivos  # noqa: E402

SAIDA = Path(__file__).resolve().parent / "resultados"
FRACOES_N = [0.02, 0.05, 0.10, 0.25, 0.50, 1.00]

BASE_FREQUENTE = "@pytest.mark.parametrize"
FAMILIAS_M = {
    "frequente": [BASE_FREQUENTE[:m] for m in (1, 2, 4, 8, 16, 24)],
    "ausente": [BASE_FREQUENTE[: m - 1] + "þ" for m in (1, 2, 4, 8, 16, 24)],
    "raro": ["TODO", "Traceback", "Content-Type", "ResourceWarning", "NotImplementedError"],
    "repetitivo": [" " * 4, " " * 8, " " * 16, "=" * 20, "-" * 40],
}
PADROES_N = {
    "frequente": "def test_",
    "raro": "Traceback",
    "ausente": "qzxjvkwyp",
    "repetitivo": " " * 8,
}
CAMPOS = ["serie", "familia", "padrao", "N", "k", "m", "z", "prep_naive", "busca_naive",
          "prep_kmp", "busca_kmp", "total_naive", "total_kmp", "mesmo_conjunto"]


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
        todos = list(listar_arquivos(rid, str(cad.pasta_de(cadastrados[rid]))))
        ignorados[rid] = sum(1 for a in todos if a.texto is None)
        lidos += [a for a in todos if a.texto is not None]
    return esperado, lidos, ignorados


def ordem_estavel(arqs):
    return sorted(arqs, key=lambda a: hashlib.sha1(f"{a.repo}:{a.caminho}".encode()).hexdigest())


def medir(padrao, textos):
    por_alg = {}
    for nome, (preparar, buscar) in ALGORITMOS.items():
        cont = Contador()
        prep = preparar(padrao, cont)
        por_alg[nome] = ([buscar(padrao, t, prep, cont) for t in textos], cont)
    n, k = por_alg["naive"][1], por_alg["kmp"][1]
    return {
        "N": sum(len(t) for t in textos),
        "k": len(textos),
        "m": len(padrao),
        "z": sum(len(p) for p in por_alg["kmp"][0]),
        "prep_naive": n.prep,
        "busca_naive": n.busca,
        "prep_kmp": k.prep,
        "busca_kmp": k.busca,
        "total_naive": n.total,
        "total_kmp": k.total,
        "mesmo_conjunto": por_alg["naive"][0] == por_alg["kmp"][0],
    }


def linha(serie, familia, padrao, textos):
    r = medir(padrao, textos)
    print(f"{serie:2} {familia:10} m={r['m']:<3} N={r['N']:<8} z={r['z']:<7} "
          f"naive={r['total_naive']:<9} kmp={r['total_kmp']:<9} ok={r['mesmo_conjunto']}", flush=True)
    return {"serie": serie, "familia": familia, "padrao": json.dumps(padrao, ensure_ascii=True), **r}


def gravar(nome, linhas):
    with open(SAIDA / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)


def grafico_n(linhas):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib não instalado: gráfico não gerado (pip install -r requirements.txt)")
        return
    fig, eixos = plt.subplots(2, 2, figsize=(9, 5.2), constrained_layout=True)
    for ax, fam in zip(eixos.flat, ["frequente", "raro", "ausente", "repetitivo"]):
        pts = [l for l in linhas if l["familia"] == fam]
        xs = [p["N"] for p in pts]
        ax.plot(xs, [p["total_naive"] for p in pts], "o-", color="#d95f02", label="ingênuo")
        ax.plot(xs, [p["total_kmp"] for p in pts], "s--", color="#1b6e9c", label="KMP")
        ax.set_title(f"{fam} (padrão {json.loads(pts[0]['padrao'])!r})", fontsize=10)
        ax.set_xlabel("tamanho do corpus N (caracteres)")
        ax.set_ylabel("comparações")
        ax.set_ylim(bottom=0)
        ax.ticklabel_format(style="plain")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    fig.savefig(SAIDA / "comparacoes_vs_N.png", dpi=150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=None)
    args = ap.parse_args()
    SAIDA.mkdir(exist_ok=True)
    corpus, lidos, ignorados = carregar(args.home or home_padrao())
    todos = [a.texto for a in ordem_estavel(lidos)]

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

    ruins = [l for l in linhas_m + linhas_n if not l["mesmo_conjunto"]]
    print(f"{len(linhas_m) + len(linhas_n)} configurações; divergências: {len(ruins)}")
    grafico_n(linhas_n)
    sys.exit(1 if ruins else 0)


if __name__ == "__main__":
    main()
