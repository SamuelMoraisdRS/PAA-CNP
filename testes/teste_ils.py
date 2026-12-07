"""
Teste de consistencia do ILS (algorithms/ils.py).

Em grafos aleatorios pequenos (gerais e arvores), para varios valores de K, verifica que:
    1. a solucao tem exatamente K vertices distintos (ou menos, se f ja for 0);
    2. o f informado e igual a f_function(solucao);
    3. o ILS nunca e pior que o Greedy2, sua solucao inicial;
    4. o ILS nunca e melhor que o otimo (forca bruta nos grafos gerais, algoritmo
       exato do trabalho 2 nas arvores);
e conta em quantos casos o ILS encontrou o otimo.

Uso (a partir da raiz do projeto):
    python3 testes/teste_ils.py [num_grafos] [n_maximo] [semente]
"""

from __future__ import annotations

import itertools
import os
import random
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from graph import Graph
from arvore import Arvore
from f_function import f_function
from algorithms.exato import dp_cnp
from algorithms.greedy2_dfs import greedy2_dfs
from algorithms.ils import ils


def grafo_aleatorio(n: int, rng: random.Random, arvore: bool) -> Graph:
    adj = [[] for _ in range(n)]
    for v in range(1, n):  # arvore aleatoria (garante conexidade)
        u = rng.randrange(v)
        adj[u].append(v)
        adj[v].append(u)
    if not arvore:  # arestas extras: grafo geral com ciclos
        for _ in range(rng.randint(0, 2 * n)):
            a, b = rng.randrange(n), rng.randrange(n)
            if a != b and b not in adj[a]:
                adj[a].append(b)
                adj[b].append(a)
    return Graph.from_adj_list(adj)


def otimo(g: Graph, K: int, arvore: bool) -> int:
    if arvore:
        return dp_cnp(Arvore(g), K)[0]
    n = g.num_vertices()
    return min(f_function(g, set(S)) for S in itertools.combinations(range(n), K))


def main() -> None:
    num_grafos = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    n_max = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    semente = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    rng = random.Random(semente)

    casos = falhas = acertos = 0
    for i in range(num_grafos):
        arvore = i % 2 == 0
        n = rng.randint(3, n_max)
        g = grafo_aleatorio(n, rng, arvore)
        for K in range(1, n):
            casos += 1
            S, f_ils, _, _ = ils(g, K, max_sem_melhora=20, tempo_limite=2, rng=random.Random(rng.randrange(10**6)))
            f_greedy = f_function(g, set(greedy2_dfs(g, K)[0]))
            f_otimo = otimo(g, K, arvore)
            erros = []
            if len(S) > K or (len(S) < K and f_ils != 0):
                erros.append(f"|S|={len(S)}, K={K}, f={f_ils}")
            if f_function(g, S) != f_ils:
                erros.append(f"f informado {f_ils} != recalculado {f_function(g, S)}")
            if f_ils > f_greedy:
                erros.append(f"ILS ({f_ils}) pior que o Greedy2 ({f_greedy})")
            if f_ils < f_otimo:
                erros.append(f"ILS ({f_ils}) melhor que o otimo ({f_otimo})")
            acertos += f_ils == f_otimo
            if erros:
                falhas += 1
                if falhas <= 10:
                    tipo = "arvore" if arvore else "geral"
                    print(f"FALHA ({tipo}) n={n} K={K}: {'; '.join(erros)}")

    print(f"{casos} casos testados, {falhas} falhas; ILS encontrou o otimo em "
          f"{acertos} ({100 * acertos / casos:.1f}%)")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
