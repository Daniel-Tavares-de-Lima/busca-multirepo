# busca-multirepo

Motor de busca em código-fonte de vários repositórios públicos do GitHub, com dois algoritmos de busca de padrões intercambiáveis: a busca ingênua e o KMP (Knuth-Morris-Pratt). Atividade prática de Algoritmos e Estruturas de Dados (UFRPE).

A busca acha todas as ocorrências de uma cadeia literal, com distinção entre maiúsculas e minúsculas, inclusive as sobrepostas. Cada algoritmo conta as comparações de caracteres que faz, separando pré-processamento e busca, e é por essa contagem que eles são comparados.

## Requisitos

Python 3 (testado com 3.13) e `git` no `PATH`. A ferramenta e os testes usam só a biblioteca padrão. O `matplotlib` só é necessário para o gráfico dos experimentos.

## Instalação

Não há o que instalar: rode `python busca.py` a partir da raiz do projeto. Para o gráfico dos experimentos:

```bash
python -m venv .venv
.venv\Scripts\activate          # no Linux e no macOS: source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
python busca.py add https://github.com/pallets/flask
python busca.py add https://github.com/psf/requests
python busca.py list
python busca.py search "import os" --algorithm kmp
python busca.py search "import os" --algorithm naive
```

`add URL [--commit SHA]` clona o repositório com `git clone --depth 1` e o cadastra. Com `--commit`, baixa exatamente aquele commit (hash completo, 40 caracteres). `list` mostra identificador, commit e URL de cada repositório cadastrado. `search PADRAO [--algorithm kmp|naive]` busca em todo o corpus local, e o padrão é `kmp`.

Os dados ficam em `~/.busca`, ou na pasta indicada por `BUSCA_HOME` ou por `--home PASTA` (que vem antes do subcomando: `python busca.py --home dados add ...`). Lá, `repos.json` guarda o cadastro e `clones/` guarda as cópias. O cadastro e os clones persistem entre execuções, e `search` não clona nem usa a rede. Um repositório já cadastrado é só reportado, e uma clonagem que falha não altera o cadastro. Só são aceitas URLs no formato `https://github.com/<dono>/<repo>`.

### Saída da busca

Cada ocorrência sai numa linha `repositório:caminho:linha:coluna: conteúdo da linha`, com linha e coluna a partir de 1, em caracteres Unicode. Depois vêm os totais, as contagens de arquivos e as comparações. Exemplo real, sobre o corpus dos experimentos (trecho):

```text
$ python busca.py search "import os" --algorithm kmp
pallets/flask:docs/patterns/favicon.rst:36:5:     import os
pallets/flask:docs/patterns/fileuploads.rst:21:5:     import os
...
Total pallets/click:tests/typing/typing_path.py: 1
Total pallets/flask: 22
Total psf/requests: 8
Total pallets/click: 29
Total geral: 59
Arquivos pesquisados: 532 (4557799 caracteres)
Arquivos ignorados: 13
Comparações [kmp]: pré-processamento=8 busca=4685753 total=4685761
```

`Total repositório:arquivo` aparece só para arquivos com ocorrência, e `Total repositório` aparece para todos os cadastrados, inclusive com zero. Com `--algorithm naive`, as ocorrências e os totais são idênticos e só muda a linha de comparações. Um padrão vazio ou com quebra de linha é rejeitado (código de saída 2). Uma busca sem ocorrências é um resultado válido.

### Contrato da busca

O padrão é literal: espaços e pontuação fazem parte dele, e não há expressões regulares, curingas nem normalização de texto. Cada arquivo é pesquisado separadamente, então nenhuma ocorrência atravessa a fronteira entre dois arquivos.

Só entram arquivos regulares listados por `git ls-files` e decodificáveis como UTF-8. Links simbólicos, binários (com byte nulo), arquivos não UTF-8 e arquivos que falham na leitura são ignorados e contados. A pasta `.git` nunca é percorrida, e nada do que foi clonado é executado. O clone usa `core.autocrlf=false` para que colunas e contagens não dependam do sistema operacional.

## Estrutura

```text
busca.py          a ferramenta inteira, em seções: algoritmos, git e corpus, motor e linha de comando
tests/            testes automatizados (unittest)
experimentos/     corpus fixado, script de experimentos e resultados
docs/             enunciado da atividade e relatório técnico (relatorio.md)
```

