import unittest

from busca import ALGORITMOS, Contador, kmp_preparar


def rodar(nome, padrao, texto):
    preparar, buscar = ALGORITMOS[nome]
    cont = Contador()
    prep = preparar(padrao, cont)
    return buscar(padrao, texto, prep, cont), cont


class AmbosOsAlgoritmos(unittest.TestCase):
    def conferir(self, padrao, texto, esperado):
        for nome in ALGORITMOS:
            with self.subTest(algoritmo=nome):
                achados, _ = rodar(nome, padrao, texto)
                self.assertEqual(achados, esperado)

    def test_texto_vazio(self):
        self.conferir("a", "", [])

    def test_padrao_maior_que_o_texto(self):
        self.conferir("abcd", "abc", [])

    def test_padrao_vazio_e_rejeitado(self):
        for nome, (preparar, _) in ALGORITMOS.items():
            with self.subTest(algoritmo=nome):
                with self.assertRaises(ValueError):
                    preparar("", Contador())

    def test_padrao_igual_ao_texto(self):
        self.conferir("abc", "abc", [0])

    def test_um_caractere(self):
        self.conferir("a", "banana", [1, 3, 5])

    def test_sobrepostas(self):
        self.conferir("ABA", "ABABABA", [0, 2, 4])
        self.conferir("AAA", "AAAAA", [0, 1, 2])

    def test_prefixos_e_sufixos_repetidos(self):
        self.conferir("ABABAC", "ABABABABAC", [4])
        self.conferir("AAAB", "AAAAAAB", [3])
        self.conferir("abcabcabd", "abcabcabcabd", [3])

    def test_ausente(self):
        self.conferir("xyz", "abcabcabc", [])

    def test_diferenca_de_caixa(self):
        self.conferir("Abc", "abc ABC aBc", [])
        self.conferir("abc", "abc ABC aBc", [0])

    def test_espacos_pontuacao_e_acentos(self):
        self.conferir(", ç", "ação, ça; café, ça", [4, 14])
        self.conferir("é ", "café au lait", [3])



class TabelaDePrefixos(unittest.TestCase):
    def test_valores_conhecidos(self):
        casos = {
            "ABABAC": [0, 0, 1, 2, 3, 0],
            "AAAA": [0, 1, 2, 3],
            "ABCD": [0, 0, 0, 0],
            "a": [0],
            "abaabab": [0, 0, 1, 1, 2, 3, 2],
        }
        for padrao, esperado in casos.items():
            self.assertEqual(kmp_preparar(padrao, Contador()), esperado, padrao)


class Comparacoes(unittest.TestCase):
    def test_contagem_a_mao_ingenuo(self):
        # alinhamentos 0,1,2: cada um compara A=A e A!=B
        _, c = rodar("naive", "AB", "AAAA")
        self.assertEqual((c.prep, c.busca), (0, 6))

    def test_contagem_a_mao_kmp(self):
        # prep: A vs B (1). busca: 1 + 2 + 2 + 2
        _, c = rodar("kmp", "AB", "AAAA")
        self.assertEqual((c.prep, c.busca), (1, 7))


if __name__ == "__main__":
    unittest.main()