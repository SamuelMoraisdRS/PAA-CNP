"""
Codigo fonte utilizado para gerar as instancias de arvores usados na aplicacao no algoritmo exato.
As arvores sao geradas via a biblioteca nx, com chamada a funcao ust_sampler_aldous_broder.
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


def obter_tamanhos_n() -> list[int]:
    """
    Retorna os tamanhos de vertices n:
    - 50 a 100 com passo 10
    - 100 a 500 com passo 100
    - 500 a 2500 com passo 500
    """
    return (
        list(range(50, 100, 10))
        + list(range(100, 500, 100))
        + list(range(500, 2501, 500))
    )


def gerar_todas_instancias(seed: int = 42, output_dir: str = OUTPUT_DIR):
    os.makedirs(output_dir, exist_ok=True)
    n_values = obter_tamanhos_n()
    for n in n_values:
        filename = os.path.join(output_dir, f"n_{n}.txt")
        if os.path.exists(filename):
            print(f"{filename} existe")
            continue
        print(f"Gravando em {filename}...")
        arvore = nx.random_labeled_tree(n, seed=seed)
        gravar_instancia(arvore, filename)


if __name__ == "__main__":
    gerar_todas_instancias()
