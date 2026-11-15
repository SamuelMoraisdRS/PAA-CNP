#!/usr/bin/env python3
"""
Script de benchmark para execucao dos algoritmos:
1. Algoritmo Exato (Programacao Dinamica em Arvores) - algorithms/exato.py
2. Heuristica Gulosa Ingenua (greedy2) - algorithms/greedy2.py
3. Heuristica Gulosa Otimizada por DFS (greedy2_dfs) - algorithms/greedy2_dfs.py

Entrada: arvores salvas em ./instancias-exato/
Parametros: K = floor(alpha * (n / 2)) para alpha em [0.2, 0.4, 0.6, 0.8, 1.0]
Saida: impressao em tela, arquivo TXT formatado e arquivo CSV em ./resultados/
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from datetime import datetime
import math
import os
import re
import signal
import sys
import time

# Garante que o diretorio raiz do projeto esteja no sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from graph import Graph
from arvore import Arvore
from algorithms.exato import dp_cnp
from algorithms.greedy2 import greedy2
from algorithms.greedy2_dfs import greedy2_dfs

DEFAULT_INSTANCES_DIR = os.path.join(BASE_DIR, "instancias-exato")
DEFAULT_RESULTS_DIR = os.path.join(BASE_DIR, "resultados")
DEFAULT_OUTPUT_CSV = os.path.join(DEFAULT_RESULTS_DIR, "benchmark_exato.csv")
DEFAULT_OUTPUT_TXT = os.path.join(DEFAULT_RESULTS_DIR, "benchmark_exato.txt")

DEFAULT_ALPHAS = [0.2, 0.4, 0.6, 0.8, 1.0]
DEFAULT_SIZES = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]


class TimeoutException(Exception):
    """Excecao lancada quando uma execucao ultrapassa o tempo limite."""
    pass


@contextmanager
def time_limit(seconds: int):
    """
    Context manager para impor limite de tempo por sinal SIGALRM (POSIX).
    Se seconds <= 0 ou o sistema nao suportar SIGALRM, nao impoe limite.
    """
    if seconds <= 0 or not hasattr(signal, "SIGALRM"):
        yield
        return

    def _sig_handler(signum, frame):
        raise TimeoutException(f"Tempo limite de {seconds}s atingido")

    prev_handler = signal.signal(signal.SIGALRM, _sig_handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prev_handler)


def calcular_k(n: int, alpha: float) -> int:
    """
    Calcula K = floor(alpha * (n / 2)).
    Usa arredondamento intermediario para evitar imprecisoes de float.
    """
    return math.floor(round(alpha * (n / 2.0), 9))


def natural_key(text: str) -> list:
    """Chave para ordenacao natural de nomes de arquivos."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text)]


def listar_instancias(
    instances_dir: str = DEFAULT_INSTANCES_DIR,
    sizes: list[int] | None = DEFAULT_SIZES,
    all_files: bool = False,
    min_n: int | None = None,
    max_n: int | None = None,
    instance_filter: list[str] | None = None,
) -> list[tuple[str, str, int]]:
    """
    Descobre e filtra instancias validas de arvores na pasta indicada.
    Retorna lista de tuplas (nome_instancia, caminho_arquivo, n).
    """
    if not os.path.isdir(instances_dir):
        raise FileNotFoundError(f"Diretorio de instancias nao encontrado: {instances_dir}")

    candidates = [f for f in os.listdir(instances_dir) if f.endswith(".txt")]
    candidates.sort(key=natural_key)

    instancias = []
    for filename in candidates:
        filepath = os.path.join(instances_dir, filename)
        name = filename[:-4]

        # Extrai n a partir do nome ou da primeira linha do arquivo
        match = re.match(r"^n_(\d+)$", name)
        if match:
            n = int(match.group(1))
        else:
            # Tenta ler n da primeira linha
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    first_line = f.readline().strip()
                    n = int(first_line)
            except Exception:
                continue

        # Filtros
        if instance_filter and name not in instance_filter and filename not in instance_filter:
            continue
        if sizes is not None and not all_files and n not in sizes:
            continue
        if min_n is not None and n < min_n:
            continue
        if max_n is not None and n > max_n:
            continue

        instancias.append((name, filepath, n))

    # Ordena pelo numero de vertices n e depois pelo nome
    instancias.sort(key=lambda item: (item[2], natural_key(item[0])))
    return instancias


