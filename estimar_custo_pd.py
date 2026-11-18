"""
Estima o custo do algoritmo exato (algorithms/exato.py) em cada arvore, sem executa-lo.

Conta quantas vezes o laco mais interno da PD (o laco em p das fusoes, Eq. 6) e
executado, seguindo os mesmos limites de laco do codigo. E um limite superior: as
iteracoes puladas por 'continue' em estados inviaveis tambem sao contadas.
Mostra que o tempo depende do formato da arvore, e nao so de n e K.

Se o CSV do benchmark existir, mostra tambem o tempo medido e as iteracoes por segundo.

Uso (a partir da raiz do projeto):
    python3 estimar_custo_pd.py [alpha]            (padrao: alpha = 1.0)
"""

from __future__ import annotations

import csv
import math
import os
import re
import sys

from graph import Graph
from arvore import Arvore

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCIAS = os.path.join(BASE_DIR, "instancias-exato")
CSV_BENCHMARK = os.path.join(BASE_DIR, "resultados", "benchmark_exato.csv")


def iteracoes_laco_interno(T: Arvore, K: int) -> int:
    """Numero de iteracoes do laco em p, somado sobre todas as fusoes (filhos a_i, i < s)."""
    n = len(T.pos_ordem)
    tamanhos = [0] * n
    total = 0
    for v in T.pos_ordem:
        filhos = T.filhos[v]
        if not filhos:
            tamanhos[v] = 1
            continue
        t = 1 + tamanhos[filhos[-1]]  # caso base: v + ultimo filho
        for a in reversed(filhos[:-1]):
            s = tamanhos[a]
            N = t + s
            # m = 0: q em [0, min(k-1, s)] e p em [0, s]
            total += sum(min(k, s + 1) for k in range(K + 1)) * (s + 1)
            # m >= 1: q em [0, min(k, s)] e p em [0, min(m-1, s)]
            total += sum(min(m, s + 1) for m in range(1, N + 1)) * sum(
                min(k, s) + 1 for k in range(K + 1)
            )
            t = N
        tamanhos[v] = t
    return total


def tempos_medidos(alpha: float) -> dict[str, float]:
    tempos = {}
    if os.path.exists(CSV_BENCHMARK):
        with open(CSV_BENCHMARK, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if abs(float(r["alpha"]) - alpha) < 1e-9 and r["status_exato"] == "OK":
                    tempos[r["instancia"]] = float(r["tempo_exato_s"])
    return tempos


def main() -> None:
    alpha = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
    tempos = tempos_medidos(alpha)
    nomes = sorted(
        (f[:-4] for f in os.listdir(INSTANCIAS) if re.match(r"^n_\d+\.txt$", f)),
        key=lambda s: int(s[2:]),
    )
    print(f"alpha = {alpha}  (K = floor(alpha * n / 2))")
    print(f"{'instancia':<10} {'n':>5} {'K':>5} {'iteracoes (milhoes)':>20} {'tempo (s)':>10} {'iter/s (milhoes)':>17}")
    for nome in nomes:
        T = Arvore(Graph(os.path.join(INSTANCIAS, nome + ".txt")))
        n = len(T.pos_ordem)
        K = math.floor(round(alpha * n / 2, 9))
        it = iteracoes_laco_interno(T, K) / 1e6
        if nome in tempos:
            t = tempos[nome]
            print(f"{nome:<10} {n:>5} {K:>5} {it:>20.1f} {t:>10.1f} {it / t:>17.1f}")
        else:
            print(f"{nome:<10} {n:>5} {K:>5} {it:>20.1f} {'-':>10} {'-':>17}")


if __name__ == "__main__":
    main()
