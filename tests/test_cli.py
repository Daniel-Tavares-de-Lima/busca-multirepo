import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from busca import cli


def git_local(pasta, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=pasta,
        check=True,
        capture_output=True,
    )


def rodar(*argv):
    saida, erro = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
        codigo = cli.main(list(argv))
    return codigo, saida.getvalue(), erro.getvalue()


class LinhaDeComando(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def montar_corpus(self):
        pasta = self.home / "clones" / "org__demo"
        pasta.mkdir(parents=True)
        git_local(pasta, "init", "-q")
        (pasta / "exemplo.txt").write_bytes(b"ABABABA\n")
        (pasta / "vazio.txt").write_bytes(b"")
        (pasta / "bin.dat").write_bytes(b"A\x00B")
        git_local(pasta, "add", "-A")
        git_local(pasta, "commit", "-q", "-m", "x")
        repos = [{"id": "org/demo", "url": "https://github.com/org/demo", "commit": "0" * 40}]
        (self.home / "repos.json").write_text(json.dumps(repos), encoding="utf-8")

    def test_list_sem_repositorios(self):
        codigo, saida, _ = rodar("--home", str(self.home), "list")
        self.assertEqual(codigo, 0)
        self.assertIn("nenhum repositório", saida)

    def test_search_sem_repositorios(self):
        codigo, _, erro = rodar("--home", str(self.home), "search", "a")
        self.assertEqual(codigo, 1)
        self.assertIn("nenhum repositório", erro)

    def test_padrao_vazio_sai_com_codigo_2(self):
        self.montar_corpus()
        codigo, _, erro = rodar("--home", str(self.home), "search", "")
        self.assertEqual(codigo, 2)
        self.assertIn("vazio", erro)

    def test_url_invalida_no_add(self):
        codigo, _, erro = rodar("--home", str(self.home), "add", "https://example.com/a/b")
        self.assertEqual(codigo, 1)
        self.assertIn("URL inválida", erro)

    def test_search_imprime_ocorrencias_e_totais(self):
        self.montar_corpus()
        codigo, saida, _ = rodar("--home", str(self.home), "search", "ABA")
        linhas = saida.splitlines()
        self.assertEqual(codigo, 0)
        self.assertEqual(
            linhas[:3],
            [
                "org/demo:exemplo.txt:1:1: ABABABA",
                "org/demo:exemplo.txt:1:3: ABABABA",
                "org/demo:exemplo.txt:1:5: ABABABA",
            ],
        )
        self.assertIn("Total org/demo:exemplo.txt: 3", linhas)
        self.assertIn("Total org/demo: 3", linhas)
        self.assertIn("Total geral: 3", linhas)
        self.assertIn("Arquivos pesquisados: 2 (8 caracteres)", linhas)
        self.assertIn("Arquivos ignorados: 1 (binário: 1)", linhas)

    def test_repositorio_sem_resultado_aparece_com_zero(self):
        self.montar_corpus()
        _, saida, _ = rodar("--home", str(self.home), "search", "zzz", "--so-totais")
        self.assertIn("Total org/demo: 0", saida)
        self.assertIn("Total geral: 0", saida)
        self.assertNotIn("Total org/demo:exemplo.txt", saida)

    def test_naive_e_kmp_imprimem_o_mesmo(self):
        self.montar_corpus()
        _, kmp, _ = rodar("--home", str(self.home), "search", "AB", "--algorithm", "kmp")
        _, naive, _ = rodar("--home", str(self.home), "search", "AB", "--algorithm", "naive")
        sem_comparacoes = lambda s: [l for l in s.splitlines() if not l.startswith("Comparações")]
        self.assertEqual(sem_comparacoes(kmp), sem_comparacoes(naive))
        self.assertIn("Comparações [kmp]", kmp)
        self.assertIn("Comparações [naive]", naive)


if __name__ == "__main__":
    unittest.main()