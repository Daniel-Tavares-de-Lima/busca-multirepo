import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from bisect import bisect_right
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple, Optional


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


# Cadastro dos repositórios e clonagem.

URL_GITHUB = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)
SHA_COMPLETO = re.compile(r"^[0-9a-fA-F]{40}$")


class ErroCadastro(Exception):
    pass


class JaCadastrado(ErroCadastro):
    pass


def home_padrao():
    return Path(os.environ.get("BUSCA_HOME", Path.home() / ".busca"))


def identificar(url):
    m = URL_GITHUB.match(url.strip())
    if not m:
        raise ErroCadastro(
            f"URL inválida: {url!r}. Use https://github.com/<dono>/<repo>"
        )
    return f"{m.group(1)}/{m.group(2)}"


# Chamadas ao git. Nada do repositório clonado é executado.
def git(args, cwd=None):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True)
    if r.returncode != 0:
        raise ErroCadastro(f"git falhou: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


class Cadastro:
    def __init__(self, home):
        self.home = Path(home)
        self.arquivo = self.home / "repos.json"
        self.clones = self.home / "clones"

    def listar(self):
        if not self.arquivo.exists():
            return []
        return json.loads(self.arquivo.read_text(encoding="utf-8"))

    def pasta_de(self, repo):
        return self.clones / repo["id"].replace("/", "__")

    def adicionar(self, url, commit=None):
        repo_id = identificar(url)
        if commit is not None and not SHA_COMPLETO.match(commit):
            raise ErroCadastro("--commit exige o hash completo (40 caracteres hex)")
        repos = self.listar()
        if any(r["id"].lower() == repo_id.lower() for r in repos):
            raise JaCadastrado(f"{repo_id} já está cadastrado")

        entrada = {"id": repo_id, "url": f"https://github.com/{repo_id}"}
        destino = self.pasta_de(entrada)
        if destino.exists():
            raise ErroCadastro(f"{destino} já existe fora do cadastro; remova ou renomeie")
        self.clones.mkdir(parents=True, exist_ok=True)
        try:
            self._clonar(entrada["url"], destino, commit)
            entrada["commit"] = git(["rev-parse", "HEAD"], cwd=destino).decode().strip()
        except (ErroCadastro, OSError) as e:
            shutil.rmtree(destino, ignore_errors=True)
            raise ErroCadastro(f"falha ao clonar {repo_id}: {e}")
        self.home.mkdir(parents=True, exist_ok=True)
        self.arquivo.write_text(json.dumps(repos + [entrada], indent=2, ensure_ascii=False), encoding="utf-8")
        return entrada

    def _clonar(self, url, destino, commit):
        if commit is None:
            git(["-c", "core.autocrlf=false", "clone", "--depth", "1", url, str(destino)])
            return
        git(["init", "-q", str(destino)])
        git(["config", "core.autocrlf", "false"], cwd=destino)
        git(["remote", "add", "origin", url], cwd=destino)
        git(["fetch", "-q", "--depth", "1", "origin", commit], cwd=destino)
        git(["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"], cwd=destino)


# Leitura do corpus: só arquivos regulares, versionados e UTF-8.
class Arquivo(NamedTuple):
    repo: str
    caminho: str
    texto: Optional[str]


def ler_texto(caminho_abs):
    # devolve o texto, ou None se o arquivo deve ser ignorado
    try:
        if not stat.S_ISREG(os.lstat(caminho_abs).st_mode):
            return None
        with open(caminho_abs, "rb") as f:
            dados = f.read()
        if 0 in dados:
            return None
        return dados.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def listar_arquivos(repo_id, pasta):
    saida = git(["ls-files", "-z"], cwd=pasta)
    for rel in sorted(os.fsdecode(p) for p in saida.split(b"\0") if p):
        yield Arquivo(repo_id, rel, ler_texto(os.path.join(pasta, rel)))


# Aplica o algoritmo a vários arquivos e soma os totais.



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
    ignorados: int = 0
    chars: int = 0
    cont: Contador = field(default_factory=Contador)
    ocorrencias: list = field(default_factory=list)

    @property
    def total(self):
        return sum(self.por_repo.values())


def validar_padrao(padrao):
    if not padrao:
        raise ValueError("padrão vazio")
    if "\n" in padrao or "\r" in padrao:
        raise ValueError("o padrão não pode conter quebra de linha")


def inicios_de_linha(texto):
    return [0] + [i + 1 for i, c in enumerate(texto) if c == "\n"]


def localizar(texto, inicios, pos):
    # posição (base 0) -> linha, coluna e conteúdo da linha (base 1)
    idx = bisect_right(inicios, pos) - 1
    ini = inicios[idx]
    fim = inicios[idx + 1] - 1 if idx + 1 < len(inicios) else len(texto)
    linha = texto[ini:fim]
    if linha.endswith("\r"):
        linha = linha[:-1]
    return idx + 1, pos - ini + 1, linha


def pesquisar(padrao, algoritmo, arquivos, repos=()):
    # arquivos: itens com repo, caminho e texto (texto None se foi ignorado)
    validar_padrao(padrao)
    preparar, buscar = ALGORITMOS[algoritmo]
    res = Resultado()
    for r in repos:
        res.por_repo[r] = 0
    prep = preparar(padrao, res.cont)
    for arq in arquivos:
        res.por_repo.setdefault(arq.repo, 0)
        if arq.texto is None:
            res.ignorados += 1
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
            res.ocorrencias.append(Ocorrencia(arq.repo, arq.caminho, linha, coluna, conteudo))
    return res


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
    return p


def cmd_add(cad, args):
    try:
        repo = cad.adicionar(args.url, args.commit)
    except JaCadastrado as e:
        print(e)
        return 0
    print(f"adicionado {repo['id']} @ {repo['commit']}")
    return 0


def cmd_list(cad, args):
    repos = cad.listar()
    if not repos:
        print("nenhum repositório cadastrado")
    for r in repos:
        print(f"{r['id']}  {r['commit']}  {r['url']}")
    return 0


def cmd_search(cad, args):
    try:
        validar_padrao(args.padrao)
    except ValueError as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    repos = cad.listar()
    if not repos:
        print("erro: nenhum repositório cadastrado", file=sys.stderr)
        return 1

    arquivos = (a for r in repos for a in listar_arquivos(r["id"], str(cad.pasta_de(r))))
    res = pesquisar(args.padrao, args.algorithm, arquivos, repos=[r["id"] for r in repos])
    for o in res.ocorrencias:
        print(f"{o.repo}:{o.caminho}:{o.linha}:{o.coluna}: {o.conteudo}")
    for (repo, caminho), n in res.por_arquivo.items():
        print(f"Total {repo}:{caminho}: {n}")
    for repo, n in res.por_repo.items():
        print(f"Total {repo}: {n}")
    print(f"Total geral: {res.total}")
    print(f"Arquivos pesquisados: {res.pesquisados} ({res.chars} caracteres)")
    print(f"Arquivos ignorados: {res.ignorados}")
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


if __name__ == "__main__":
    sys.exit(main())
