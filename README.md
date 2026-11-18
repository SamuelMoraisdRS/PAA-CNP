# Problema dos Nós Críticos (CNP) — greedy2 e algoritmo exato

Trabalhos da disciplina de PAA.
Autores: **Leonardo Machado Moreira** e **Samuel Morais da Rocha e Silva**.

Implementação em Python, sem bibliotecas externas, de:

- **Trabalho 1** — a heurística gulosa construtiva *greedy2* (Addis et al.), em
  duas versões: uma ingênua, que recalcula a função objetivo do zero para cada
  candidato, e uma rápida, baseada em busca em profundidade e pontos de
  articulação (Ventresca e Aleman, 2015).
- **Trabalho 2** — um **algoritmo exato** por programação dinâmica para o CNP
  em **árvores** (Di Summa et al., 2011), que devolve o valor ótimo e o
  conjunto de vértices removidos, e a comparação dele com o greedy2.

---

## Estrutura

| Arquivo / pasta | Conteúdo |
|---|---|
| `main.py` | Interface: escolhe a instância, K e o algoritmo; mostra e salva o relatório. |
| `benchmark.py` | Experimento do trabalho 2: exato × greedy2 × greedy2 DFS nas árvores. |
| `algorithms/exato.py` | Algoritmo exato (PD em árvores, com reconstrução da solução). |
| `algorithms/greedy2.py`, `algorithms/greedy2_dfs.py` | Gulosos do trabalho 1. |
| `gerador_instancias_exato.py` | Gerador das árvores aleatórias usadas no trabalho 2. |
| `testes/teste_exato.py` | Confere o exato contra força bruta em árvores pequenas. |
| `estimar_custo_pd.py` | Conta as iterações da PD em cada árvore, sem executá-la (`python3 estimar_custo_pd.py [alpha]`). |
| `Ventresca/` | Instâncias da literatura (as 4 Barabási-Albert são árvores). |
| `instancias-exato/` | Árvores geradas para o trabalho 2. |
| `resultados/` | Relatórios e tabelas gerados. |
| `relatorio/trabalho1/`, `PAA_CNP.pdf` | Relatório do trabalho 1 (LaTeX, em `template-latex/`, e o PDF). |
| `relatorio/trabalho2/` | Relatório do trabalho 2 (LaTeX, pronto para compilar: `.tex`, `.bib`, `.sty` e `.bst`). |

---

## Como executar

### 1. Verifique o Python

É preciso ter o **Python 3.8 ou mais recente**. Nenhuma biblioteca externa é
necessária. Para conferir a versão instalada:

```bash
python3 --version
```

> **Windows:** o comando costuma ser `python` em vez de `python3`. Isso vale
> para todos os comandos abaixo. O limite de tempo (`--timeout`) do
> `benchmark.py` só funciona em Linux/macOS.

### 2. Entre na pasta do projeto

```bash
cd PAA-CNP
```

Todos os comandos abaixo supõem que você está nessa pasta.

### 3. Interface: rodar uma instância

```bash
python3 main.py
```

Aparece o menu com as instâncias disponíveis e o K padrão de cada uma:

```
======================================================================
PROBLEMA DOS NÓS CRÍTICOS (CNP) — greedy2 e exato (PD em árvores)
======================================================================
Instâncias disponíveis:
   1) BarabasiAlbert_n500m1      K=50    (Ventresca)
   ...
  17) exemplo7                   K=2     (testes)
  18) arvore_exemplo             K=1     (instancias-exato)
  19) n_100                      K=10    (instancias-exato)
  ...
  32) n_2500                     K=250   (instancias-exato)
   T) Rodar todas as instâncias de Ventresca (gera a tabela; o exato roda só nas árvores)
   S) Sair
Escolha uma opção:
```

| Digite | O que acontece |
|---|---|
| o número de uma instância | Roda essa instância. O programa pergunta K (Enter usa o padrão) e o algoritmo. |
| **T** | Roda as instâncias de Ventresca com o K da literatura e gera a tabela. Com o exato, roda só nas 4 que são árvores (Barabási-Albert). |
| **S** | Sai do programa. |

