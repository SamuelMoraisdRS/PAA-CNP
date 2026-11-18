from graph import Graph


def dfs(G: Graph, raiz: int = 0) -> tuple[list[int], list[int], list[list[int]]]:
    """
    Executa DFS no grafo (arvore) para conseguir a pos-ordem.

    """
    n = len(G.adj_list)
    pai = [-1] * n
    filhos = [[] for _ in range(n)]
    visitado = [False] * n
    # ponteiro do proximo vizinho a visitar na volta
    next_neigh = [0] * n
    pos_ordem = []

    visitado[raiz] = True
    # NOTE : DFS iterativa (pilha explicita): as arvores chegam a milhares de vertices,
    # e a recursao poderia estourar o limite de recursao do Python
    pilha = [raiz]

    while pilha:
        v = pilha[-1]

        if next_neigh[v] < len(G.adj_list[v]):
            w = G.adj_list[v][next_neigh[v]]
            next_neigh[v] += 1
            if not visitado[w]:
                visitado[w] = True
                pai[w] = v
                filhos[v].append(w)
                pilha.append(w)
        else:
            pilha.pop()
            pos_ordem.append(v)

    return pos_ordem, pai, filhos


class Arvore:
    """
    Tipo Arvore, para encapsular o trajeto necessario para a solucao exata
    """

    def __init__(self, G: Graph, raiz: int = 0):
        self.G = G
        self.pos_ordem, self.pais, self.filhos = dfs(G, raiz=raiz)
