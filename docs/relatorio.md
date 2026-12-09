# Motor de busca em código-fonte de múltiplos repositórios: busca ingênua e KMP

Relatório técnico. Algoritmos e Estruturas de Dados, UFRPE.

## 1. Introdução

A ferramenta cadastra repositórios públicos do GitHub, mantém cópias locais e localiza todas as ocorrências de uma cadeia literal no código-fonte desse corpus. A busca ingênua e o Knuth-Morris-Pratt (KMP) foram implementados do zero, são intercambiáveis e contam as comparações de caracteres, separando pré-processamento e busca. Os dois são comparados só por essa contagem, sem medir tempo. Instalação, uso e reprodução estão no `README.md`.

Notação: `m` é o comprimento do padrão; `k`, o número de arquivos pesquisados; `n_i`, o comprimento do arquivo i; `N = n_1 + ... + n_k`; `z`, o total de ocorrências; `x⁺ = max(0, x)`.

## 2. Solução

O código está num único arquivo, `busca.py`, dividido em seções. A dos algoritmos tem a busca ingênua, o KMP e o contador de comparações, sem conhecer arquivos, Git nem saída em tela (requisito 4b). Cada algoritmo expõe `preparar(padrao, cont)`, que valida o padrão e devolve a tabela de prefixos (ou `None` no ingênuo), e `buscar(padrao, texto, prep, cont)`, que devolve as posições de todas as ocorrências, sobrepostas inclusive. A função `pesquisar` chama `preparar` uma vez por consulta e reutiliza o resultado em todos os arquivos de todos os repositórios (requisito 4a), busca em cada arquivo separadamente, de modo que nenhuma ocorrência atravessa a fronteira entre dois, e calcula linha, coluna e totais. Outras seções cuidam do Git, do cadastro, da leitura dos arquivos e da linha de comando.

O clone usa `git clone --depth 1` (ou `fetch` de um commit informado), e o repositório só entra no cadastro depois que o clone termina. A busca não usa a rede e nada do que foi clonado é executado. Entram os arquivos de `git ls-files` que sejam regulares e UTF-8; os demais são ignorados e contados. Linha e coluna vêm de índices em pontos de código Unicode, por busca binária sobre os inícios de linha. Cada teste de igualdade entre dois caracteres dentro de um algoritmo soma 1 em `cont.prep` ou `cont.busca`; testes de índice e a varredura dos inícios de linha, igual para os dois, não contam.

## 3. Algoritmos e corretude

A busca ingênua testa os alinhamentos `s = 0, ..., n - m`, comparando `P[j]` com `T[s + j]` até a primeira diferença; como testa todos, acha todas as ocorrências. No KMP, `π[i]` é o comprimento da maior borda própria de `P[0..i]`. A busca mantém `k`, o maior prefixo de P que é sufixo do texto lido; numa falha com `k > 0`, recua para `π[k-1]` sem recuar no texto, e ao completar uma ocorrência faz `k = π[m-1]`, o que preserva as sobrepostas. Toda borda de uma borda é uma borda, então os recuos percorrem exatamente os candidatos válidos.

## 4. Complexidade no pior caso

Ingênuo. Um arquivo com `n_i ≥ m` tem `n_i - m + 1` alinhamentos, e cada um custa de 1 a `m` comparações. Somando os arquivos, `Σ (n_i - m + 1)⁺ ≤ T ≤ m · Σ (n_i - m + 1)⁺ ≤ m · N`. O limite é atingido com `P = aᵐ⁻¹b` sobre arquivos `aⁿⁱ`, então o pior caso é `Θ(N · m)`, com pré-processamento vazio e memória auxiliar `O(1)`.

KMP, pré-processamento. O laço tem `m - 1` iterações. Em cada uma, uma comparação encerra a iteração, e cada falha com `k > 0` reduz `k` em pelo menos 1 (pois `π[k-1] < k`), enquanto `k` cresce no máximo 1 por iteração. As falhas somam no máximo `m - 1`, logo `m - 1 ≤ comparações ≤ 2(m - 1)`, com tempo e memória `Θ(m)`.

