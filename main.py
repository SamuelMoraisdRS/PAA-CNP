"""
CLI para execucao dos experimentos referentes ao CNP:
    - heuristica construtiva 'greedy2' (Addis et al.), versoes rapida (DFS) e ingenua (trabalho 1);
    - algoritmo exato por programacao dinamica em arvores (Di Summa et al.) (trabalho 2);
    - meta-heuristica Iterated Local Search (ILS) (trabalho 3).

Usage:
(from any folder): python3 main.py

O usuario escolhe uma instancia, o valor K e o algoritmo a ser usado.
Se nao selecionar K, usaremos o valor padrao: para as instancias de Ventresca, o K da
Tabela IV de Zhou et al.; para as arvores de instancias-exato, K = floor(0.2 * n / 2).
O algoritmo exato so e oferecido quando o grafo e uma arvore (o que inclui as
instancias Barabasi-Albert de Ventresca). Se nao selecionar o algoritmo, usamos o
exato nas arvores e o greedy2 rapido (greedy2_dfs) nos demais grafos. O ILS pede a
semente e o tempo limite (Enter usa os valores padrao).
Os resultados do experimento sao mostrado em tela e salvos em arquivo na pasta 'resultados'
"""

from __future__ import annotations

import csv
import math
import os
import random
import re
import textwrap
import time

from graph import Graph
from arvore import Arvore
from f_function import f_function
from algorithms.exato import dp_cnp
from algorithms.greedy2 import greedy2
from algorithms.greedy2_dfs import greedy2_dfs
from algorithms.ils import PARAMETROS_PADRAO, ils

SEMENTE_PADRAO = 42

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIRS = ["Ventresca", "testes", "instancias-exato"]
# Pasta das arvores do trabalho 2: K padrao = floor(ALPHA_PADRAO * n / 2), como no benchmark.py
TREE_DIR = "instancias-exato"
ALPHA_PADRAO = 0.2
RESULTS_DIR = os.path.join(BASE_DIR, "resultados")

#  NOTE : Mapeamento das instancias deste trabalho. O dicionario mapeia o grafo de entrada ao
# seu respectivo K padrao e ao KBV, ambos extraidos da Tabela IV de
# Synthetic benchmark of Ventresca (2012). K and best known values Zhou, Hao & Glover (2019), "Memetic search for identifying critical nodes
# in sparse graphs", IEEE Transactions on Cybernetics
INSTANCES = {
    "BarabasiAlbert_n500m1": (50, 195),
    "BarabasiAlbert_n1000m1": (75, 558),
    "BarabasiAlbert_n2500m1": (100, 3704),
    "BarabasiAlbert_n5000m1": (150, 10196),
    "ErdosRenyi_n250": (50, 295),
    "ErdosRenyi_n500": (80, 1524),
    "ErdosRenyi_n1000": (140, 5012),
    "ErdosRenyi_n2500": (200, 902498),
    "ForestFire_n250": (50, 194),
    "ForestFire_n500": (110, 257),
    "ForestFire_n1000": (150, 1260),
    "ForestFire_n2000": (200, 4545),
    "WattsStrogatz_n250": (70, 3083),
    "WattsStrogatz_n500": (125, 2072),
    "WattsStrogatz_n1000": (200, 109807),
    "WattsStrogatz_n1500": (265, 13098),
    "exemplo7": (2, 2),
}

def exato(graph: Graph, k: int) -> tuple[list[int], list[int] | None]:
    """Adapta o dp_cnp a interface dos gulosos: devolve (R, historico). Sem historico."""
    _, removidos = dp_cnp(Arvore(graph), k)
    return removidos, None


ALGORITHMS = {
    "exato": ("Exato: programação dinâmica em árvores (Di Summa et al.)", exato),
    "dfs": ("greedy2 rápido (DFS + pontos de articulação), O(k(n+m))", greedy2_dfs),
    "ingenuo": ("greedy2 ingênuo (recalcula f do zero), O(k·n·(n+m))", greedy2),
    "ils": ("ILS: Iterated Local Search (meta-heurística)", None),
}

LINE = "=" * 70
F_LABEL = "f(G\\R)"


# NOTE : Para ordenar os nomes das instancias corretamente
def natural_key(name: str) -> list:
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def list_instances() -> list[tuple[str, str]]:
    instances = []
    for folder in INSTANCE_DIRS:
        folder_path = os.path.join(BASE_DIR, folder)
        if not os.path.isdir(folder_path):
            continue
        names = [f[:-4] for f in os.listdir(folder_path) if f.endswith(".txt")]
        for name in sorted(names, key=natural_key):
            instances.append((name, os.path.join(folder_path, name + ".txt")))
    return instances


