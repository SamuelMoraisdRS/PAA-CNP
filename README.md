# Problema dos Nós Críticos (CNP) — greedy2, algoritmo exato e ILS

Trabalhos da disciplina de PAA.
Autores: **Leonardo Machado Moreira** e **Samuel Morais da Rocha e Silva**.

Implementação em Python:

- **Trabalho 1** — a heurística gulosa construtiva greedy2 (Addis et al.), em
  duas versões: uma ingênua, que recalcula a função objetivo do zero para cada
  candidato, e uma rápida, baseada em busca em profundidade e pontos de
  articulação (Ventresca e Aleman, 2015).
- **Trabalho 2** — um algoritmo exato por programação dinâmica para o CNP
  em árvores (Di Summa et al., 2011), que devolve o valor ótimo e o
  conjunto de vértices removidos, e a comparação dele com o greedy2.
- **Trabalho 3** — a meta-heurística **Iterated Local Search (ILS)**, que parte da
  solução do greedy2, faz busca local por primeira melhoria na vizinhança de trocas
  N1 (Aringhieri et al., 2016) e perturba a solução com uma cobertura de vértices
  aleatória do maior componente, reparada pela regra gulosa 1 (Addis et al., 2016).


## Como executar

### 1. Verifique o Python e instale as dependências

É preciso ter o **Python 3.8 ou mais recente**. Para conferir a versão instalada:

```bash
python3 --version
```

Os algoritmos, a interface (`main.py`), os testes e o `ajuste_ils.py` usam só a
biblioteca padrão. As dependências do `requirements.txt` são usadas apenas pelo
`benchmark_ils.py` (pandas) e pelo `gerador_instancias_exato.py` (networkx).
Para instalá-las num ambiente virtual, na pasta do projeto:

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Depois disso, em cada terminal novo, rode `source .venv/bin/activate` antes dos
comandos abaixo.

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
PROBLEMA DOS NÓS CRÍTICOS (CNP) — greedy2, exato (PD em árvores) e ILS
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
(padrão), **2** = greedy2 rápido, **3** = greedy2 ingênuo e **4** = ILS. Nos
demais grafos, o exato não se aplica e o menu oferece **1** = greedy2 rápido,
**2** = greedy2 ingênuo e **3** = ILS. Ao escolher o ILS, o programa pergunta a
semente e o tempo limite (Enter usa os valores padrão).

#### Exemplo: algoritmo exato

Escolhendo a árvore `n_100` (opção **19**) e apertando Enter nas duas perguntas:

```
Escolha uma opção: 19
Valor de K (0 a 100) [Enter = 10]:
Algoritmo:
  1) Exato (programação dinâmica em árvores; garante o ótimo)
  2) greedy2 rápido (DFS + pontos de articulação)
  3) greedy2 ingênuo (recalcula f do zero; lento nas instâncias grandes)
  4) ILS — Iterated Local Search (meta-heurística; pede semente e tempo)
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
cada α (consultar relatorio). Mostra o progresso na tela e grava:

- `resultados/benchmark_exato.csv`: uma linha por (instância, α), com f, tempo
  e status de cada algoritmo e o gap de cada guloso em relação ao ótimo;
- `resultados/benchmark_exato.txt`: a tabela formatada, a plataforma de teste
  (CPU, RAM, versão do Python) e um resumo estatístico.


### 5. Arquivos de resultados

Todo os outputs são salvos em `resultados/`:

- `<instancia>_<algoritmo>.txt`: relatório de uma execução feita pelo
  `main.py` (instância, n, m, K, algoritmo, tempo, f(G \ R), melhor valor
  conhecido, gap e o conjunto R). Nos gulosos, inclui no final a evolução de f
  a cada vértice removido. `<algoritmo>` é `exato`, `dfs`, `ingenuo` ou `ils`.
  No ILS, inclui também a semente, o tempo limite, o número de iterações e o
  motivo da parada.
- `tabela_<algoritmo>.csv`: tabela gerada pela opção **T** do menu.
- `benchmark_exato.csv` / `benchmark_exato.txt`: saída do `benchmark.py`.
- `ILS/`: saídas do `ajuste_ils.py` e do `benchmark_ils.py` (seção 6).

### 6. Trabalho 3: meta-heurística ILS

**Rodar uma instância (interface):** `python3 main.py`, escolher a instância, o K
e o ILS no menu. O relatório mostra os parâmetros, o número de iterações, o
motivo da parada, o valor de f e o conjunto de vértices removidos (a melhor
solução), e é salvo em `resultados/<instância>_ils.txt`.

**Teste de consistência (≈ 1 s):**

```bash
python3 testes/teste_ils.py
```

Em 1000 casos com grafos pequenos (árvores e grafos gerais), confere que a
solução tem no máximo K vértices, que o f informado está correto e que o ILS
nunca é pior que o greedy2 nem melhor que o ótimo (força bruta nos grafos
gerais, algoritmo exato nas árvores).

**Ajuste de parâmetros (≈ 16 min):**

```bash
python3 ajuste_ils.py
```

Testa `max_sem_melhora` ∈ {25, 50, 100, 200, 400} em 5 instâncias de ajuste
(BA500, ER235, FF250, WS250 e a árvore `n_500` com K = 100), com 5 execuções
de até 60 s (sementes 1000 a 1004). Escolhe o menor valor cujo gap médio fica a
no máximo 0,5 ponto percentual do melhor. Grava `resultados/ILS/ajuste.csv` e
`resultados/ILS/ajuste.txt`. O valor escolhido fica em `PARAMETROS_PADRAO`, em
`algorithms/ils.py`, e é usado pela interface e pelo benchmark.

**Benchmark (requer pandas; ≈ 8 h):**

```bash
python3 -u benchmark_ils.py | tee resultados/ILS/log_benchmark.txt
```

Não tem opções: roda 10 execuções (sementes 0 a 9) em
cada uma das 16 instâncias de Ventresca, com o K e o melhor valor conhecido (KBV)
de Zhou et al. (2019), até 600 s por execução. Para mudar isso,
edite as constantes no início do `benchmark_ils.py`. Com Ctrl+C, as execuções já
concluídas são salvas. Grava em `resultados/ILS/`:

- `ils_runs.csv`: uma linha por execução (f, gap, tempo, iterações, motivo da
  parada e o conjunto de vértices removidos);
- `ils_summary.csv`: uma linha por instância (tempo médio, melhor solução,
  média das soluções, gap de ambas para o KBV, número de execuções que
  alcançam a melhor solução e o KBV);
- `ils_benchmark.txt`: a tabela e um resumo estatístico.
