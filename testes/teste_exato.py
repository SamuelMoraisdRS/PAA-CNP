"""
Teste de correcao do algoritmo exato (PD em arvores) contra forca bruta.

Para arvores aleatorias pequenas e todos os K de 0 a n, verifica que:
    1. o valor otimo da PD e igual ao minimo encontrado por forca bruta
       (todas as combinacoes de K vertices);
    2. o conjunto reconstruido tem exatamente K vertices distintos;
    3. f_function(conjunto reconstruido) e igual ao valor otimo da PD.

Uso (a partir da raiz do projeto):
    python3 testes/teste_exato.py [num_arvores] [n_maximo] [semente]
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


def arvore_aleatoria(n: int, rng: random.Random) -> Graph:
    """Arvore aleatoria com rotulos embaralhados (formatos variados: caminhos, estrelas...)."""
    adj = [[] for _ in range(n)]
    for v in range(1, n):
        u = rng.randrange(v)
        adj[u].append(v)
        adj[v].append(u)
    perm = list(range(n))
    rng.shuffle(perm)
    adj_perm = [[] for _ in range(n)]
    for u in range(n):
        for w in adj[u]:
            adj_perm[perm[u]].append(perm[w])
    return Graph.from_adj_list(adj_perm)


def main() -> None:
    num_arvores = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    n_max = int(sys.argv[2]) if len(sys.argv) > 2 else 11
    semente = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    rng = random.Random(semente)

    casos = falhas = 0
    for _ in range(num_arvores):
        n = rng.randint(1, n_max)
        g = arvore_aleatoria(n, rng)
        arvore = Arvore(g)
        for K in range(n + 1):
            casos += 1
            forca_bruta = min(
                f_function(g, set(S)) for S in itertools.combinations(range(n), K)
            )
            valor, removidos = dp_cnp(arvore, K)
            erros = []
            if valor != forca_bruta:
                erros.append(f"valor PD={valor} != forca bruta={forca_bruta}")
            if len(set(removidos)) != K:
                erros.append(f"|removidos|={len(set(removidos))} != K")
            elif f_function(g, set(removidos)) != valor:
                erros.append(f"f(removidos)={f_function(g, set(removidos))} != {valor}")
            if erros:
                falhas += 1
                if falhas <= 10:
                    print(f"FALHA n={n} K={K} adj={g.adj_list}: {'; '.join(erros)}")

    print(f"{casos} casos testados, {falhas} falhas")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