def is_tree(graph: Graph) -> bool:
    """Arvore = conexo e com n-1 arestas (conexo <=> todos os pares conectados)."""
    n = graph.num_vertices()
    return graph.num_edges() == n - 1 and f_function(graph, set()) == n * (n - 1) // 2


def read_n(path: str) -> int:
    with open(path, encoding="utf-8") as f:
        return int(f.readline())


def default_k(name: str, path: str) -> int | None:
    if name in INSTANCES:
        return INSTANCES[name][0]
    if os.path.basename(os.path.dirname(path)) == TREE_DIR:
        return max(1, math.floor(round(ALPHA_PADRAO * read_n(path) / 2, 9)))
    return None


def run_experiment(
    name: str,
    path: str,
    k: int,
    alg_key: str,
    graph: Graph | None = None,
    ils_params: dict | None = None,
) -> dict:
    if graph is None:
        graph = Graph(path)
    description, algorithm = ALGORITHMS[alg_key]
    ils_info = None

    start = time.perf_counter()
    if alg_key == "ils":
        params = {**PARAMETROS_PADRAO, "semente": SEMENTE_PADRAO, **(ils_params or {})}
        S, f_ils, n_iter, motivo = ils(
            graph,
            k,
            max_sem_melhora=params["max_sem_melhora"],
            tempo_limite=params["tempo_limite"],
            rng=random.Random(params["semente"]),
        )
        order, history = sorted(S), None
        ils_info = {**params, "f": f_ils, "iteracoes": n_iter, "motivo": motivo}
    else:
        order, history = algorithm(graph, k)
    elapsed = time.perf_counter() - start

    # NOTE : Teste de sanidade: calcula f(S) com o S final para averiguar se condiz com o valor minimo
    # de 'history' (gulosos) ou com o valor otimo calculado pela PD (exato)
    final_f = f_function(graph, set(order))
    if history and history[-1] != final_f:
        raise RuntimeError(
            f"Inconsistência: o algoritmo informou f={history[-1]}, "
            f"mas f_function calculou {final_f}"
        )
    if alg_key == "exato" and len(set(order)) != min(k, graph.num_vertices()):
        raise RuntimeError(f"Inconsistência: o exato removeu {len(set(order))} vértices, K={k}")
    if alg_key == "ils" and len(set(order)) > k:
        raise RuntimeError(f"Inconsistência: o ILS removeu {len(set(order))} vértices, K={k}")
    if ils_info and ils_info["f"] != final_f:
        raise RuntimeError("Inconsistência: o ILS informou um f diferente do recalculado")

    return {
        "name": name,
        "path": path,
        "n": graph.num_vertices(),
        "m": graph.num_edges(),
        "k": k,
        "alg_key": alg_key,
        "description": description,
        "time": elapsed,
        "initial_f": f_function(graph, set()),
        "final_f": final_f,
        "best_known": INSTANCES.get(name, (None, None))[1],
        "order": order,
        "history": history,
        "ils": ils_info,
    }


# == Funcoes auxiliares de interface


def gap_text(value: int, best_known) -> str:
    if best_known is None:
        return "—"
    if best_known == 0:
        return "0.00%" if value == 0 else "—"
    return f"{100 * (value - best_known) / best_known:+.2f}%"


def field(label: str, value) -> str:
    return f"{label} ".ljust(26, ".") + f" {value}"


def wrap_list(values: list[int]) -> str:
    if not values:
        return "  (vazio)"
    return textwrap.fill(
        " ".join(str(v) for v in values),
        width=70,
        initial_indent="  ",
        subsequent_indent="  ",
    )