KMP, busca. O mesmo argumento vale para o texto: cada caractere encerra com uma comparação, e as falhas com `k > 0` somam no máximo `n_i`. Logo `n_i ≤ comparações ≤ 2 · n_i`, quaisquer que sejam `m` e o alfabeto, com memória `O(1)` além da tabela. Os dois limites são quase atingidos (`P = aaab` sobre `aⁿ` faz `2n - (m - 1)` comparações).

Custo global. Com a tabela calculada uma vez por consulta e reutilizada nos `k` arquivos, `T_KMP ≤ 2(m - 1) + 2N = O(N + m)`, com memória `Θ(m)`. Recalculá-la a cada arquivo custaria `O(k · m + N)`, e o termo `k · m` cresceria com o número de arquivos sem que nenhum texto a mais fosse examinado. O custo do corpus é a soma sobre todos os arquivos, e não o de um arquivo isolado.

| | Pré-processamento | Busca, melhor caso | Busca, pior caso | Memória auxiliar |
|---|---|---|---|---|
| Ingênuo | 0 | `Σ (n_i - m + 1)⁺` | `Θ(N · m)` | `O(1)` |
| KMP | `Θ(m)` | `N` | `Θ(N)` | `Θ(m)` |

Fora do núcleo, os custos são iguais nos dois algoritmos: ordenar os `F` arquivos versionados, `O(F log F)`; ler e decodificar o corpus, `O(B)` com `B ≥ N` os bytes lidos; localizar linhas, `O(n_i)` só nos arquivos com ocorrência mais `O(log L_i)` por ocorrência (`L_i` linhas); e imprimir as ocorrências, `O(z · ℓ)`, com `ℓ` a maior linha com ocorrência. Como `B ≥ N`, ler o corpus custa ao menos tanto quanto a varredura, e o ganho do KMP é o fator `m` no núcleo. A memória soma à tabela um arquivo por vez e as `O(z)` ocorrências guardadas até a impressão.

## 5. Metodologia

| Repositório | Commit | Arquivos pesquisados | Ignorados | Caracteres |
|---|---|---:|---:|---:|
| https://github.com/pallets/flask | `49943b5a94413a530761350f04e896f76e8d620e` | 231 | 5 | 1.447.282 |
| https://github.com/psf/requests | `3c7baaa05ab4aa49cc819ce3a819d260de19c157` | 124 | 6 | 1.547.595 |
| https://github.com/pallets/click | `08b803cf32ceb2ae6a772c62d5da42757a897d44` | 177 | 2 | 1.562.922 |
| Total | | 532 | 13 | 4.557.799 |

Os padrões formam quatro famílias, classificadas segundo este corpus. Frequente: prefixos de `@pytest.mark.parametrize` (m = 1, 2, 4, 8, 16, 24) e `def test_`. Ausente: os mesmos prefixos terminados em `þ` (U+00FE) e `qzxjvkwyp`, com `z = 0`. Raro: `TODO`, `Traceback`, `Content-Type`, `ResourceWarning` e `NotImplementedError` (`z` de 7 a 34). Repetitivo: 4, 8 e 16 espaços, `=` ×20 e `-` ×40, que produzem muitos casamentos parciais.

Na série em m, o corpus é completo e há 22 padrões de 1 a 40 caracteres. Na série em N, o padrão é fixo por família e o corpus cresce para 2%, 5%, 10%, 25%, 50% e 100% dos arquivos, numa ordem fixa dada pelo hash SHA-1 de `repositório:caminho`, de modo que cada subconjunto contém o anterior. Os dois algoritmos usam os mesmos textos e padrões, e em cada configuração as listas de posições por arquivo dos dois algoritmos são comparadas por igualdade. Nas 46 configurações não houve divergência.

## 6. Resultados

Em "KMP" somam-se pré-processamento e busca. O pré-processamento custou `m - 1` comparações em todos os casos, e a separação por fase está nos CSVs de `experimentos/resultados/`.

Tabela 1. Série em m, padrões frequente e ausente (N = 4.557.799; ausente tem z = 0).

