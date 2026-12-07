import time
import random
import math

from f_function import componentes, f_function, pairs
from graph import Graph

from .greedy2_dfs import evaluate_all, greedy2_dfs

# Parametros padrao, usados pela interface (main.py) e pelo benchmark (benchmark_ils.py).
# max_sem_melhora foi escolhido pelo ajuste de parametros (ajuste_ils.py); o tempo limite
# (600 s) mantem o benchmark (16 instancias x 10 runs) em cerca de 8 h.
PARAMETROS_PADRAO = {
    "tempo_limite": 600,
    "max_sem_melhora": 200,
}


def vizinhanca_N1(grafo: Graph, s: set[int], K: int) -> tuple[int, int, int]:
    """Vizinhanca N1 de  Aringhieri et al. (2016)"""
    melhor_u, melhor_v, melhor_f = None, None, f_function(grafo, s)
    if melhor_f == 0:
        return None, None, 0
    for u in s:
        s_sem_u = s - {u}
        # aproveita o evaluate_all para avaliar o
        valores = evaluate_all(grafo, s_sem_u)
        for v in range(grafo.num_vertices()):
            if valores[v] is not None and valores[v] < melhor_f:
                melhor_f = valores[v]
                melhor_u, melhor_v = u, v

    return melhor_u, melhor_v, melhor_f


# Tentando primeira melhoria
def busca_local(grafo, S, K, rng=None):
    melhorou = True
    while melhorou:
        melhorou = False
        f_atual = f_function(grafo, S)
        for u in list(S):  # ordem fixa ou aleatória
            S_sem_u = S - {u}
            valores = evaluate_all(grafo, S_sem_u)
            for v in range(grafo.num_vertices()):
                if valores[v] is not None and valores[v] < f_atual:
                    S = (S - {u}) | {v}
                    melhorou = True
                    break
            if melhorou:
                break
    return S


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


def remocao_gulosa(grafo: Graph, S: set[int], K: int) -> set[int]:
    """
    Mesmo resultado que repetir argmin_remocao ate |S| = K, mas sem uma BFS por candidato.

    Os componentes de G - S ficam numa estrutura union-find. Devolver u ao grafo aumenta f em
    pairs(1 + soma dos |C_i|) - soma dos pairs(|C_i|), sobre os componentes C_i vizinhos de u,
    o que custa O(grau(u)) em vez de O(n + m). Percorre S na mesma ordem e com o mesmo
    desempate (primeiro minimo) de argmin_remocao, e altera o proprio conjunto S.
    """
    n = grafo.num_vertices()
    pai = list(range(n))
    tam = [1] * n

    def raiz(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    def unir(a, b):
        ra, rb = raiz(a), raiz(b)
        if ra != rb:
            if tam[ra] < tam[rb]:
                ra, rb = rb, ra
            pai[rb] = ra
            tam[ra] += tam[rb]

    removido = [False] * n
    for v in S:
        removido[v] = True
    for v in range(n):
        if not removido[v]:
            for w in grafo.adj_list[v]:
                if w > v and not removido[w]:
                    unir(v, w)

    while len(S) > K:
        melhor_u, melhor_custo = None, math.inf
        for u in S:
            raizes = {raiz(w) for w in grafo.adj_list[u] if not removido[w]}
            custo = pairs(1 + sum(tam[r] for r in raizes)) - sum(pairs(tam[r]) for r in raizes)
            if custo < melhor_custo:
                melhor_custo, melhor_u = custo, u
        S.remove(melhor_u)
        removido[melhor_u] = False
        for w in grafo.adj_list[melhor_u]:
            if not removido[w]:
                unir(melhor_u, w)
    return S


def _swap_aleatorio(grafo, S, K, rng=None):
    if rng is None:
        import random
        rng = random.Random()

    n = grafo.num_vertices()
    if not S or len(S) >= n:
        return set(S)

    S_novo = set(S)
    u = rng.choice(list(S_novo))
    S_novo.remove(u)

    # Complemento de S (O(n))
    fora = [x for x in range(n) if x not in S]
    v = rng.choice(fora)

    S_novo.add(v)
    return S_novo

def perturbacao(grafo, S, K, rng=None):
    S_original = set(S)
    comps = componentes(grafo, S_original)
    if not comps:
        return _swap_aleatorio(grafo, S_original, K, rng)

    # Uma tentativa: fragmenta o maior componente
    maior = max(comps, key=len)
    cobertura = vertex_cover_aleatorio(grafo, maior, rng=rng)
    S_novo = S_original | cobertura
    # greedy rule 1: equivale a remover argmin_remocao(grafo, S_novo) ate |S_novo| = K
    remocao_gulosa(grafo, S_novo, K)

    # Se a perturbação "desfez" a si mesma, força uma troca
    if S_novo == S_original:
        return _swap_aleatorio(grafo, S_original, K, rng)
    return S_novo


def ils(
    grafo: Graph,
    K: int,
    max_sem_melhora: int = 50,
    tempo_limite: int = None,
    rng=None,
):
    #  NOTE : Usando o tempo limite de Zhou et al.
    if not tempo_limite:
        tempo_limite = 3600

    t0 = time.time()
    order, _ = greedy2_dfs(grafo, K)
    s = set(order)
    s = busca_local(grafo, s, K)
    s_best = set(s)
    f_best = f_function(grafo, s_best)
    f_s = f_best
    sem_melhora = 0
    n_iter = 0
    while (
        f_best > 0
        and (time.time() - t0 < tempo_limite)
        and (sem_melhora < max_sem_melhora)
    ):
        n_iter += 1
        s_pert = perturbacao(grafo, s, K, rng=rng)
        s_local = busca_local(grafo, s_pert, K)
        f_local = f_function(grafo, s_local)
        if f_local <= f_s:
            s = s_local
            f_s = f_local
            if f_local < f_best:
                s_best = set(s)
                f_best = f_local
                sem_melhora = 0
            else:
                sem_melhora += 1
        else:
            sem_melhora += 1

    if f_best == 0 or sem_melhora >= max_sem_melhora:
        motivo = "convergencia"
    else:
        motivo = "tempo"

    return s_best, f_best, n_iter, motivo