def format_report(r: dict) -> str:
    """Formata output do teste"""
    best = r["best_known"] if r["best_known"] is not None else "—"
    ils_lines = []
    if r["alg_key"] == "exato":
        solution_lines = [
            "R (ordenado):",
            wrap_list(r["order"]),
            "Ótimo garantido: a PD examina implicitamente todas as soluções.",
        ]
    elif r["alg_key"] == "ils":
        info = r["ils"]
        ils_lines = [
            "",
            "PARÂMETROS E EXECUÇÃO DO ILS",
            field("Semente", info["semente"]),
            field("Tempo limite", f"{info['tempo_limite']:g} s"),
            field("Máx. sem melhora", info["max_sem_melhora"]),
            field("Solução inicial", "greedy2 rápido + busca local"),
            field("Busca local", "primeira melhoria (vizinhança de trocas N1)"),
            field("Perturbação", "cobertura de vértices do maior componente + regra gulosa 1"),
            field("Iterações", info["iteracoes"]),
            field("Motivo da parada", info["motivo"]),
        ]
        solution_lines = ["R (ordenado):", wrap_list(r["order"])]
    else:
        solution_lines = [
            "R (na ordem de escolha):",
            wrap_list(r["order"]),
            "R (ordenado):",
            wrap_list(sorted(r["order"])),
        ]
    lines = [
        LINE,
        "RELATÓRIO DO EXPERIMENTO — Problema dos Nós Críticos (CNP)",
        LINE,
        field("Instância", r["name"]),
        field("Arquivo", os.path.relpath(r["path"], BASE_DIR)),
        field("Vértices (n)", r["n"]),
        field("Arestas (m)", r["m"]),
        field("K (máx. de remoções)", r["k"]),
        field("Algoritmo", r["description"]),
        field("Tempo de execução", f"{r['time']:.3f} s"),
        field("f(G) sem remoções", r["initial_f"]),
        field("f(G\\R) obtido", r["final_f"]),
        field("Melhor valor conhecido", best),
        field("Gap para o melhor", gap_text(r["final_f"], r["best_known"])),
        *ils_lines,
        "",
        "MELHOR SOLUÇÃO ENCONTRADA",
        field("|R|", len(r["order"])),
        field("f(G\\R)", r["final_f"]),
        *solution_lines,
        LINE,
    ]
    return "\n".join(lines)


def format_history(r: dict) -> str:
    lines = [
        "EVOLUÇÃO DE f(G\\R) A CADA ITERAÇÃO",
        f"{'iteração':>10} {'vértice removido':>18} {F_LABEL:>12}",
    ]
    for i, (v, value) in enumerate(zip(r["order"], r["history"]), start=1):
        lines.append(f"{i:>10} {v:>18} {value:>12}")
    return "\n".join(lines)


def save_report(r: dict) -> str:
    os.makedirs(RESULTS_DIR, exist_ok=True)
    out_path = os.path.join(RESULTS_DIR, f"{r['name']}_{r['alg_key']}.txt")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(format_report(r) + "\n")
        if r["history"]:
            f.write("\n" + format_history(r) + "\n")
    return out_path


def ask(prompt: str) -> str:
    try:
        return input(prompt).strip()
    except EOFError:
        # Input closed (e.g. Ctrl+D): leave quietly
        print()
        raise SystemExit(0)


def choose_k(name: str, path: str, n: int) -> int:
    default = default_k(name, path)
    hint = f" [Enter = {default}]" if default is not None else ""
    while True:
        answer = ask(f"Valor de K (0 a {n}){hint}: ")
        if not answer and default is not None:
            return default
        if answer.isdigit() and int(answer) <= n:
            return int(answer)
        print(f"  K deve ser um número inteiro entre 0 e {n}.")


ALGORITHM_MENU = {
    "exato": "Exato (programação dinâmica em árvores; garante o ótimo)",
    "dfs": "greedy2 rápido (DFS + pontos de articulação)",
    "ingenuo": "greedy2 ingênuo (recalcula f do zero; lento nas instâncias grandes)",
    "ils": "ILS — Iterated Local Search (meta-heurística; pede semente e tempo)",
}


def choose_algorithm(allow_exact: bool) -> str:
    keys = ["exato", "dfs", "ingenuo", "ils"] if allow_exact else ["dfs", "ingenuo", "ils"]
    print("Algoritmo:")
    for i, key in enumerate(keys, start=1):
        print(f"  {i}) {ALGORITHM_MENU[key]}")
    if not allow_exact:
        print("  (o exato só está disponível quando o grafo é uma árvore)")
    while True:
        answer = ask("Escolha [Enter = 1]: ")
        if answer == "":
            answer = "1"
        if answer.isdigit() and 1 <= int(answer) <= len(keys):
            key = keys[int(answer) - 1]
            if key == "ingenuo":
                print(
                    "  Aviso: nas instâncias com milhares de vértices a versão "
                    "ingênua pode levar vários minutos."
                )
            if key == "exato":
                print(
                    "  Aviso: o exato pode levar de segundos a horas, conforme n e K "
                    "(ver tempos no README)."
                )
            return key
        print("  Opção inválida.")


def ask_number(prompt: str, default, kind):
    while True:
        answer = ask(f"{prompt} [Enter = {default}]: ")
        if not answer:
            return default
        try:
            value = kind(answer)
            if value >= 0:
                return value
        except ValueError:
            pass
        print("  Valor inválido.")


def choose_ils_params() -> dict:
    """Pergunta a semente e o tempo limite do ILS; os demais parâmetros são os padrão."""
    return {
        "semente": ask_number("Semente do ILS", SEMENTE_PADRAO, int),
        "tempo_limite": ask_number("Tempo limite do ILS em segundos", PARAMETROS_PADRAO["tempo_limite"], float),
    }