| m | z (frequente) | Frequente: ingênuo | Frequente: KMP | Ausente: ingênuo | Ausente: KMP |
|---:|---:|---:|---:|---:|---:|
| 1 | 3.233 | 4.557.799 | 4.557.799 | 4.557.799 | 4.557.799 |
| 2 | 556 | 4.560.512 | 4.560.477 | 4.560.512 | 4.561.033 |
| 4 | 443 | 4.560.473 | 4.560.592 | 4.560.473 | 4.561.035 |
| 8 | 443 | 4.560.169 | 4.560.596 | 4.560.169 | 4.561.039 |
| 16 | 353 | 4.559.194 | 4.560.694 | 4.559.194 | 4.561.047 |
| 24 | 353 | 4.557.931 | 4.560.702 | 4.557.931 | 4.561.055 |

Tabela 2. Série em m, padrões raro e repetitivo (N = 4.557.799).

| Família | Padrão | m | z | Ingênuo | KMP |
|---|---|---:|---:|---:|---:|
| raro | `TODO` | 4 | 7 | 4.569.839 | 4.571.268 |
| raro | `Traceback` | 9 | 29 | 4.569.426 | 4.571.251 |
| raro | `Content-Type` | 12 | 34 | 4.565.294 | 4.566.087 |
| raro | `ResourceWarning` | 15 | 7 | 4.559.213 | 4.563.560 |
| raro | `NotImplementedError` | 19 | 26 | 4.560.897 | 4.565.383 |
| repetitivo | 4 espaços | 4 | 228.402 | 5.885.532 | 5.033.497 |
| repetitivo | 8 espaços | 8 | 87.894 | 6.549.042 | 5.174.009 |
| repetitivo | 16 espaços | 16 | 10.754 | 6.859.757 | 5.251.157 |
| repetitivo | `=` ×20 | 20 | 488 | 4.613.408 | 4.597.519 |
| repetitivo | `-` ×40 | 40 | 1.335 | 4.821.664 | 4.651.738 |

Tabela 3. Série em N; cada célula mostra ingênuo / KMP. Padrões: `def test_` (frequente), `Traceback` (raro), `qzxjvkwyp` (ausente) e 8 espaços (repetitivo).

| Corpus | k | N | Frequente | Raro | Ausente | Repetitivo |
|---|---:|---:|---|---|---|---|
| 2% | 11 | 30.824 | 31.691 / 31.462 | 30.864 / 30.946 | 30.808 / 30.904 | 47.749 / 36.237 |
| 5% | 27 | 167.398 | 172.172 / 170.817 | 167.873 / 167.976 | 167.606 / 167.830 | 265.818 / 198.128 |
| 10% | 53 | 386.288 | 398.270 / 393.442 | 387.392 / 387.578 | 387.031 / 387.443 | 664.031 / 459.157 |
| 25% | 133 | 712.042 | 733.590 / 726.038 | 713.839 / 714.513 | 712.704 / 713.742 | 1.149.522 / 840.902 |
| 50% | 266 | 1.849.719 | 1.907.912 / 1.889.134 | 1.855.963 / 1.856.705 | 1.850.471 / 1.852.559 | 2.829.400 / 2.148.517 |
| 100% | 532 | 4.557.799 | 4.677.360 / 4.641.831 | 4.569.426 / 4.571.251 | 4.560.001 / 4.564.156 | 6.549.042 / 5.174.009 |

![Comparações em função de N](../experimentos/resultados/comparacoes_vs_N.png)

Figura 1. Total de comparações em função de N, com o padrão fixo de cada família (dados da tabela 3).

## 7. Discussão

O custo cresce linearmente com N nos dois algoritmos (figura 1): para `def test_`, a razão entre comparações e N é 1,03 no ingênuo e 1,02 no KMP tanto com 2% quanto com 100% do corpus, e a busca nunca passou de 1,72 · N (ingênuo) nem de 1,19 · N (KMP). O `Θ(N · m)` do pior caso não aparece: com `m = 16` o maior valor foi 1,51 · N, longe de 16 · N, porque em código-fonte o primeiro caractere do padrão raramente casa.

