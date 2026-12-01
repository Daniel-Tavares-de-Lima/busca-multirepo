# Cadastro dos repositórios e clonagem.
import json
import os
import re
import shutil
from pathlib import Path

from . import git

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


class Cadastro:
    def __init__(self, home):
        self.home = Path(home)
        self.arquivo = self.home / "repos.json"
        self.clones = self.home / "clones"

    def listar(self):
        if not self.arquivo.exists():
            return []
        try:
            return json.loads(self.arquivo.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise ErroCadastro(f"cadastro ilegível em {self.arquivo}: {e}")

    def pasta_de(self, repo):
        return self.clones / repo["id"].replace("/", "__")

    def _salvar(self, repos):
        self.home.mkdir(parents=True, exist_ok=True)
        tmp = self.arquivo.with_suffix(".tmp")
        tmp.write_text(json.dumps(repos, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.arquivo)

    def adicionar(self, url, commit=None):
        repo_id = identificar(url)
        if commit is not None and not SHA_COMPLETO.match(commit):
            raise ErroCadastro("--commit exige o hash completo (40 caracteres hex)")
        repos = self.listar()
        if any(r["id"].lower() == repo_id.lower() for r in repos):
            raise JaCadastrado(f"{repo_id} já está cadastrado")

        entrada = {"id": repo_id, "url": f"https://github.com/{repo_id}"}
        destino = self.clones / repo_id.replace("/", "__")
        if destino.exists():
            raise ErroCadastro(f"{destino} já existe fora do cadastro; remova ou renomeie")
        tmp = self.clones / f".tmp-{os.getpid()}"
        self.clones.mkdir(parents=True, exist_ok=True)
        try:
            self._clonar(entrada["url"], tmp, commit)
            entrada["commit"] = git.commit_atual(tmp)
            os.replace(tmp, destino)
        except (git.ErroGit, OSError) as e:
            shutil.rmtree(tmp, ignore_errors=True)
            raise ErroCadastro(f"falha ao clonar {repo_id}: {e}")
        self._salvar(repos + [entrada])
        return entrada

    def _clonar(self, url, destino, commit):
        if commit is None:
            git.rodar(
                ["-c", "core.autocrlf=false", "clone", "--depth", "1", url, str(destino)]
            )
            return
        git.rodar(["init", "-q", str(destino)])
        git.rodar(["config", "core.autocrlf", "false"], cwd=destino)
        git.rodar(["remote", "add", "origin", url], cwd=destino)
        git.rodar(["fetch", "-q", "--depth", "1", "origin", commit], cwd=destino)
        git.rodar(
            ["-c", "advice.detachedHead=false", "checkout", "-q", "FETCH_HEAD"],
            cwd=destino,
        )