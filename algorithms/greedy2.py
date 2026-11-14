"""
Implementacao do algoritmo 'greedy2', definido por Addis et al.

Esta e a versao ingenua: cada vertice candidato a remocao 'i' eh avaliado recalculando a funcao 'f', com f(S U {i}).
Cada iteracao tem complexidade temporal O(n(n+m)), com a execucao completa custando O(kn(n+m))

A implementacao retorna duas listas: a lista dos K vertices escolhidos para a remocao (order), na ordem de escolha; e
o valor de 'f' computado a cada passo (history).
"""

# Allows annotations like set[int] on Python < 3.9
from __future__ import annotations

from graph import Graph

from f_function import f_function

import math


def greedy2(graph: Graph, k: int) -> tuple[list[int], list[int]]:
    S = set()
    order = []
    history = []
    # guarda para o caso k > |V|
    k = min(k, graph.num_vertices())
    while len(S) < k:
        critical_node = None
        # menor valor encontrado para a funcao objetivo
        lowest_f_value = math.inf
        # i = argmax (f(S) - f(S U {i})) = argmin f(S U {i})
        for i in range(graph.num_vertices()):
            if i in S:
                continue
            # valor de f(S U {i})
            curr_f_value = f_function(graph, S | {i})
            if curr_f_value < lowest_f_value:
                lowest_f_value = curr_f_value
                critical_node = i

        S.add(critical_node)
        order.append(critical_node)
        history.append(lowest_f_value)
        # se a remocao nao  f
        if lowest_f_value == 0:
            break

    return order, history