def executar_exato(graph: Graph, arvore: Arvore, k: int, timeout: int) -> tuple[int | str, float, str]:
    """Executa o algoritmo exato (dp_cnp) com medicao de tempo via perf_counter."""
    start = time.perf_counter()
    try:
        with time_limit(timeout):
            f_val = dp_cnp(arvore, k)
        elapsed = time.perf_counter() - start
        return f_val, elapsed, "OK"
    except TimeoutException:
        elapsed = time.perf_counter() - start
        return "TIMEOUT", elapsed, "TIMEOUT"
    except Exception as exc:
        elapsed = time.perf_counter() - start
        return "ERROR", elapsed, f"ERROR: {exc}"


def executar_greedy2(graph: Graph, arvore: Arvore, k: int, timeout: int) -> tuple[int | str, float, str]:
    """Executa a heuristica gulosa ingenua com medicao de tempo via perf_counter."""
    start = time.perf_counter()
    try:
        with time_limit(timeout):
            order, history = greedy2(graph, k)
        elapsed = time.perf_counter() - start
        if history:
            f_val = history[-1]
        else:
            n = graph.num_vertices()
            f_val = n * (n - 1) // 2
        return f_val, elapsed, "OK"
    except TimeoutException:
        elapsed = time.perf_counter() - start
        return "TIMEOUT", elapsed, "TIMEOUT"
    except Exception as exc:
        elapsed = time.perf_counter() - start
        return "ERROR", elapsed, f"ERROR: {exc}"


def executar_greedy2_dfs(graph: Graph, arvore: Arvore, k: int, timeout: int) -> tuple[int | str, float, str]:
    """Executa a heuristica gulosa otimizada por DFS com medicao de tempo via perf_counter."""
    start = time.perf_counter()
    try:
        with time_limit(timeout):
            order, history = greedy2_dfs(graph, k)
        elapsed = time.perf_counter() - start
        if history:
            f_val = history[-1]
        else:
            n = graph.num_vertices()
            f_val = n * (n - 1) // 2
        return f_val, elapsed, "OK"
    except TimeoutException:
        elapsed = time.perf_counter() - start
        return "TIMEOUT", elapsed, "TIMEOUT"
    except Exception as exc:
        elapsed = time.perf_counter() - start
        return "ERROR", elapsed, f"ERROR: {exc}"


EXECUTORES = {
    "exato": ("Exato (PD)", executar_exato),
    "greedy2": ("Greedy2 (Ingênuo)", executar_greedy2),
    "greedy2_dfs": ("Greedy2 DFS (Otimizado)", executar_greedy2_dfs),
}


def calcular_gap(f_heur: int | str, f_opt: int | str) -> str:
    """Calcula gap percentual relativo a solucao otima."""
    if not isinstance(f_heur, int) or not isinstance(f_opt, int):
        return "-"
    if f_opt == 0:
        return "0.00%" if f_heur == 0 else "N/A"
    gap = 100.0 * (f_heur - f_opt) / f_opt
    return f"{gap:+.2f}%"


def formatar_tabela_relatorio(linhas: list[dict], algoritmos: list[str]) -> str:
    """Gera tabela em texto com largura ajustada para exibicao e arquivo TXT."""
    header_parts = [
        f"{'Instância':<10}",
        f"{'n':>5}",
        f"{'alpha':>6}",
        f"{'K':>5}",
    ]
    subhead_parts = [
        "-" * 10,
        "-" * 5,
        "-" * 6,
        "-" * 5,
    ]

    for alg in algoritmos:
        tag = "Exato" if alg == "exato" else ("Greedy2" if alg == "greedy2" else "DFS")
        header_parts.append(f"{f'f({tag})':>10}")
        header_parts.append(f"{f'T_{tag}(s)':>11}")
        subhead_parts.append("-" * 10)
        subhead_parts.append("-" * 11)

    if "exato" in algoritmos:
        if "greedy2" in algoritmos:
            header_parts.append(f"{'Gap_G2':>9}")
            subhead_parts.append("-" * 9)
        if "greedy2_dfs" in algoritmos:
            header_parts.append(f"{'Gap_DFS':>9}")
            subhead_parts.append("-" * 9)

    header_str = " | ".join(header_parts)
    subhead_str = "-+-".join(subhead_parts)
    sep_total = "=" * len(header_str)

    out = [sep_total, header_str, subhead_str]

    for r in linhas:
        row_parts = [
            f"{r['instancia']:<10}",
            f"{r['n']:>5}",
            f"{r['alpha']:>6.1f}",
            f"{r['k']:>5}",
        ]
        for alg in algoritmos:
            f_val = r[f"f_{alg}"]
            t_val = r[f"tempo_{alg}"]
            status = r[f"status_{alg}"]

            if status == "TIMEOUT":
                row_parts.append(f"{'TIMEOUT':>10}")
                row_parts.append(f"{f'>{t_val:.1f}s':>11}")
            elif status.startswith("ERROR"):
                row_parts.append(f"{'ERROR':>10}")
                row_parts.append(f"{f'{t_val:.4f}':>11}")
            else:
                row_parts.append(f"{f_val:>10}")
                row_parts.append(f"{f'{t_val:.4f}':>11}")

        if "exato" in algoritmos:
            if "greedy2" in algoritmos:
                row_parts.append(f"{r['gap_greedy2']:>9}")
            if "greedy2_dfs" in algoritmos:
                row_parts.append(f"{r['gap_greedy2_dfs']:>9}")

        out.append(" | ".join(row_parts))

    out.append(sep_total)
    return "\n".join(out)


