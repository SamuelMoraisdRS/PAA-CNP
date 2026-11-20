"""
Algoritmo exato para o CNP em arvores: programacao dinamica (Di Summa et al., 2011).

Definicoes (T_v = subarvore enraizada em v):
    F_v(m, k) = menor numero de pares conectados dentro de T_v, removendo exatamente
                k vertices de T_v, com o componente que contem v tendo m vertices
                (m = 0 significa que v foi removido). INF se o estado e inviavel.

Os filhos a_1, ..., a_s de v sao incorporados um a um, do ultimo para o primeiro:
    G (base, Eq. 8) = v + T_{a_s}
    G <- fusao(G, T_{a_i}) para i = s-1, ..., 1     (Eq. 6)
    F_v = G                                          (Eq. 5)
A resposta e min_m F_raiz(m, K) (Eq. 9).

Reconstrucao da solucao: durante a ida, cada fusao guarda, para cada estado (m, k)
do resultado, o par (q, p) que deu o minimo -- q = vertices removidos em T_{a_i} e
p = tamanho do componente de a_i. Na volta, partindo do estado otimo da raiz,
essas escolhas dizem em que estado cada filho foi usado e se v foi removido, ate
chegar as folhas. Assim o conjunto removido sai sem recalcular nenhuma tabela.
"""

from __future__ import annotations

import math
from array import array

from arvore import Arvore

INF = math.inf


def dp_cnp(
    T: Arvore, K: int, raiz: int = 0, reconstruir: bool = True
) -> tuple[int, list[int] | None]:
    """
    Resolve o CNP de forma exata na arvore T removendo K vertices.

    Retorna (valor_otimo, removidos):
        valor_otimo -- menor numero de pares conectados apos remover K vertices;
        removidos   -- lista ordenada dos K vertices removidos numa solucao otima
                       (None se reconstruir=False).
    """
    n = len(T.pos_ordem)
    if not 0 <= K <= n:
        raise ValueError(f"K deve estar entre 0 e n={n} (recebido K={K})")

    W = K + 1  # numero de colunas da tabela de PD (k = 0..K)

    # == Tabelas da PD
    # F[v][m][k] = F_v(m, k). A tabela de um filho e liberada assim que ele e
    # incorporado ao pai, pois nao e mais usada (o pai ja incorpora o o minimo de caminhos
    # e a reconstrucao usa so as escolhas).
    F = [None] * n
    # tamanhos das subarvores
    tamanhos = [0] * n

    # == Escolhas para a reconstrucao (guardadas na ida)
    # escolhas[v] e uma lista alinhada com T.filhos[v]:
    #   escolhas[v][i], i < s-1 -> fusao com o filho a_i: vetor plano indexado por
    #                              m*W + k, com o par (q, p) codificado como
    #                              q * (|T_{a_i}| + 1) + p  (-1 = estado inviavel)
    #   escolhas[v][s-1]        -> caso base com o ultimo filho a_s: para m = 0
    #                              (v removido), o p de a_s que deu o minimo, por k.
    #                              Para m > 0 a escolha e fixa (p = m-1).
    escolhas = [None] * n if reconstruir else None

    for v in T.pos_ordem:
        filhos = T.filhos[v]

        # = Caso base das folhas (Eq. 7)
        if not filhos:
            # m = 0 (folha removida, k = 1) ou m = 1 (folha mantida, k = 0)
            F_v = [[INF] * W for _ in range(2)]
            if K >= 1:
                F_v[0][1] = 0
            F_v[1][0] = 0
            F[v] = F_v
            tamanhos[v] = 1
            continue

        tabelas = [None] * len(filhos) if reconstruir else None

        # = Caso base do filho mais a direita (Eq. 8)
        # G representa G_{a_s}, definido com T_{a_s, s} = v + T_{a_s}
        a_s = filhos[-1]
        F_as = F[a_s]
        tamanho_as = tamanhos[a_s]
        tamanho_atual = 1 + tamanho_as

        G = [[INF] * W for _ in range(tamanho_atual + 1)]

        # m = 0 e k > 0 (v removido): min_p F_{a_s}(p, k-1)
        # G[0][0] permanece INF
        if reconstruir:
            esc_base = array("i", [-1]) * W
        for k in range(1, W):
            melhor = INF
            arg_p = -1
            for p in range(tamanho_as + 1):
                if F_as[p][k - 1] < melhor:
                    melhor = F_as[p][k - 1]
                    arg_p = p
            G[0][k] = melhor
            if reconstruir:
                esc_base[k] = arg_p

        # m > 0 (v mantido): F_{a_s}(m-1, k) + (m-1)
        # o componente de a_s (tamanho m-1) se junta a v e ganha m-1 novos pares
        for m in range(1, tamanho_atual + 1):
            linha_as = F_as[m - 1]
            linha_G = G[m]
            for k in range(W):
                val = linha_as[k]
                if val != INF:  # F invalido (k > tamanho, por exemplo)
                    linha_G[k] = val + (m - 1)

        if reconstruir:
            tabelas[-1] = esc_base
        F[a_s] = None

        # = Incorpora os demais filhos (Eq. 6)
        # do penultimo filho ate o primeiro (o ultimo filho e o caso base)
        for idx in range(len(filhos) - 2, -1, -1):
            a_i = filhos[idx]
            F_ai = F[a_i]
            tamanho_ai = tamanhos[a_i]
            novo_tamanho = tamanho_atual + tamanho_ai
            base_cod = tamanho_ai + 1  # para codificar o par (q, p)

            G_new = [[INF] * W for _ in range(novo_tamanho + 1)]
            if reconstruir:
                esc = array("i", [-1]) * ((novo_tamanho + 1) * W)

            for m in range(novo_tamanho + 1):
                for k in range(W):
                    melhor = INF
                    arg_q = arg_p = -1

                    if m == 0:  # v removido: componentes de v e de a_i nao se juntam
                        for q in range(k):
                            if q > tamanho_ai:
                                break
                            if G[0][k - q] == INF:
                                continue
                            for p in range(tamanho_ai + 1):
                                if F_ai[p][q] == INF:
                                    continue
                                val = F_ai[p][q] + G[0][k - q]
                                if val < melhor:
                                    melhor = val
                                    arg_q = q
                                    arg_p = p
                    else:  # v mantido: o componente de a_i (tamanho p) se junta ao de v
                        for q in range(k + 1):
                            if q > tamanho_ai:
                                break
                            for p in range(min(m, tamanho_ai + 1)):
                                if F_ai[p][q] == INF:
                                    continue
                                m_rest = m - p
                                if m_rest < 1 or m_rest > tamanho_atual:
                                    continue
                                if G[m_rest][k - q] == INF:
                                    continue
                                # p * m_rest = pares novos entre os dois componentes
                                val = F_ai[p][q] + G[m_rest][k - q] + p * m_rest
                                if val < melhor:
                                    melhor = val
                                    arg_q = q
                                    arg_p = p

                    G_new[m][k] = melhor
                    if reconstruir and melhor != INF:
                        esc[m * W + k] = arg_q * base_cod + arg_p

            if reconstruir:
                tabelas[idx] = esc
            F[a_i] = None
            G = G_new
            tamanho_atual = novo_tamanho

        # Atualiza F_v (Eq. 5)
        F[v] = G
        tamanhos[v] = tamanho_atual
        if reconstruir:
            escolhas[v] = tabelas

    # Minimo de pares conectados na raiz (Eq. 9)
    F_r = F[raiz]
    m_otimo = min(range(len(F_r)), key=lambda m: F_r[m][K])
    valor = F_r[m_otimo][K]

    if not reconstruir:
        return valor, None
    return valor, _reconstruir(T, escolhas, tamanhos, W, raiz, m_otimo, K)


