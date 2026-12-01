# Chamadas ao git. Nada do repositório clonado é executado.
import os
import subprocess


class ErroGit(Exception):
    pass


def subcomando(args):
    resto = list(args)
    while resto and resto[0] == "-c":
        resto = resto[2:]
    return resto[0] if resto else "?"


def rodar(args, cwd=None, timeout=600):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        r = subprocess.run(
            ["git", *args],
            cwd=cwd,
            env=env,
            capture_output=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        raise ErroGit("git não encontrado no PATH")
    except subprocess.TimeoutExpired:
        raise ErroGit(f"git {subcomando(args)} passou de {timeout}s")
    if r.returncode != 0:
        msg = r.stderr.decode("utf-8", "replace").strip()
        raise ErroGit(f"git {subcomando(args)} falhou: {msg}")
    return r.stdout


def commit_atual(pasta):
    return rodar(["rev-parse", "HEAD"], cwd=pasta).decode().strip()


def arquivos_versionados(pasta):
    saida = rodar(["ls-files", "-z"], cwd=pasta)
    return [os.fsdecode(p) for p in saida.split(b"\0") if p]