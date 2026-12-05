from greedy2_dfs import evaluate_all

from f_function import f_function


def vizinhanca_N1(grafo, S, K):
    """Vizinhanca N1 de  Aringhieri et al. (2016)"""
    melhor_u, melhor_v, melhor_f = None, None, f_function(grafo, S)
    for u in S:
        S_sem_u = S - {u}
        # aproveita o evaluate_all para avaliar o
        valores = evaluate_all(grafo, S_sem_u)
        for v in range(grafo.num_vertices()):
            if valores[v] is not None and valores[v] < melhor_f:
                melhor_f = valores[v]
                melhor_u, melhor_v = u, v

    return melhor_u, melhor_v, melhor

def busca_local(grafo, S, K):
    """Busca local com melhor melhoria"""
        while True:
            u, v, f_novo = vizinhanca_N1(grafo, S, K)
            if u is None:  # nenhum movimento melhora
                return S
            S = (S - {u}) | {v}_f
