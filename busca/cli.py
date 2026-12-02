import argparse
import sys

from . import arquivos, motor
from .repositorios import Cadastro, ErroCadastro, JaCadastrado, home_padrao


def montar_parser():
    p = argparse.ArgumentParser(prog="busca", description="Busca em código-fonte de repositórios do GitHub")
    p.add_argument("--home", default=None, help="pasta de dados (padrão: $BUSCA_HOME ou ~/.busca)")
    sub = p.add_subparsers(dest="cmd", required=True)

    add = sub.add_parser("add", help="cadastra e clona um repositório")
    add.add_argument("url")
    add.add_argument("--commit", help="hash completo para fixar a versão")

    sub.add_parser("list", help="lista os repositórios cadastrados")

    s = sub.add_parser("search", help="busca um padrão literal em todo o corpus")
    s.add_argument("padrao")
    s.add_argument("--algorithm", choices=["kmp", "naive"], default="kmp")
    s.add_argument("--so-totais", action="store_true", help="não imprime cada ocorrência")
    return p


def cmd_add(cad, args):
    try:
        e = cad.adicionar(args.url, args.commit)
    except JaCadastrado as e:
        print(e)
        return 0
    except ErroCadastro as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    print(f"adicionado {e['id']} @ {e['commit']}")
    return 0


def cmd_list(cad, args):
    repos = cad.listar()
    if not repos:
        print("nenhum repositório cadastrado")
    for r in repos:
        print(f"{r['id']}  {r['commit']}  {r['url']}")
    return 0


def todos_os_arquivos(cad, repos):
    for r in repos:
        yield from arquivos.listar_arquivos(r["id"], str(cad.pasta_de(r)))


def cmd_search(cad, args):
    try:
        motor.validar_padrao(args.padrao)
    except ValueError as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    repos = cad.listar()
    if not repos:
        print("erro: nenhum repositório cadastrado", file=sys.stderr)
        return 1

    def imprimir(o):
        print(f"{o.repo}:{o.caminho}:{o.linha}:{o.coluna}: {o.conteudo}")

    ao_achar = None if args.so_totais else imprimir
    res = motor.pesquisar(
        args.padrao,
        args.algorithm,
        todos_os_arquivos(cad, repos),
        repos=[r["id"] for r in repos],
        ao_achar=ao_achar,
    )
    for (repo, caminho), n in res.por_arquivo.items():
        print(f"Total {repo}:{caminho}: {n}")
    for repo, n in res.por_repo.items():
        print(f"Total {repo}: {n}")
    print(f"Total geral: {res.total}")
    print(f"Arquivos pesquisados: {res.pesquisados} ({res.chars} caracteres)")
    detalhe = ", ".join(f"{m}: {n}" for m, n in sorted(res.ignorados.items()))
    print(f"Arquivos ignorados: {res.total_ignorados}" + (f" ({detalhe})" if detalhe else ""))
    c = res.cont
    print(f"Comparações [{args.algorithm}]: pré-processamento={c.prep} busca={c.busca} total={c.total}")
    return 0


def main(argv=None):
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace")
    args = montar_parser().parse_args(argv)
    cad = Cadastro(args.home or home_padrao())
    try:
        return {"add": cmd_add, "list": cmd_list, "search": cmd_search}[args.cmd](cad, args)
    except ErroCadastro as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1