# Leitura do corpus: só arquivos regulares, versionados e UTF-8.
import os
import stat
from typing import NamedTuple, Optional

from . import git


class Arquivo(NamedTuple):
    repo: str
    caminho: str
    texto: Optional[str]
    motivo: Optional[str]


def ler_texto(caminho_abs):
    # devolve (texto, None) ou (None, motivo do descarte)
    try:
        info = os.lstat(caminho_abs)
        if stat.S_ISLNK(info.st_mode):
            return None, "link simbólico"
        if not stat.S_ISREG(info.st_mode):
            return None, "não regular"
        with open(caminho_abs, "rb") as f:
            dados = f.read()
    except OSError as e:
        return None, f"erro de leitura ({e.__class__.__name__})"
    if 0 in dados:
        return None, "binário"
    try:
        return dados.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, "não UTF-8"


def listar_arquivos(repo_id, pasta):
    for rel in sorted(git.arquivos_versionados(pasta)):
        texto, motivo = ler_texto(os.path.join(pasta, rel))
        yield Arquivo(repo_id, rel, texto, motivo)