def formatar_estatisticas(linhas: list[dict], algoritmos: list[str]) -> str:
    """Gera sumario estatistico de tempos e gaps."""
    lines = [
        "RESUMO ESTATÍSTICO DO BENCHMARK",
        "-" * 50,
        f"Total de configurações (instância, alpha, K) testadas: {len(linhas)}",
    ]
    for alg in algoritmos:
        nome_alg = EXECUTORES[alg][0]
        tempos = [r[f"tempo_{alg}"] for r in linhas if r[f"status_{alg}"] == "OK"]
        timeouts = sum(1 for r in linhas if r[f"status_{alg}"] == "TIMEOUT")
        errors = sum(1 for r in linhas if r[f"status_{alg}"].startswith("ERROR"))

        lines.append(f"\nAlgoritmo: {nome_alg} ({alg})")
        lines.append(f"  - Concluídos com sucesso: {len(tempos)}")
        lines.append(f"  - Timeouts: {timeouts}")
        lines.append(f"  - Erros: {errors}")
        if tempos:
            lines.append(f"  - Tempo total: {sum(tempos):.4f} s")
            lines.append(f"  - Tempo médio: {sum(tempos) / len(tempos):.4f} s")
            lines.append(f"  - Tempo mínimo: {min(tempos):.4f} s")
            lines.append(f"  - Tempo máximo: {max(tempos):.4f} s")

    if "exato" in algoritmos:
        for heur in [a for a in ["greedy2", "greedy2_dfs"] if a in algoritmos]:
            nome_heur = EXECUTORES[heur][0]
            gaps = []
            iguais = 0
            total_comparados = 0
            for r in linhas:
                if r["status_exato"] == "OK" and r[f"status_{heur}"] == "OK":
                    total_comparados += 1
                    f_opt = r["f_exato"]
                    f_h = r[f"f_{heur}"]
                    if f_h == f_opt:
                        iguais += 1
                    if f_opt > 0:
                        gaps.append(100.0 * (f_h - f_opt) / f_opt)
                    elif f_h == 0:
                        gaps.append(0.0)

            lines.append(f"\nComparação com o Ótimo (Exato) -> {nome_heur}:")
            lines.append(f"  - Total de instâncias comparáveis: {total_comparados}")
            lines.append(f"  - Vezes em que encontrou a solução ótima: {iguais} ({100.0 * iguais / total_comparados:.1f}%)" if total_comparados else "  - Sem comparações")
            if gaps:
                lines.append(f"  - Gap médio: {sum(gaps) / len(gaps):.2f}%")
                lines.append(f"  - Gap máximo: {max(gaps):.2f}%")

    lines.append("-" * 50)
    return "\n".join(lines)