**K padrão:** nas instâncias de Ventresca, o K da Tabela IV de Zhou et al.
(2019); nas árvores de `instancias-exato/`, K = ⌊0,2 · n / 2⌋.

**Algoritmos:** se o grafo for uma árvore, o menu oferece **1** = exato
(padrão), **2** = greedy2 rápido e **3** = greedy2 ingênuo. Nos demais grafos,
o exato não se aplica e o menu oferece só os dois gulosos.

#### Exemplo: algoritmo exato

Escolhendo a árvore `n_100` (opção **19**) e apertando Enter nas duas perguntas:

```
Escolha uma opção: 19
Valor de K (0 a 100) [Enter = 10]:
Algoritmo:
  1) Exato (programação dinâmica em árvores; garante o ótimo)
  2) greedy2 rápido (DFS + pontos de articulação)
  3) greedy2 ingênuo (recalcula f do zero; lento nas instâncias grandes)
Escolha [Enter = 1]:

Executando...

======================================================================
RELATÓRIO DO EXPERIMENTO — Problema dos Nós Críticos (CNP)
======================================================================
Instância ................ n_100
Arquivo .................. instancias-exato/n_100.txt
Vértices (n) ............. 100
Arestas (m) .............. 99
K (máx. de remoções) ..... 10
Algoritmo ................ Exato: programação dinâmica em árvores (Di Summa et al.)
Tempo de execução ........ 0.030 s
f(G) sem remoções ........ 4950
f(G\R) obtido ............ 174
Melhor valor conhecido ... —
Gap para o melhor ........ —

MELHOR SOLUÇÃO ENCONTRADA
|R| ...................... 10
f(G\R) ................... 174
R (ordenado):
  5 10 20 43 48 75 81 89 94 97
Ótimo garantido: a PD examina implicitamente todas as soluções.
======================================================================
Relatório completo salvo em: resultados/n_100_exato.txt
```

O valor de `f(G\R)` é sempre recalculado a partir do conjunto R, para conferir
o resultado. Nas instâncias Barabási-Albert, o relatório compara o ótimo com o
melhor valor conhecido da literatura.

> **Tempo do exato:** cresce rápido com n e K e depende do formato da árvore.
> Numa CPU Intel i7-11850H: `n_100` com K=10 leva 0,02 s; `BarabasiAlbert_n500m1`
> com K=50, cerca de 11 s; `n_1000` com K=500, cerca de 75 min; e
> `BarabasiAlbert_n5000m1` com K=150, cerca de 5,6 h.

### 4. Benchmark do trabalho 2 (exato × gulosos)

```bash
python3 benchmark.py --timeout 0
```

Para cada árvore de `instancias-exato/` (por padrão n = 100, 200, …, 1000) e
cada α ∈ {0,2; 0,4; 0,6; 0,8; 1,0}, usa K = ⌊α · n / 2⌋ e roda o exato, o
greedy2 ingênuo e o greedy2 DFS. Mostra o progresso na tela e grava:

- `resultados/benchmark_exato.csv`: uma linha por (instância, α), com f, tempo
  e status de cada algoritmo e o gap de cada guloso em relação ao ótimo;
- `resultados/benchmark_exato.txt`: a tabela formatada, a plataforma de teste
  (CPU, RAM, versão do Python) e um resumo estatístico.

A solução do exato é conferida em todas as execuções: o conjunto reconstruído
precisa ter K vértices e `f(G\R)` precisa ser igual ao valor ótimo.

**Se os arquivos de saída já existirem, eles não são apagados:** o resultado
vai para um arquivo novo, com a data e a hora no nome. Para continuar uma
execução anterior, use `--retomar`; para substituí-la, `--sobrescrever`.