def run_one(name: str, path: str) -> None:
    graph = Graph(path)
    k = choose_k(name, path, graph.num_vertices())
    alg_key = choose_algorithm(allow_exact=is_tree(graph))
    ils_params = choose_ils_params() if alg_key == "ils" else None
    print("\nExecutando...\n")
    r = run_experiment(name, path, k, alg_key, graph, ils_params)
    print(format_report(r))
    out_path = save_report(r)
    extra = " (com a evolução de f)" if r["history"] else ""
    print(f"Relatório completo{extra} salvo em: {os.path.relpath(out_path, BASE_DIR)}")


def run_all(instances: list[tuple[str, str]]) -> None:
    benchmark = [
        (name, path)
        for name, path in instances
        if os.path.basename(os.path.dirname(path)) == "Ventresca" and name in INSTANCES
    ]
    alg_key = choose_algorithm(allow_exact=True)
    if alg_key == "exato":
        # O exato so se aplica as instancias que sao arvores (Barabasi-Albert, m = 1)
        benchmark = [(name, path) for name, path in benchmark if is_tree(Graph(path))]
        print(f"  O exato será executado nas {len(benchmark)} instâncias que são árvores.")
    ils_params = choose_ils_params() if alg_key == "ils" else None
    print()

    results = []
    for i, (name, path) in enumerate(benchmark, start=1):
        k = INSTANCES[name][0]
        print(f"[{i:>2}/{len(benchmark)}] {name:<24} K={k:<4}", end=" ", flush=True)
        r = run_experiment(name, path, k, alg_key, ils_params=ils_params)
        save_report(r)
        results.append(r)
        print(f"f(G\\R)={r['final_f']:<8} ({r['time']:.2f} s)")

    header = (
        f"{'Instância':<24} {'n':>5} {'m':>6} {'K':>4} {F_LABEL:>9} "
        f"{'melhor':>9} {'gap':>9} {'tempo(s)':>9}"
    )
    print("\n" + LINE)
    print(f"RESUMO — {ALGORITHMS[alg_key][0]}")
    print(LINE)
    print(header)
    for r in results:
        print(
            f"{r['name']:<24} {r['n']:>5} {r['m']:>6} {r['k']:>4} "
            f"{r['final_f']:>9} {r['best_known']:>9} "
            f"{gap_text(r['final_f'], r['best_known']):>9} {r['time']:>9.3f}"
        )

    os.makedirs(RESULTS_DIR, exist_ok=True)
    csv_path = os.path.join(RESULTS_DIR, f"tabela_{alg_key}.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "instancia",
                "n",
                "m",
                "K",
                "algoritmo",
                "f_obtido",
                "melhor_conhecido",
                "gap_percent",
                "tempo_s",
            ]
        )
        for r in results:
            gap = 100 * (r["final_f"] - r["best_known"]) / r["best_known"]
            writer.writerow(
                [
                    r["name"],
                    r["n"],
                    r["m"],
                    r["k"],
                    alg_key,
                    r["final_f"],
                    r["best_known"],
                    f"{gap:.2f}",
                    f"{r['time']:.3f}",
                ]
            )
    print(f"\nTabela salva em: {os.path.relpath(csv_path, BASE_DIR)}")
    print(f"Relatórios individuais salvos em: resultados/<instancia>_{alg_key}.txt")


def print_menu(instances: list[tuple[str, str]]) -> None:
    print("\n" + LINE)
    print("PROBLEMA DOS NÓS CRÍTICOS (CNP) — greedy2, exato (PD em árvores) e ILS")
    print(LINE)
    print("Instâncias disponíveis:")
    for i, (name, path) in enumerate(instances, start=1):
        folder = os.path.basename(os.path.dirname(path))
        k = default_k(name, path)
        k_text = f"K={k}" if k is not None else "K=?"
        print(f"  {i:>2}) {name:<26} {k_text:<7} ({folder})")
    print("   T) Rodar todas as instâncias de Ventresca (gera a tabela; o exato roda só nas árvores)")
    print("   S) Sair")


def main() -> None:
    instances = list_instances()
    while True:
        print_menu(instances)
        choice = ask("Escolha uma opção: ").upper()
        if choice == "S":
            break
        if choice == "T":
            run_all(instances)
        elif choice.isdigit() and 1 <= int(choice) <= len(instances):
            name, path = instances[int(choice) - 1]
            run_one(name, path)
        else:
            print("Opção inválida.")


if __name__ == "__main__":
    main()