def run_benchmark(
    instances_dir: str = DEFAULT_INSTANCES_DIR,
    sizes: list[int] | None = DEFAULT_SIZES,
    alphas: list[float] = DEFAULT_ALPHAS,
    algorithms: list[str] | None = None,
    timeout: int = 300,
    output_csv: str = DEFAULT_OUTPUT_CSV,
    output_txt: str = DEFAULT_OUTPUT_TXT,
    all_files: bool = False,
    min_n: int | None = None,
    max_n: int | None = None,
    instance_filter: list[str] | None = None,
):
    if algorithms is None:
        algorithms = ["exato", "greedy2", "greedy2_dfs"]
    else:
        for alg in algorithms:
            if alg not in EXECUTORES:
                raise ValueError(f"Algoritmo desconhecido: {alg}. Opções: {list(EXECUTORES.keys())}")

    instancias = listar_instancias(
        instances_dir=instances_dir,
        sizes=sizes,
        all_files=all_files,
        min_n=min_n,
        max_n=max_n,
        instance_filter=instance_filter,
    )

    if not instancias:
        print("Nenhuma instância encontrada para os critérios informados.")
        return

    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_txt)), exist_ok=True)

    # Prepara cabecalho CSV
    csv_fieldnames = ["instancia", "n", "m", "alpha", "k"]
    for alg in algorithms:
        csv_fieldnames.extend([f"f_{alg}", f"tempo_{alg}_s", f"status_{alg}"])
    if "exato" in algorithms:
        if "greedy2" in algorithms:
            csv_fieldnames.append("gap_greedy2_pct")
        if "greedy2_dfs" in algorithms:
            csv_fieldnames.append("gap_greedy2_dfs_pct")

    # Inicia o arquivo CSV
    csv_file = open(output_csv, "w", newline="", encoding="utf-8")
    csv_writer = csv.DictWriter(csv_file, fieldnames=csv_fieldnames)
    csv_writer.writeheader()
    csv_file.flush()

    total_execucoes = len(instancias) * len(alphas)
    contador = 0
    linhas_resultados = []

    print("=" * 80)
    print("INICIANDO BENCHMARK CNP EM ÁRVORES")
    print(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Diretório de instâncias: {instances_dir}")
    print(f"Instâncias selecionadas ({len(instancias)}): {[inst[0] for inst in instancias]}")
    print(f"Valores de alpha ({len(alphas)}): {alphas}")
    print(f"Algoritmos: {algorithms}")
    print(f"Timeout por algoritmo: {timeout} s (0 = sem timeout)")
    print(f"Arquivo CSV: {output_csv}")
    print(f"Arquivo TXT: {output_txt}")
    print("=" * 80)

    try:
        for inst_name, filepath, n in instancias:
            graph = Graph(filepath)
            m = graph.num_edges()

            # Cria objeto Arvore para o algoritmo exato (se necessario)
            arvore = Arvore(graph) if "exato" in algorithms else None

            for alpha in alphas:
                contador += 1
                k = calcular_k(n, alpha)

                linha = {
                    "instancia": inst_name,
                    "n": n,
                    "m": m,
                    "alpha": alpha,
                    "k": k,
                }

                log_parts = [
                    f"[{contador:>3}/{total_execucoes}] {inst_name:<8} (n={n}, a={alpha:.1f}, k={k}):"
                ]

                # Executa cada algoritmo solicitado
                for alg in algorithms:
                    _, executor_fn = EXECUTORES[alg]
                    f_val, elapsed, status = executor_fn(graph, arvore, k, timeout)

                    linha[f"f_{alg}"] = f_val
                    linha[f"tempo_{alg}"] = elapsed
                    linha[f"status_{alg}"] = status

                    if status == "TIMEOUT":
                        log_parts.append(f"{alg}=TIMEOUT (>{timeout}s)")
                    elif status.startswith("ERROR"):
                        log_parts.append(f"{alg}=ERROR ({elapsed:.3f}s)")
                    else:
                        log_parts.append(f"{alg}={f_val} ({elapsed:.3f}s)")

                # Calcula gaps em relacao ao exato
                if "exato" in algorithms:
                    f_opt = linha["f_exato"]
                    if "greedy2" in algorithms:
                        gap_g2 = calcular_gap(linha["f_greedy2"], f_opt)
                        linha["gap_greedy2"] = gap_g2
                        linha["gap_greedy2_pct"] = gap_g2.rstrip("%") if gap_g2 != "-" else "-"
                    if "greedy2_dfs" in algorithms:
                        gap_dfs = calcular_gap(linha["f_greedy2_dfs"], f_opt)
                        linha["gap_greedy2_dfs"] = gap_dfs
                        linha["gap_greedy2_dfs_pct"] = gap_dfs.rstrip("%") if gap_dfs != "-" else "-"

                # Imprime progresso em tempo real na tela
                print(" | ".join(log_parts), flush=True)

                # Salva linha incremental no CSV
                csv_row = {
                    "instancia": linha["instancia"],
                    "n": linha["n"],
                    "m": linha["m"],
                    "alpha": linha["alpha"],
                    "k": linha["k"],
                }
                for alg in algorithms:
                    csv_row[f"f_{alg}"] = linha[f"f_{alg}"]
                    csv_row[f"tempo_{alg}_s"] = f"{linha[f'tempo_{alg}']:.6f}"
                    csv_row[f"status_{alg}"] = linha[f"status_{alg}"]

                if "exato" in algorithms:
                    if "greedy2" in algorithms:
                        csv_row["gap_greedy2_pct"] = linha.get("gap_greedy2_pct", "-")
                    if "greedy2_dfs" in algorithms:
                        csv_row["gap_greedy2_dfs_pct"] = linha.get("gap_greedy2_dfs_pct", "-")

                csv_writer.writerow(csv_row)
                csv_file.flush()

                linhas_resultados.append(linha)

    except KeyboardInterrupt:
        print("\n[AVISO] Benchmark interrompido pelo usuário! Salvando dados parciais...")
    finally:
        csv_file.close()

    if not linhas_resultados:
        print("Nenhum resultado gerado.")
        return

    # Gera relatorio consolidado para exibicao e arquivo TXT
    tabela_txt = formatar_tabela_relatorio(linhas_resultados, algorithms)
    stats_txt = formatar_estatisticas(linhas_resultados, algorithms)

    relatorio_completo = (
        f"RELATÓRIO DE BENCHMARK — PROBLEMA DOS NÓS CRÍTICOS (CNP EM ÁRVORES)\n"
        f"Data de Execução: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Diretório de instâncias: {instances_dir}\n"
        f"Algoritmos testados: {', '.join(EXECUTORES[a][0] for a in algorithms)}\n\n"
        f"{tabela_txt}\n\n"
        f"{stats_txt}\n"
    )

    # Imprime tabela final na tela
    print("\n" + relatorio_completo)

    # Grava arquivo TXT
    with open(output_txt, "w", encoding="utf-8") as f:
        f.write(relatorio_completo)

    print(f"\n[OK] Resultados gravados com sucesso:")
    print(f"  - CSV: {output_csv}")
    print(f"  - TXT: {output_txt}")


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark para avaliar os algoritmos exato, greedy2 e greedy2_dfs no CNP sobre arvores."
    )
    parser.add_argument(
        "--instances-dir",
        default=DEFAULT_INSTANCES_DIR,
        help="Diretorio contendo as instancias .txt (padrao: ./instancias-exato)",
    )
    parser.add_argument(
        "--instances",
        nargs="+",
        default=None,
        help="Nomes de instancias especificas (ex: n_50 n_60)",
    )
    parser.add_argument(
        "--all-instances",
        action="store_true",
        help="Executa todas as instancias encontradas no diretorio (ignora DEFAULT_SIZES)",
    )
    parser.add_argument(
        "--sizes",
        nargs="+",
        type=int,
        default=None,
        help="Lista de tamanhos n a executar (ex: --sizes 100 200 300)",
    )
    parser.add_argument(
        "--min-n",
        type=int,
        default=None,
        help="Filtrar instancias com n >= min_n",
    )
    parser.add_argument(
        "--max-n",
        type=int,
        default=None,
        help="Filtrar instancias com n <= max_n",
    )
    parser.add_argument(
        "--alphas",
        nargs="+",
        type=float,
        default=DEFAULT_ALPHAS,
        help="Lista de valores de alpha (padrao: 0.2 0.4 0.6 0.8 1.0)",
    )
    parser.add_argument(
        "--algorithms",
        nargs="+",
        choices=["exato", "greedy2", "greedy2_dfs"],
        default=["exato", "greedy2", "greedy2_dfs"],
        help="Algoritmos a executar (padrao: exato greedy2 greedy2_dfs)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=300,
        help="Tempo limite por algoritmo em segundos (padrao: 300; 0 desativa)",
    )
    parser.add_argument(
        "--output-csv",
        default=DEFAULT_OUTPUT_CSV,
        help=f"Arquivo CSV de saida (padrao: {DEFAULT_OUTPUT_CSV})",
    )
    parser.add_argument(
        "--output-txt",
        default=DEFAULT_OUTPUT_TXT,
        help=f"Arquivo TXT de saida (padrao: {DEFAULT_OUTPUT_TXT})",
    )

    args = parser.parse_args()

    sizes = args.sizes if args.sizes is not None else (None if args.all_instances else DEFAULT_SIZES)

    run_benchmark(
        instances_dir=args.instances_dir,
        sizes=sizes,
        alphas=args.alphas,
        algorithms=args.algorithms,
        timeout=args.timeout,
        output_csv=args.output_csv,
        output_txt=args.output_txt,
        all_files=args.all_instances,
        min_n=args.min_n,
        max_n=args.max_n,
        instance_filter=args.instances,
    )


if __name__ == "__main__":
    main()
