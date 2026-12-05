"""
Codigo fonte utilizado para gerar as instancias de arvores usados na aplicacao no algoritmo exato.
As arvores sao geradas via a biblioteca nx, com chamada a funcao random_labeled_tree.
A geracao da arvore segue o mesmo metodo da feita em Di Summa et al (2011)
"""

import os

import networkx as nx

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "instancias-exato")


def gravar_instancia(arvore: nx.Graph, caminho_arquivo: str):
    os.makedirs(os.path.dirname(caminho_arquivo), exist_ok=True)
    with open(caminho_arquivo, "w") as arq:
        arq.write(f"{len(arvore)}\n")
        for v in arvore.nodes():
            adjacencia = " ".join([str(k) for k in arvore.adj[v].keys()])
            arq.write(f"{v} : {adjacencia}\n")


def gerar_todas_instancias(seed: int = 42, output_dir: str = OUTPUT_DIR):
    os.makedirs(output_dir, exist_ok=True)
    for i in range(1, 11):
        n = 100 * i
        filename = os.path.join(output_dir, f"n_{n}.txt")
        if os.path.exists(filename):
            print(f"{filename} existe")
            continue
        print(f"Gravando em {filename}...")
        arvore = nx.random_labeled_tree(n, seed=seed)
        gravar_instancia(arvore, filename)


if __name__ == "__main__":
    gerar_todas_instancias()