Em frequente, raro e ausente, a redução do KMP vai de -0,31% a +1,21%, e ele fez mais comparações que o ingênuo em 26 das 46 configurações (nenhuma delas de repetitivo). A causa é o melhor caso da seção 4: o ingênuo não testa os últimos `m - 1` caracteres de cada arquivo como início de alinhamento, e o KMP consome todos. Com `A = Σ (n_i - m + 1)⁺`, o ingênuo faz `A + E_ing` comparações e o KMP faz `N + E_kmp`, em que os extras `E` são as comparações além da primeira por alinhamento ou por caractere; assim `ingênuo - KMP = -(N - A) + (E_ing - E_kmp)`, com `N - A ≤ k · (m - 1)` (12.236 para `m = 24`). No padrão ausente, o ingênuo cai com m (4.560.512 com m = 2, 4.557.931 com m = 24) e o KMP fica em 4.561.032 para m ≥ 2, ou seja, N mais 3.233, o número de ocorrências de `@`. O custo depende do conteúdo do padrão e não só do comprimento.

No padrão repetitivo o KMP vence: de 14,5% a 30,9% de redução com espaços, contra 0,3% e 3,5% em `=` ×20 e `-` ×40, que quase não ocorrem. A indentação gera casamentos parciais longos, que o ingênuo refaz a cada alinhamento e o KMP aproveita pela tabela. A redução depende dos arquivos incluídos e não do tamanho do corpus: na série em N ficou entre 21,0% e 30,9%.

À luz da teoria, o pior caso é `Θ(N · m)` contra `Θ(N + m)`, mas em texto real a diferença só aparece com muitos casamentos parciais; nos demais casos o KMP empata ou perde por menos de 0,5%. Ele oferece a garantia de pior caso, e não um ganho em todas as configurações.

## 8. Testes

Os 38 testes (`unittest`) têm resultados esperados explícitos e cobrem as situações exigidas: texto vazio, padrão maior que o texto, vazio, igual ao texto e de um caractere; sobreposição (`ABA` em `ABABABA` dá 0, 2 e 4); prefixos e sufixos repetidos; ausência e diferença de caixa; espaços, pontuação e acentos com colunas corretas; arquivos e repositórios distintos. Incluem também a tabela de prefixos e as contagens de comparações feitas à mão, e nenhum usa a rede. A igualdade dos conjuntos de ocorrências dos dois algoritmos também é conferida nas 46 configurações dos experimentos (seção 5).

## 9. Funcionalidades não implementadas

- Clonagem e gravação do cadastro sem atomicidade: o clone vai direto para a pasta final, removida se falha, e o `repos.json` é gravado diretamente. O cadastro fica intacto se a clonagem falha, mas uma interrupção durante a gravação do arquivo pode corrompê-lo.
- Tratamento de cadastro ilegível, tempo limite e mensagem específica nas chamadas ao Git: um `repos.json` corrompido ou um `git` ausente do `PATH` terminam em traceback, e um `git` travado não é interrompido.
- Contagem dos arquivos ignorados por motivo: a saída informa só o total, embora links simbólicos, binários, arquivos não UTF-8 e falhas de leitura continuem sendo ignorados.
- Saída em fluxo e opção `--so-totais`: as ocorrências ficam em memória até a impressão, e não há modo só com totais.
- Testes além do mínimo exigido: não há comparação com uma referência em entradas aleatórias, verificação dos limites teóricos de comparações (`2(m - 1)` no pré-processamento do KMP, `2 · n_i` na busca, `(n_i - m + 1) · m` no pior caso do ingênuo), teste de que a tabela KMP é calculada uma vez por consulta nem teste com caracteres fora do plano básico do Unicode. Esses pontos são cobertos só pelos experimentos e pelo argumento das seções 3 e 4.
- Nos experimentos: só há gráfico das comparações em função de N (as de m estão apenas nas tabelas e nos CSVs), e não há série com cada repositório isolado nem conferência contra uma referência independente.

## 10. Limitações

- A comparação usa só a contagem de comparações, como a atividade determina; o custo real por comparação difere entre os algoritmos.
- O corpus tem só três repositórios Python, e `m` vai de 1 a 40.
- O KMP percorre também os arquivos menores que o padrão, nos quais o ingênuo não faz comparação alguma.
- A coluna conta pontos de código, e cada arquivo é lido por inteiro antes da busca.

O corpus é reconstruído a partir das URLs e dos commits da seção 5, com os comandos do `README.md`.