def _reconstruir(
    T: Arvore,
    escolhas: list,
    tamanhos: list[int],
    W: int,
    raiz: int,
    m_raiz: int,
    K: int,
) -> list[int]:
    """
    Desce da raiz ate as folhas seguindo as escolhas guardadas na ida.
    Cada item da pilha e um estado (v, m, k) usado na solucao otima.
    Pilha explicita (sem recursao) para nao estourar o limite em arvores profundas.
    """
    removidos = []
    pilha = [(raiz, m_raiz, K)]

    while pilha:
        v, m, k = pilha.pop()
        filhos = T.filhos[v]

        if not filhos:  # folha: m = 0 <=> removida
            if m == 0:
                removidos.append(v)
            continue

        tabelas = escolhas[v]

        # Desfaz as fusoes na ordem inversa da ida: a_1 foi o ultimo a ser incorporado
        for idx in range(len(filhos) - 1):
            a_i = filhos[idx]
            cod = tabelas[idx][m * W + k]
            q, p = divmod(cod, tamanhos[a_i] + 1)
            pilha.append((a_i, p, q))  # a_i usado no estado (p, q)
            if m > 0:
                m -= p  # o componente de v tinha m - p vertices antes desta fusao
            k -= q

        # Caso base: v + T_{a_s}
        a_s = filhos[-1]
        if m == 0:  # v removido
            removidos.append(v)
            pilha.append((a_s, tabelas[-1][k], k - 1))
        else:  # v mantido: o componente de a_s tinha m - 1 vertices
            pilha.append((a_s, m - 1, k))

    removidos.sort()
    return removidos


if __name__ == "__main__":
    # Demonstracao rapida. Rodar a partir da raiz do projeto:
    #   python3 -m algorithms.exato [arquivo] [K]
    import sys

    from graph import Graph
    from f_function import f_function

    caminho = sys.argv[1] if len(sys.argv) > 1 else "instancias-exato/arvore_exemplo.txt"
    K = int(sys.argv[2]) if len(sys.argv) > 2 else 1

    grafo = Graph(caminho)
    valor, removidos = dp_cnp(Arvore(grafo), K)
    print(f"Instancia: {caminho} (n={grafo.num_vertices()}), K={K}")
    print(f"f otimo: {valor}")
    print(f"Removidos: {removidos}")
    print(f"Conferencia f_function(removidos): {f_function(grafo, set(removidos))}")
