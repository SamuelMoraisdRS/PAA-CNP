"""
Codigo fonte utilizado para gerar as instancias de arvores usados na aplicacao no algoritmo exato.
As arvores sao geradas via a biblioteca NetworkX, com chamada a funcao ust_sampler_aldous_broder.
A geracao da arvore segue o mesmo metodo da feita em Di Summa et al (2011)
"""

import networkx


def gravar_instancia(n: int, seed: int, caminho_arquivo):
    arvore = networkx.random_labeled_tree(n, seed=seed)
    with open(caminho_arquivo, "x") as arq:
        arq.write(f"{len(arvore)}\n")
        for v in arvore.nodes():
            adjacencia = " ".join([str(k) for k in arvore.adj[v].keys()])
            arq.write(f"{v} : {adjacencia}\n")


if __name__ == "__main__":
    seed = 42
    for n in [50, 60, 70, 80, 90, 100, 150, 200]:
        filename = f"./instancias-exato/n_{n}.txt"
        gravar_instancia(n, seed, filename)
