from __future__ import annotations
from graph import Graph
from arvore import Arvore
import math


def dp_cnp(T: Arvore, K: int, raiz: int = 0) -> int:
    G = None
    n = len(T.pos_ordem)

    # == Tabelas da PD
    # tabela com F_v(m,k) para todo v de G. F_v: minimo de caminhos (pairwise connectivity) na subarvore
    # enraizada em v
    F = [None] * n  # F[v][m][k]

    # == Estruturas auxiliares
    # tamanhos das subarvores
    tamanhos = [0] * n

    for v in T.pos_ordem:
        filhos = T.filhos[v]

        # = Caso base das folha (eq 7)
        if not filhos:
            # tabela tem duas colunas, pois ou remove o v ou deixa (m = 0 ou m = 1)
            F_v = [[math.inf] * (K + 1) for _ in range(2)]
            if K >= 1:
                F_v[0][1] = 0
            F_v[1][0] = 0
            F[v] = F_v
            tamanhos[v] = 1
            continue

        # = Caso base do filho mais a direita (Eq 8)
        # G representa G_{a_s}, definido com T_{a_s, s} = a + T_{a_s}
        a_s = filhos[-1]  # ultimo filho
        F_as = F[a_s]
        tamanho_as = tamanhos[a_s]
        tamanho_atual = 1 + tamanho_as

        G = [[math.inf] * (K + 1) for _ in range(tamanho_atual + 1)]

        # m = 0 e k > 0 (a removido): min(F_{a_s}(p, k-1))
        # implementacao da chamada a funcao 'min'
        # TODO : Ver como usar 'min' built-in
        for k in range(1, K + 1):
            melhor = math.inf
            for p in range(tamanho_as + 1):
                if F_as[p][k - 1] < melhor:
                    melhor = F_as[p][k - 1]
            G[0][k] = melhor
        # G[0][0] permanece INF (Eq 8)

        # m > 0 (a mantido): F_{a_s}(m-1, k) + (m-1)
        for m in range(1, tamanho_atual + 1):
            for k in range(K + 1):
                val = F_as[m - 1][k]
                if val != math.inf:  # guarda de F invalido (k > m, por exemplo )
                    G[m][k] = val + (m - 1)

        # = Calcular os filhos (Eq 6)
        # Faz o loop do penultimo filho ate o primeiro(o ultimo filho eh o caso base)
        for idx in range(len(filhos) - 2, -1, -1):
            a_i = filhos[idx]
            F_ai = F[a_i]
            tamanho_ai = tamanhos[a_i]
            novo_tamanho = tamanho_atual + tamanho_ai

            G_new = [[math.inf] * (K + 1) for _ in range(novo_tamanho + 1)]

            for m in range(novo_tamanho + 1):  # testa remover todos
                for k in range(K + 1):
                    melhor = math.inf

                    if m == 0:
                        for q in range(k):
                            if q > tamanho_ai:  # k < |T_{a_i}|
                                break
                            if G[0][k - q] == math.inf:
                                continue
                            for p in range(tamanho_ai + 1):
                                if F_ai[p][q] == math.inf:
                                    continue
                                val = F_ai[p][q] + G[0][k - q]
                                if val < melhor:
                                    melhor = val
                    else:  # m > 0: a mantido
                        for q in range(k + 1):
                            if q > tamanho_ai:
                                break
                            for p in range(min(m, tamanho_ai + 1)):
                                if F_ai[p][q] == math.inf:
                                    continue
                                m_rest = m - p
                                if m_rest < 1 or m_rest > tamanho_atual:
                                    continue
                                if (
                                    G[m_rest][k - q] == math.inf
                                ):  # TODO : ver se precisa dessas guardas
                                    continue
                                val = F_ai[p][q] + G[m_rest][k - q] + p * m_rest
                                if val < melhor:
                                    melhor = val

                    G_new[m][k] = melhor

            G = G_new
            tamanho_atual = novo_tamanho

        # Atualizar o F_v (Eq. 5)
        F[v] = G
        tamanhos[v] = tamanho_atual

    # Minimo de caminhos sobrevivendo na raiz (Eq 9)
    F_r = F[raiz]
    return min(F_r[m][K] for m in range(len(F_r)) if F_r[m][K] != math.inf)


if __name__ == "__main__":
    arvore = Arvore(Graph("./instancias-exato/arvore_exemplo.txt"))

    print("== Alg. 1: Arvore trivial")
    print(f"Pos-ordem: {arvore.pos_ordem}")
    print(f"Pais: {arvore.pais}")
    print(f"Filhos: {arvore.filhos}")
    print(f"Menor f(1): {dp_cnp(arvore, 1)}")

    print("== Alg. 2: Arvore trivial")
    print(f"Menor f(1): {dp_cnp(arvore, 1)}")

    n_50 = Arvore(Graph("./instancias-exato/n_50.txt"))
    print("== Arvore n = 50")
    print(f"Pos-ordem: {n_50.pos_ordem}")
    print(f"Pais: {n_50.pais}")
    print(f"Filhos: {n_50.filhos}")

    print("Executando...")
    tam_s = dp_cnp(n_50, 5)
    print("Finalizado")
    print(f"Menor f(5): {tam_s}")

    n_1600 = Arvore(Graph("./instancias-exato/n_1600.txt"))
    print("== Arvore n = 1600")
    print(f"Pos-ordem: {n_1600.pos_ordem}")
    print(f"Pais: {n_1600.pais}")
    print(f"Filhos: {n_1600.filhos}")

    print("Executando...")
    tam_s = dp_cnp(n_1600, 300)
    print("Finalizado")
    print(f"Menor f(5): {tam_s}")

# n_1000 = Arvore(Graph("./instancias-exato/n_1000.txt"))
# print("== Arvore n = 1000")
# print(f"Pos-ordem: {n_1000.pos_ordem}")
# print(f"Pais: {n_1000.pais}")
# print(f"Filhos: {n_1000.filhos}")
