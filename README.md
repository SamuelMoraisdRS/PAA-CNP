# Problema dos Nós Críticos (CNP) — guloso greedy2

Trabalho da disciplina de PAA.
Autores: **Leonardo Machado Moreira** e **Samuel Morais da Rocha e Silva**.

Implementação em Python da heurística gulosa construtiva *greedy2* (Addis et al.)
para o Problema dos Nós Críticos, em duas versões: uma ingênua, que recalcula
a função objetivo do zero para cada candidato, e uma rápida, baseada em busca
em profundidade e pontos de articulação (Ventresca e Aleman, 2015).

---

## Como executar

### 1. Verifique o Python

É preciso ter o **Python 3.8 ou mais recente**. Nenhuma biblioteca externa é
necessária. Para conferir a
versão instalada:

```bash
python3 --version
```

> **Windows:** o comando costuma ser `python` em vez de `python3`. Isso vale
> para todos os comandos abaixo.

### 2. Entre na pasta do projeto

```bash
cd PAA_CNP
```

O programa também roda a partir de outra pasta, indicando o caminho até o
`main.py` (por exemplo, `python3 caminho/para/PAA_CNP/main.py`).

### 3. Abra a interface

```bash
python3 main.py
```

Aparece o menu com as instâncias disponíveis:

```
======================================================================
PROBLEMA DOS NÓS CRÍTICOS (CNP) — guloso greedy2
======================================================================
Instâncias disponíveis:
   1) BarabasiAlbert_n500m1      K=50    (Ventresca)
   2) BarabasiAlbert_n1000m1     K=75    (Ventresca)
  ...
  16) WattsStrogatz_n1500        K=265   (Ventresca)
  17) exemplo7                   K=2     (testes)
   T) Rodar todas as instâncias do benchmark (gera a tabela)
   S) Sair
Escolha uma opção:
```

| Digite | O que acontece |
|---|---|
| o número de uma instância | Roda essa instância. O programa pergunta o valor de K (Enter usa o K padrão do benchmark) e o algoritmo: **1** = greedy2 rápido (DFS, padrão); **2** = greedy2 ingênuo (lento nas instâncias grandes). |
| **T** | Roda as 16 instâncias do benchmark com o K padrão e gera a tabela de resultados. |
| **S** | Sai do programa. |

### 4. Exemplo: rodando uma instância

Escolhendo o grafo pequeno de exemplo (opção **17**) e apertando Enter nas
duas perguntas, para usar o K padrão e o algoritmo rápido:

```
Escolha uma opção: 17
Valor de K [Enter = 2]:
Algoritmo:
  1) greedy2 rápido (DFS + pontos de articulação)
  2) greedy2 ingênuo (recalcula f do zero; lento nas instâncias grandes)
Escolha [Enter = 1]:

Executando...

======================================================================
RELATÓRIO DO EXPERIMENTO — Problema dos Nós Críticos (CNP)
======================================================================
Instância ................ exemplo7
Arquivo .................. testes/exemplo7.txt
Vértices (n) ............. 7
Arestas (m) .............. 8
K (máx. de remoções) ..... 2
Algoritmo ................ greedy2 rápido (DFS + pontos de articulação), O(k(n+m))
Tempo de execução ........ 0.000 s
f(G) sem remoções ........ 21
f(G\R) obtido ............ 3
Melhor valor conhecido ... 2
Gap para o melhor ........ +50.00%

MELHOR SOLUÇÃO ENCONTRADA
|R| ...................... 2
f(G\R) ................... 3
R (na ordem de escolha):
  3 5
R (ordenado):
  3 5
======================================================================
Relatório completo (com a evolução de f) salvo em: resultados/exemplo7_dfs.txt
```

Depois disso o menu aparece de novo, para rodar outra instância. Digite **S**
para sair.

### 5. Veja os resultados salvos

Tudo o que aparece na tela também é salvo na pasta `resultados/`, criada
automaticamente:

- `resultados/<instancia>_<algoritmo>.txt`: o relatório do experimento, igual
  ao da tela (instância, n, m, K, algoritmo, tempo, f(G \ R) obtido, melhor
  valor conhecido, gap e a melhor solução encontrada, o conjunto R). No final,
  a evolução de f(S) a cada vértice removido.
- `resultados/tabela_<algoritmo>.csv`: tabela com todas as instâncias, gerada
  pela opção **T**.

`<algoritmo>` é `dfs` (versão rápida) ou `ingenuo` (versão ingênua).



