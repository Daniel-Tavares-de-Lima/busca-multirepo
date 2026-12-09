import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from busca import Cadastro, ErroCadastro, JaCadastrado, identificar, listar_arquivos


def git_local(pasta, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=pasta,
        check=True,
        capture_output=True,
    )


class CadastroDeRepositorios(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cad = Cadastro(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_identificar(self):
        self.assertEqual(identificar("https://github.com/pallets/flask"), "pallets/flask")
        self.assertEqual(identificar("https://github.com/psf/requests.git"), "psf/requests")
        self.assertEqual(identificar("https://github.com/psf/requests/"), "psf/requests")
        for ruim in ["http://github.com/a/b", "https://gitlab.com/a/b", "https://github.com/a", "a/b", "https://github.com/a/b/c"]:
            with self.assertRaises(ErroCadastro):
                identificar(ruim)

    def test_lista_vazia_sem_cadastro(self):
        self.assertEqual(self.cad.listar(), [])

    def test_url_invalida_nao_altera_cadastro(self):
        with self.assertRaises(ErroCadastro):
            self.cad.adicionar("https://example.com/x/y")
        self.assertEqual(self.cad.listar(), [])

    def test_commit_curto_e_rejeitado(self):
        with self.assertRaises(ErroCadastro):
            self.cad.adicionar("https://github.com/a/b", commit="abc123")

    def test_repositorio_ja_cadastrado(self):
        existente = [{"id": "pallets/flask", "url": "https://github.com/pallets/flask", "commit": "0" * 40}]
        self.cad.home.mkdir(parents=True, exist_ok=True)
        self.cad.arquivo.write_text(json.dumps(existente), encoding="utf-8")
        with self.assertRaises(JaCadastrado):
            self.cad.adicionar("https://github.com/Pallets/Flask")
        self.assertEqual(self.cad.listar(), existente)

    def test_falha_de_clonagem_preserva_cadastro_e_remove_clone_parcial(self):
        existente = [{"id": "a/b", "url": "https://github.com/a/b", "commit": "1" * 40}]
        self.cad.home.mkdir(parents=True, exist_ok=True)
        self.cad.arquivo.write_text(json.dumps(existente), encoding="utf-8")

        def clone_pela_metade(url, destino, commit):
            destino.mkdir(parents=True)
            raise ErroCadastro("sem rede")

        self.cad._clonar = clone_pela_metade
        with self.assertRaises(ErroCadastro):
            self.cad.adicionar("https://github.com/x/y")
        self.assertEqual(self.cad.listar(), existente)
        self.assertFalse(self.cad.pasta_de({"id": "x/y"}).exists())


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
        lidos = {a.caminho: a for a in listar_arquivos("t/t", str(self.pasta))}
        self.assertEqual(lidos["ok.txt"].texto, "olá mundo\n")
        self.assertEqual(lidos["sub/vazio.txt"].texto, "")
        self.assertIsNone(lidos["bin.dat"].texto)
        self.assertIsNone(lidos["latin1.txt"].texto)
        self.assertNotIn("nao_versionado.txt", lidos)
        self.assertFalse(any(c.startswith(".git") for c in lidos))
        if self.tem_link:
            self.assertIsNone(lidos["link.txt"].texto)

    def test_arquivo_que_sumiu_nao_derruba_a_leitura(self):
        (self.pasta / "ok.txt").unlink()
        lidos = {a.caminho: a for a in listar_arquivos("t/t", str(self.pasta))}
        self.assertIsNone(lidos["ok.txt"].texto)
        self.assertIsNone(lidos["bin.dat"].texto)
        self.assertEqual(lidos["sub/vazio.txt"].texto, "")


if __name__ == "__main__":
    unittest.main()
