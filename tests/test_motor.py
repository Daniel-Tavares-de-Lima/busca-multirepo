import unittest
from collections import namedtuple

import busca
from busca import ALGORITMOS

Arquivo = namedtuple("Arquivo", "repo caminho texto")


def arq(repo, caminho, texto):
    return Arquivo(repo, caminho, texto)


def chaves(res):
    return [(o.repo, o.caminho, o.linha, o.coluna, o.conteudo) for o in res.ocorrencias]


class Saida(unittest.TestCase):
    def test_exemplo_do_enunciado(self):
        for nome in ALGORITMOS:
            res = busca.pesquisar("ABA", nome, [arq("org/demo", "exemplo.txt", "ABABABA\n")])
            self.assertEqual(
                chaves(res),
                [
                    ("org/demo", "exemplo.txt", 1, 1, "ABABABA"),
                    ("org/demo", "exemplo.txt", 1, 3, "ABABABA"),
                    ("org/demo", "exemplo.txt", 1, 5, "ABABABA"),
                ],
            )
            self.assertEqual(res.por_arquivo, {("org/demo", "exemplo.txt"): 3})
            self.assertEqual(res.por_repo, {"org/demo": 3})
            self.assertEqual(res.total, 3)

    def test_linha_e_coluna_com_acentos_e_varias_linhas(self):
        texto = "primeira\nação é ç\r\nfim ção"
        res = busca.pesquisar("ç", "kmp", [arq("a/b", "x.txt", texto)])
        self.assertEqual(
            chaves(res),
            [
                ("a/b", "x.txt", 2, 2, "ação é ç"),
                ("a/b", "x.txt", 2, 8, "ação é ç"),
                ("a/b", "x.txt", 3, 5, "fim ção"),
            ],
        )

    def test_ultima_linha_sem_quebra_e_arquivo_com_so_quebras(self):
        res = busca.pesquisar("c", "kmp", [arq("a/b", "x", "a\n\nc")])
        self.assertEqual(chaves(res), [("a/b", "x", 3, 1, "c")])


class Contrato(unittest.TestCase):
    def test_padrao_vazio_ou_com_quebra_e_rejeitado(self):
        for ruim in ["", "a\nb", "a\rb"]:
            with self.assertRaises(ValueError):
                busca.pesquisar(ruim, "kmp", [])

    def test_nao_atravessa_fronteira_entre_arquivos(self):
        arquivos = [arq("a/b", "um", "xxAB"), arq("a/b", "dois", "BAxx")]
        for nome in ALGORITMOS:
            self.assertEqual(busca.pesquisar("BB", nome, arquivos).total, 0)
            self.assertEqual(busca.pesquisar("ABBA", nome, arquivos).total, 0)

    def test_consulta_sem_ocorrencias_e_valida_e_repo_zerado_aparece(self):
        res = busca.pesquisar("zzz", "kmp", [arq("a/b", "x", "abc")], repos=["a/b", "c/d"])
        self.assertEqual(res.por_repo, {"a/b": 0, "c/d": 0})
        self.assertEqual(res.por_arquivo, {})
        self.assertEqual(res.total, 0)
        self.assertEqual(res.pesquisados, 1)

    def test_ignorados_sao_contados(self):
        arquivos = [
            arq("a/b", "img.png", None),
            arq("a/b", "l.txt", None),
            arq("a/b", "ok.txt", "ola"),
            arq("a/b", "img2.png", None),
        ]
        res = busca.pesquisar("ola", "naive", arquivos)
        self.assertEqual(res.pesquisados, 1)
        self.assertEqual(res.ignorados, 3)
        self.assertEqual(res.total, 1)

    def test_arquivos_e_repositorios_distintos_agregam_certo(self):
        arquivos = [
            arq("a/b", "1", "aa"),
            arq("a/b", "2", "a"),
            arq("c/d", "1", "baab"),
            arq("c/d", "2", ""),
        ]
        for nome in ALGORITMOS:
            res = busca.pesquisar("a", nome, arquivos)
            self.assertEqual(res.por_repo, {"a/b": 3, "c/d": 2})
            self.assertEqual(res.por_arquivo[("a/b", "1")], 2)
            self.assertEqual(res.total, 5)

    def test_estado_nao_vaza_entre_consultas(self):
        arquivos = [arq("a/b", "1", "abab")]
        r1 = busca.pesquisar("ab", "kmp", arquivos)
        r2 = busca.pesquisar("ab", "kmp", arquivos)
        r3 = busca.pesquisar("ba", "kmp", arquivos)
        self.assertEqual(chaves(r1), chaves(r2))
        self.assertEqual(r1.cont.busca, r2.cont.busca)
        self.assertEqual(r3.total, 1)

    def test_os_dois_algoritmos_dao_o_mesmo_conjunto(self):
        arquivos = [
            arq("a/b", "1", "abababab\nabab"),
            arq("c/d", "2", "bababa"),
            arq("c/d", "3", "ab"),
        ]
        r_n = busca.pesquisar("aba", "naive", arquivos)
        r_k = busca.pesquisar("aba", "kmp", arquivos)
        self.assertEqual(chaves(r_n), chaves(r_k))
        self.assertGreater(len(r_n.ocorrencias), 0)


if __name__ == "__main__":
    unittest.main()