No `busca.py`, a seção dos algoritmos vem primeiro e não conhece arquivos, Git nem a saída em tela. Os dois algoritmos expõem o mesmo par `preparar(padrao, cont)` e `buscar(padrao, texto, prep, cont)`. A função `pesquisar` chama `preparar` uma vez por consulta e reutiliza o resultado (a tabela de prefixos do KMP) em todos os arquivos de todos os repositórios.

## Testes

```bash
PYTHONPATH=. python -m unittest discover -s tests -v          # Linux, macOS e Git Bash
```

```powershell
$env:PYTHONPATH = "."; python -m unittest discover -s tests -v   # PowerShell
```

Os testes cobrem os algoritmos (casos explícitos, tabela de prefixos e contagens feitas à mão), o motor (exemplo do enunciado, linha e coluna, fronteira entre arquivos, agregação), o corpus e a CLI. Nenhum usa a rede.

## Experimentos

`experimentos/rodar.py` compara os dois algoritmos pelo número de comparações, sobre os mesmos arquivos e padrões, em três repositórios reais fixados por commit em `experimentos/corpus.json`:

| Repositório | Commit | Arquivos pesquisados | Ignorados | Caracteres |
|---|---|---:|---:|---:|
| https://github.com/pallets/flask | `49943b5a94413a530761350f04e896f76e8d620e` | 231 | 5 | 1.447.282 |
| https://github.com/psf/requests | `3c7baaa05ab4aa49cc819ce3a819d260de19c157` | 124 | 6 | 1.547.595 |
| https://github.com/pallets/click | `08b803cf32ceb2ae6a772c62d5da42757a897d44` | 177 | 2 | 1.562.922 |
| Total | | 532 | 13 | 4.557.799 |

Esses valores vêm da execução do script, que os grava em `experimentos/resultados/corpus.json`.

### Reproduzir

```bash
# 1. cadastrar os três repositórios nos commits fixados, numa pasta de dados própria
python busca.py --home dados add https://github.com/pallets/flask --commit 49943b5a94413a530761350f04e896f76e8d620e
python busca.py --home dados add https://github.com/psf/requests  --commit 3c7baaa05ab4aa49cc819ce3a819d260de19c157
python busca.py --home dados add https://github.com/pallets/click --commit 08b803cf32ceb2ae6a772c62d5da42757a897d44

# 2. rodar os experimentos (cerca de 20 segundos)
python experimentos/rodar.py --home dados
```

O script aborta se um repositório não estiver cadastrado exatamente no commit de `corpus.json`. A pasta `dados/` está no `.gitignore`, e os clones não precisam ser entregues, pois a URL e o commit bastam para reconstruir o corpus.

### O que é medido

Na série em m, o corpus é completo e o comprimento do padrão varia em quatro famílias: frequente, ausente, raro e repetitivo. Frequente e ausente usam prefixos de 1, 2, 4, 8, 16 e 24 caracteres de um mesmo texto, e o ausente termina num caractere que não ocorre no corpus. Raro e repetitivo usam padrões diferentes, de comprimentos distintos.

Na série em N, o padrão é fixo por família e o corpus cresce com 2%, 5%, 10%, 25%, 50% e 100% dos arquivos, numa ordem fixa obtida por hash do caminho. Cada subconjunto contém o anterior.

Os CSVs trazem `N` (caracteres do corpus), `k` (arquivos), `m` (comprimento do padrão), `z` (ocorrências), `prep_*` e `busca_*` (comparações por algoritmo), `total_*` e `mesmo_conjunto`, que indica se os dois algoritmos devolveram exatamente as mesmas posições em cada arquivo. O script termina com código 1 se algum resultado divergir.

Em `experimentos/resultados/` ficam `serie_m.csv`, `serie_N.csv`, `corpus.json` e o gráfico `comparacoes_vs_N.png`. Sem `matplotlib`, o script grava os CSVs e avisa que o gráfico não foi gerado.

## O que ficou de fora

Esta versão não implementa algumas funcionalidades, pois não consegui pensar em como implementar da melhor forma. A lista está na seção 9 do relatório.
