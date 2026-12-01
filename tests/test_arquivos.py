import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from busca import arquivos, git


def git_local(pasta, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=pasta,
        check=True,
        capture_output=True,
    )


class LeituraDoCorpus(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.tmp.name)
        git_local(self.pasta, "init", "-q")
        (self.pasta / "sub").mkdir()
        (self.pasta / "ok.txt").write_bytes("olá mundo\n".encode("utf-8"))
        (self.pasta / "sub" / "vazio.txt").write_bytes(b"")
        (self.pasta / "bin.dat").write_bytes(b"abc\x00def")
        (self.pasta / "latin1.txt").write_bytes("ação".encode("latin-1"))
        (self.pasta / "nao_versionado.txt").write_bytes(b"fora")
        git_local(self.pasta, "add", "ok.txt", "sub", "bin.dat", "latin1.txt")
        self.tem_link = True
        try:
            os.symlink("ok.txt", self.pasta / "link.txt")
            git_local(self.pasta, "add", "link.txt")
        except OSError:
            self.tem_link = False
        git_local(self.pasta, "commit", "-q", "-m", "inicial")

    def tearDown(self):
        self.tmp.cleanup()

    def test_classifica_cada_arquivo(self):
        lidos = {a.caminho: a for a in arquivos.listar_arquivos("t/t", str(self.pasta))}
        self.assertEqual(lidos["ok.txt"].texto, "olá mundo\n")
        self.assertEqual(lidos[os.path.join("sub", "vazio.txt")].texto, "")
        self.assertEqual(lidos["bin.dat"].motivo, "binário")
        self.assertEqual(lidos["latin1.txt"].motivo, "não UTF-8")
        self.assertNotIn("nao_versionado.txt", lidos)
        self.assertFalse(any(c.startswith(".git") for c in lidos))
        if self.tem_link:
            self.assertEqual(lidos["link.txt"].motivo, "link simbólico")

    def test_arquivo_que_sumiu_nao_derruba_a_leitura(self):
        (self.pasta / "ok.txt").unlink()
        lidos = {a.caminho: a for a in arquivos.listar_arquivos("t/t", str(self.pasta))}
        self.assertIsNone(lidos["ok.txt"].texto)
        self.assertIn("erro de leitura", lidos["ok.txt"].motivo)
        self.assertEqual(lidos["bin.dat"].motivo, "binário")

    def test_commit_atual(self):
        self.assertEqual(len(git.commit_atual(self.pasta)), 40)


if __name__ == "__main__":
    unittest.main()