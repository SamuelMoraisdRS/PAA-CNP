import time
import random
import math

from f_function import componentes, f_function
from graph import Graph

from .greedy2_dfs import evaluate_all, greedy2_dfs


def vizinhanca_N1(grafo: Graph, s: set[int], K: int) -> tuple[int, int, int]:
    """Vizinhanca N1 de  Aringhieri et al. (2016)"""
    melhor_u, melhor_v, melhor_f = None, None, f_function(grafo, s)
    for u in s:
        s_sem_u = s - {u}
        # aproveita o evaluate_all para avaliar o
        valores = evaluate_all(grafo, s_sem_u)
        for v in range(grafo.num_vertices()):
            if valores[v] is not None and valores[v] < melhor_f:
                melhor_f = valores[v]
                melhor_u, melhor_v = u, v

    return melhor_u, melhor_v, melhor_f


def busca_local(grafo: Graph, s: set[int], K: int) -> set[int]:
    """Busca local com melhor melhoria"""
    while True:
        u, v, f_novo = vizinhanca_N1(grafo, s, K)
        if u is None:  # nenhum movimento melhora
            return s
        s = (s - {u}) | {v}


def vertex_cover_aleatorio(grafo, vertices, rng=None):
    """
    Cobertura de vértices aleatoria para a perturbacao. baseada em Arienghi et al
    """

    # NOTE : Faz o set do random com a seed. Na chamada do experimento, tem que ser passada
    if rng is None:
        rng = random

    vertices = list(vertices)
    # aleatoriza a ordem de adicoa na cobertura
    rng.shuffle(vertices)
    vertices_set = set(vertices)

    # vertices na cobertura
    cobertos = set()
    # arestas que ja foram cobertas
    aresta_coberta = set()  # arestas {v,w} já cobertas (armazena (min,max))

    cobertura = set()
    for v in vertices:
        # v ainda tem alguma aresta não coberta?
        tem_aresta_livre = any(
            (min(v, w), max(v, w)) not in aresta_coberta
            for w in grafo.adj_list[v]
            if w in vertices_set
        )
        if not tem_aresta_livre:
            continue
        cobertura.add(v)
        for w in grafo.adj_list[v]:
            if w in vertices_set:
                aresta_coberta.add((min(v, w), max(v, w)))

    return cobertura


def argmin_remocao(grafo: Graph, S: set[int]) -> int:
    melhor_u = None
    melhor_f = math.inf
    for u in S:
        f_sem_u = f_function(grafo, S - {u})
        if f_sem_u < melhor_f:
            melhor_f = f_sem_u
            melhor_u = u
    return melhor_u


def perturbacao(grafo: Graph, s: set[int], K: int) -> set[int]:
    s_novo = set(s)
    comps = componentes(grafo, s_novo)
    maior = max(comps, key=len)
    cobertura = vertex_cover_aleatorio(grafo, maior)
    s_novo |= cobertura
    while len(s_novo) > K:
        u = argmin_remocao(grafo, s_novo)  # greedy rule 1
        s_novo.remove(u)
    return s_novo


def ils(grafo: Graph, K: int, max_sem_melhora: int = 50, tempo_limite: int = None):
    #  NOTE : Usando o tempo limite de Zhou et al.
    if not tempo_limite:
        tempo_limite = 3600

    s = greedy2_dfs(grafo, K)
    s = busca_local(grafo, s, K)
    s_best = set(s)
    f_best = f_function(grafo, s_best)
    t0 = time.time()
    sem_melhora = 0
    while (time.time() - t0 < tempo_limite) and (sem_melhora < max_sem_melhora):
        s_pert = perturbacao(grafo, s, K)
        s_local = busca_local(grafo, s_pert, K)
        f_local = f_function(grafo, s_local)
        if f_local <= f_function(grafo, s):
            s = s_local
            if f_local < f_best:
                s_best = set(s)
                f_best = f_local
                sem_melhora = 0
            else:
                sem_melhora += 1
        else:
            sem_melhora += 1
    return s_best
