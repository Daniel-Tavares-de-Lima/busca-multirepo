import random
import unittest

from busca.algoritmos import ALGORITMOS, Contador, kmp_preparar


def rodar(nome, padrao, texto):
    preparar, buscar = ALGORITMOS[nome]
    cont = Contador()
    prep = preparar(padrao, cont)
    return buscar(padrao, texto, prep, cont), cont


def referencia(padrao, texto):
    m = len(padrao)
    return [i for i in range(len(texto) - m + 1) if texto[i : i + m] == padrao]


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

    def test_caractere_fora_do_plano_basico_conta_como_um(self):
        self.conferir("ab", "\U0001F600ab", [1])

    def test_resultados_iguais_aos_de_uma_referencia(self):
        rng = random.Random(42)
        for _ in range(600):
            alfabeto = "ab" if rng.random() < 0.7 else "abc"
            texto = "".join(rng.choice(alfabeto) for _ in range(rng.randint(0, 40)))
            padrao = "".join(rng.choice(alfabeto) for _ in range(rng.randint(1, 6)))
            esperado = referencia(padrao, texto)
            for nome in ALGORITMOS:
                achados, _ = rodar(nome, padrao, texto)
                self.assertEqual(achados, esperado, (nome, padrao, texto))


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

    def test_limites_do_kmp(self):
        rng = random.Random(7)
        for _ in range(300):
            texto = "".join(rng.choice("ab") for _ in range(rng.randint(0, 60)))
            padrao = "".join(rng.choice("ab") for _ in range(rng.randint(1, 8)))
            _, c = rodar("kmp", padrao, texto)
            self.assertLessEqual(c.prep, 2 * (len(padrao) - 1))
            self.assertLessEqual(c.busca, 2 * len(texto))
            self.assertGreaterEqual(c.busca, len(texto))

    def test_pior_caso_do_ingenuo(self):
        n, m = 100, 10
        _, c = rodar("naive", "a" * (m - 1) + "b", "a" * n)
        self.assertEqual(c.busca, (n - m + 1) * m)


if __name__ == "__main__":
    unittest.main()