| Parâmetro | Significado |
|---|---|
| `--sizes 100 200 …` | Tamanhos n a rodar (padrão: 100 a 1000, de 100 em 100). |
| `--instances n_900 n_1000` | Instâncias específicas, pelo nome. |
| `--all-instances` | Todas as instâncias da pasta. |
| `--min-n`, `--max-n` | Filtra por tamanho. |
| `--alphas 0.2 0.4 …` | Valores de α (padrão: 0.2 0.4 0.6 0.8 1.0). |
| `--algorithms exato greedy2 greedy2_dfs` | Algoritmos a rodar (padrão: os três). |
| `--timeout S` | Limite por execução, em segundos (padrão: 300; `0` = sem limite). |
| `--sementes 42 1 2 …` | Sementes das árvores (padrão: 42, os arquivos `n_<n>.txt`). |
| `--retomar` | Mantém o que já foi concluído no CSV e roda só o que falta. |
| `--sobrescrever` | Substitui os arquivos de saída existentes. |
| `--output-csv`, `--output-txt` | Outros nomes para os arquivos de saída. |
| `--instances-dir` | Outra pasta de instâncias. |

Exemplos:

```bash
# continuar o benchmark padrão, rodando só o que ainda falta
python3 benchmark.py --timeout 0 --retomar

# instâncias grandes só com α = 0,2, com limite de 2 h por execução
python3 benchmark.py --sizes 1500 2000 2500 --alphas 0.2 --timeout 7200 \
    --output-csv resultados/benchmark_grandes.csv --output-txt resultados/benchmark_grandes.txt
```

#### Várias árvores por tamanho (sementes)

```bash
# 1. gera 4 árvores extras por tamanho (arquivos n_<n>_s<semente>.txt)
python3 gerador_instancias_exato.py --tamanhos 100 200 300 400 500 --sementes 1 2 3 4

# 2. roda o benchmark com as 5 árvores de cada tamanho
python3 benchmark.py --timeout 0 --sizes 100 200 300 400 500 --sementes 42 1 2 3 4 \
    --output-csv resultados/benchmark_sementes.csv --output-txt resultados/benchmark_sementes.txt
```

Com mais de uma árvore por tamanho, o TXT ganha uma tabela com média ± desvio
padrão do tempo do exato e do gap dos gulosos, por (n, α).

### 5. Gerador de instâncias

```bash
python3 gerador_instancias_exato.py
```

Gera árvores rotuladas uniformemente aleatórias: sorteia uma sequência de
Prüfer com `random.Random(semente)` e a decodifica na árvore correspondente.
Com a semente padrão (42), recria exatamente os arquivos de
`instancias-exato/` (arquivos já existentes são pulados; use `--sobrescrever`
para regravá-los). Parâmetros: `--tamanhos`, `--sementes`, `--saida`,
`--sobrescrever`.

O formato dos arquivos é o mesmo das instâncias de Ventresca: a primeira linha
tem n, e cada linha seguinte tem `vértice : vizinhos`.

### 6. Teste de correção do exato

```bash
python3 testes/teste_exato.py
```

Compara o exato com força bruta em 300 árvores aleatórias com até 11 vértices,
para todos os K de 0 a n (cerca de 2.000 casos). Confere o valor ótimo, o
tamanho do conjunto removido e se `f(G\R)` desse conjunto é igual ao ótimo.
Parâmetros opcionais: `python3 testes/teste_exato.py <num_arvores> <n_max> <semente>`.

Para rodar o exato direto em um arquivo, sem o menu:

```bash
python3 -m algorithms.exato instancias-exato/n_100.txt 10
```

### 7. Arquivos de resultados

Tudo o que aparece na tela também é salvo em `resultados/`:

- `<instancia>_<algoritmo>.txt`: relatório de uma execução feita pelo
  `main.py` (instância, n, m, K, algoritmo, tempo, f(G \ R), melhor valor
  conhecido, gap e o conjunto R). Nos gulosos, inclui no final a evolução de f
  a cada vértice removido. `<algoritmo>` é `exato`, `dfs` ou `ingenuo`.
- `tabela_<algoritmo>.csv`: tabela gerada pela opção **T** do menu.
- `benchmark_exato.csv` / `benchmark_exato.txt`: saída do `benchmark.py`.
