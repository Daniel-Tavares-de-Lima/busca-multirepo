import json
import tempfile
import unittest

from busca import git
from busca.repositorios import Cadastro, ErroCadastro, JaCadastrado, identificar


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

    def test_falha_de_clonagem_preserva_cadastro_e_limpa_temporario(self):
        existente = [{"id": "a/b", "url": "https://github.com/a/b", "commit": "1" * 40}]
        self.cad.home.mkdir(parents=True, exist_ok=True)
        self.cad.arquivo.write_text(json.dumps(existente), encoding="utf-8")
        self.cad._clonar = lambda *a, **k: (_ for _ in ()).throw(git.ErroGit("sem rede"))
        with self.assertRaises(ErroCadastro):
            self.cad.adicionar("https://github.com/x/y")
        self.assertEqual(self.cad.listar(), existente)
        self.assertEqual(list(self.cad.clones.glob(".tmp-*")), [])

    def test_cadastro_corrompido_da_erro_claro(self):
        self.cad.home.mkdir(parents=True, exist_ok=True)
        self.cad.arquivo.write_text("{ nao e json", encoding="utf-8")
        with self.assertRaises(ErroCadastro):
            self.cad.listar()


if __name__ == "__main__":
    unittest.main()