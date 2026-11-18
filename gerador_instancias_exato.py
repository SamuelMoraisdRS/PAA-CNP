"""
Gerador das instancias de arvores usadas no algoritmo exato (PD em arvores).

Cada instancia e uma arvore rotulada com n vertices {0, ..., n-1}, sorteada de
modo uniforme entre as n^(n-2) arvores rotuladas possiveis (formula de Cayley).
O metodo e o classico:
    1. sorteia uma sequencia de Prufer de tamanho n-2, com cada termo
       uniforme em {0, ..., n-1};
    2. decodifica a sequencia na arvore correspondente (bijecao de Prufer).

Implementacao em Python puro (apenas a biblioteca padrao). Ela reproduz, termo a
termo, a funcao `networkx.random_labeled_tree(n, seed=s)` (networkx 3.4), que foi
usada para gerar as instancias originais: com a mesma semente, os arquivos gerados
sao identicos byte a byte aos da pasta instancias-exato/.

Nomes dos arquivos:
    semente 42 (padrao)  -> n_<n>.txt
    outras sementes      -> n_<n>_s<semente>.txt

Uso:
    python3 gerador_instancias_exato.py                       # tamanhos padrao, semente 42
    python3 gerador_instancias_exato.py --tamanhos 100 200 --sementes 1 2 3 4
    python3 gerador_instancias_exato.py --sobrescrever        # regrava arquivos existentes
"""

from __future__ import annotations

import argparse
import os
import random

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "instancias-exato")

SEMENTE_PADRAO = 42
TAMANHOS_PADRAO = list(range(100, 1001, 100)) + [1500, 1600, 2000, 2500]


def sortear_prufer(n: int, rng: random.Random) -> list[int]:
    """Sequencia de Prufer uniforme: n-2 termos, cada um uniforme em {0, ..., n-1}."""
    return [rng.choice(range(n)) for _ in range(n - 2)]


def arvore_de_prufer(sequencia: list[int]) -> list[list[int]]:
    """
    Decodifica a sequencia de Prufer na arvore correspondente, em O(n)
    (algoritmo de Wang, Wang e Wu, 2009). Retorna a lista de adjacencia.

    A cada passo, liga a folha de menor rotulo (u) ao proximo termo da sequencia (v).
    `grau[x]` guarda (grau restante de x) + 1, ou seja, 1 + numero de vezes que x
    ainda aparece na sequencia; x e folha quando grau[x] == 1.
    """
    n = len(sequencia) + 2
    adj: list[list[int]] = [[] for _ in range(n)]

    def ligar(a: int, b: int) -> None:
        adj[a].append(b)
        adj[b].append(a)

    grau = [1] * n
    for x in sequencia:
        grau[x] += 1

    com_pai = set()  # vertices que ja foram ligados como folha
    indice = u = next(x for x in range(n) if grau[x] == 1)
    for v in sequencia:
        ligar(u, v)
        com_pai.add(u)
        grau[v] -= 1
        if v < indice and grau[v] == 1:
            u = v  # v virou folha e tem rotulo menor que o ponteiro: usa ja
        else:
            indice = u = next(x for x in range(indice + 1, n) if grau[x] == 1)

    # Restam exatamente dois vertices sem pai: liga-os.
    # (mesma construcao de conjunto da networkx, para manter a ordem identica)
    u, v = set(range(n)) - com_pai
    ligar(u, v)
    return adj


def gerar_arvore(n: int, semente: int) -> list[list[int]]:
    """Arvore rotulada uniforme com n vertices, determinada pela semente."""
    if n < 1:
        raise ValueError("n deve ser >= 1")
    if n == 1:
        return [[]]
    rng = random.Random(semente)
    return arvore_de_prufer(sortear_prufer(n, rng))


def gravar_instancia(adj: list[list[int]], caminho_arquivo: str) -> None:
    """Grava no formato de Ventresca: 1a linha = n; depois 'v : vizinhos'."""
    os.makedirs(os.path.dirname(caminho_arquivo), exist_ok=True)
    with open(caminho_arquivo, "w") as arq:
        arq.write(f"{len(adj)}\n")
        for v, vizinhos in enumerate(adj):
            arq.write(f"{v} : {' '.join(str(w) for w in vizinhos)}\n")


def nome_instancia(n: int, semente: int) -> str:
    if semente == SEMENTE_PADRAO:
        return f"n_{n}"
    return f"n_{n}_s{semente}"


def gerar_todas_instancias(
    tamanhos: list[int] = TAMANHOS_PADRAO,
    sementes: list[int] = [SEMENTE_PADRAO],
    output_dir: str = OUTPUT_DIR,
    sobrescrever: bool = False,
) -> None:
    os.makedirs(output_dir, exist_ok=True)
    for semente in sementes:
        for n in tamanhos:
            caminho = os.path.join(output_dir, nome_instancia(n, semente) + ".txt")
            if os.path.exists(caminho) and not sobrescrever:
                print(f"{caminho} ja existe (use --sobrescrever para regravar)")
                continue
            print(f"Gravando {caminho} (n={n}, semente={semente})...")
            gravar_instancia(gerar_arvore(n, semente), caminho)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Gera arvores rotuladas aleatorias (uniformes, via sequencia de Prufer)."
    )
    parser.add_argument(
        "--tamanhos", nargs="+", type=int, default=TAMANHOS_PADRAO,
        help=f"valores de n (padrao: {' '.join(map(str, TAMANHOS_PADRAO))})",
    )
    parser.add_argument(
        "--sementes", nargs="+", type=int, default=[SEMENTE_PADRAO],
        help=f"sementes do gerador (padrao: {SEMENTE_PADRAO})",
    )
    parser.add_argument("--saida", default=OUTPUT_DIR, help="pasta de saida (padrao: instancias-exato/)")
    parser.add_argument("--sobrescrever", action="store_true", help="regrava arquivos ja existentes")
    args = parser.parse_args()
    gerar_todas_instancias(args.tamanhos, args.sementes, args.saida, args.sobrescrever)


if __name__ == "__main__":
    main()
