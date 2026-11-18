#!/usr/bin/env python3
"""
Script de benchmark para execucao dos algoritmos:
1. Algoritmo Exato (Programacao Dinamica em Arvores) - algorithms/exato.py
2. Heuristica Gulosa Ingenua (greedy2) - algorithms/greedy2.py
3. Heuristica Gulosa Otimizada por DFS (greedy2_dfs) - algorithms/greedy2_dfs.py

Entrada: arvores salvas em ./instancias-exato/
Parametros: K = floor(alpha * (n / 2)) para alpha em [0.2, 0.4, 0.6, 0.8, 1.0]
Saida: impressao em tela, arquivo TXT formatado e arquivo CSV em ./resultados/

Com --retomar, as configuracoes (instancia, alpha) ja concluidas no CSV de saida
sao mantidas e nao sao executadas de novo.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from datetime import datetime
import math
import os
import platform
import re
import signal
import statistics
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
from f_function import f_function

DEFAULT_INSTANCES_DIR = os.path.join(BASE_DIR, "instancias-exato")
DEFAULT_RESULTS_DIR = os.path.join(BASE_DIR, "resultados")
DEFAULT_OUTPUT_CSV = os.path.join(DEFAULT_RESULTS_DIR, "benchmark_exato.csv")
DEFAULT_OUTPUT_TXT = os.path.join(DEFAULT_RESULTS_DIR, "benchmark_exato.txt")

DEFAULT_ALPHAS = [0.2, 0.4, 0.6, 0.8, 1.0]
DEFAULT_SIZES = [100, 200, 300, 400, 500, 600, 700, 800, 900, 1000]
DEFAULT_SEEDS = [42]  # semente das instancias n_<n>.txt (ver gerador_instancias_exato.py)

# n_<n>.txt (semente 42) ou n_<n>_s<semente>.txt
PADRAO_NOME = re.compile(r"^n_(\d+)(?:_s(\d+))?$")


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
    seeds: list[int] | None = DEFAULT_SEEDS,
) -> list[tuple[str, str, int]]:
    """
    Descobre e filtra instancias validas de arvores na pasta indicada.
    Retorna lista de tuplas (nome_instancia, caminho_arquivo, n).
    O filtro de sementes nao se aplica quando instancias sao pedidas pelo nome.
    """
    if not os.path.isdir(instances_dir):
        raise FileNotFoundError(f"Diretorio de instancias nao encontrado: {instances_dir}")

    candidates = [f for f in os.listdir(instances_dir) if f.endswith(".txt")]
    candidates.sort(key=natural_key)

    instancias = []
    for filename in candidates:
        filepath = os.path.join(instances_dir, filename)
        name = filename[:-4]

        # Extrai n (e a semente) a partir do nome ou n da primeira linha do arquivo
        semente = None
        match = PADRAO_NOME.match(name)
        if match:
            n = int(match.group(1))
            semente = int(match.group(2)) if match.group(2) else DEFAULT_SEEDS[0]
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
        if not instance_filter and seeds is not None and semente not in seeds:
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
    """
    Executa o algoritmo exato (dp_cnp, com reconstrucao da solucao) com medicao de
    tempo via perf_counter. Fora da medicao, confere que o conjunto reconstruido tem
    K vertices e que f_function(conjunto) e igual ao valor otimo informado.
    """
    start = time.perf_counter()
    try:
        with time_limit(timeout):
            f_val, removidos = dp_cnp(arvore, k)
        elapsed = time.perf_counter() - start
        if len(set(removidos)) != k or f_function(graph, set(removidos)) != f_val:
            return "ERROR", elapsed, "ERROR: solucao reconstruida nao confere com o valor otimo"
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


def descrever_plataforma() -> str:
    """Resumo da plataforma de teste (para reprodutibilidade), so com a biblioteca padrao."""
    cpu = platform.processor() or platform.machine()
    ram = ""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for linha in f:
                if linha.startswith("model name"):
                    cpu = linha.split(":", 1)[1].strip()
                    break
        with open("/proc/meminfo", encoding="utf-8") as f:
            kb = int(f.readline().split()[1])
            ram = f" | RAM: {kb / 1024 / 1024:.1f} GB"
    except (OSError, ValueError, IndexError):
        pass
    return (
        f"Python {platform.python_version()} ({platform.python_implementation()}) | "
        f"{platform.system()} {platform.release()} | "
        f"CPU: {cpu} ({os.cpu_count()} núcleos lógicos){ram}"
    )


def calcular_gaps(linha: dict, algoritmos: list[str]) -> None:
    """Preenche na linha os gaps das heuristicas em relacao ao exato."""
    if "exato" not in algoritmos:
        return
    for heur in ("greedy2", "greedy2_dfs"):
        if heur in algoritmos:
            gap = calcular_gap(linha[f"f_{heur}"], linha["f_exato"])
            linha[f"gap_{heur}"] = gap
            linha[f"gap_{heur}_pct"] = gap.rstrip("%") if gap != "-" else "-"


def campos_csv(algoritmos: list[str]) -> list[str]:
    campos = ["instancia", "n", "m", "alpha", "k"]
    for alg in algoritmos:
        campos.extend([f"f_{alg}", f"tempo_{alg}_s", f"status_{alg}"])
    if "exato" in algoritmos:
        for heur in ("greedy2", "greedy2_dfs"):
            if heur in algoritmos:
                campos.append(f"gap_{heur}_pct")
    return campos


def linha_para_csv(linha: dict, algoritmos: list[str]) -> dict:
    row = {c: linha[c] for c in ("instancia", "n", "m", "alpha", "k")}
    for alg in algoritmos:
        row[f"f_{alg}"] = linha[f"f_{alg}"]
        row[f"tempo_{alg}_s"] = f"{linha[f'tempo_{alg}']:.6f}"
        row[f"status_{alg}"] = linha[f"status_{alg}"]
    if "exato" in algoritmos:
        for heur in ("greedy2", "greedy2_dfs"):
            if heur in algoritmos:
                row[f"gap_{heur}_pct"] = linha.get(f"gap_{heur}_pct", "-")
    return row


def chave_execucao(instancia: str, alpha: float) -> tuple[str, float]:
    return instancia, round(float(alpha), 6)


def carregar_csv_anterior(caminho: str, algoritmos: list[str]) -> dict:
    """
    Le um CSV de execucao anterior (para --retomar). Retorna {(instancia, alpha): linha}.
    Linhas sem as colunas dos algoritmos pedidos sao ignoradas. Cada linha recebe
    '_completa' = True se todos os algoritmos terminaram com status OK.
    """
    anteriores = {}
    if not os.path.exists(caminho):
        return anteriores
    with open(caminho, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                linha = {
                    "instancia": row["instancia"],
                    "n": int(row["n"]),
                    "m": int(row["m"]),
                    "alpha": float(row["alpha"]),
                    "k": int(row["k"]),
                }
                completa = True
                for alg in algoritmos:
                    status = row[f"status_{alg}"]
                    linha[f"status_{alg}"] = status
                    linha[f"tempo_{alg}"] = float(row[f"tempo_{alg}_s"])
                    if status == "OK":
                        linha[f"f_{alg}"] = int(row[f"f_{alg}"])
                    else:
                        linha[f"f_{alg}"] = row[f"f_{alg}"]
                        completa = False
            except (KeyError, ValueError, TypeError):
                continue
            calcular_gaps(linha, algoritmos)
            linha["_completa"] = completa
            anteriores[chave_execucao(linha["instancia"], linha["alpha"])] = linha
    return anteriores


def formatar_agregado(linhas: list[dict], algoritmos: list[str]) -> str | None:
    """
    Tabela de media e desvio padrao por (n, alpha), agregando as varias sementes
    (instancias n_<n>.txt e n_<n>_s<semente>.txt). So e gerada se algum grupo tiver
    mais de uma instancia.
    """
    if "exato" not in algoritmos:
        return None
    grupos: dict[tuple[int, float], list[dict]] = {}
    for r in linhas:
        if r["status_exato"] == "OK":
            grupos.setdefault((r["n"], round(r["alpha"], 6)), []).append(r)
    if not any(len(g) > 1 for g in grupos.values()):
        return None

    def media_desvio(valores: list[float]) -> str:
        if not valores:
            return "-"
        desvio = statistics.stdev(valores) if len(valores) > 1 else 0.0
        return f"{statistics.mean(valores):.2f} ± {desvio:.2f}"

    heurs = [h for h in ("greedy2", "greedy2_dfs") if h in algoritmos]
    rotulo = {"greedy2": "Gap_G2 (%)", "greedy2_dfs": "Gap_DFS (%)"}
    header = f"{'n':>5} | {'alpha':>5} | {'K':>5} | {'#inst':>5} | {'T_Exato (s)':>20}"
    for h in heurs:
        header += f" | {rotulo[h]:>18}"
    out = [
        "MÉDIA ± DESVIO PADRÃO POR (n, alpha) — várias sementes",
        "=" * len(header),
        header,
        "-" * len(header),
    ]
    for (n, alpha), grupo in sorted(grupos.items()):
        tempos = [r["tempo_exato"] for r in grupo]
        linha = (
            f"{n:>5} | {alpha:>5.1f} | {grupo[0]['k']:>5} | {len(grupo):>5} | "
            f"{media_desvio(tempos):>20}"
        )
        for h in heurs:
            gaps = []
            for r in grupo:
                if r[f"status_{h}"] != "OK":
                    continue
                f_opt, f_h = r["f_exato"], r[f"f_{h}"]
                if f_opt > 0:
                    gaps.append(100.0 * (f_h - f_opt) / f_opt)
                elif f_h == 0:
                    gaps.append(0.0)
            linha += f" | {media_desvio(gaps):>18}"
        out.append(linha)
    out.append("=" * len(header))
    return "\n".join(out)


def caminho_livre(caminho: str, sufixo: str) -> str:
    """Se o arquivo ja existe, devolve o mesmo nome com um sufixo (para nao sobrescrever)."""
    if not os.path.exists(caminho):
        return caminho
    raiz, ext = os.path.splitext(caminho)
    return f"{raiz}_{sufixo}{ext}"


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
    seeds: list[int] | None = DEFAULT_SEEDS,
    retomar: bool = False,
    sobrescrever: bool = False,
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
        seeds=seeds,
    )

    if not instancias:
        print("Nenhuma instância encontrada para os critérios informados.")
        return

    os.makedirs(os.path.dirname(os.path.abspath(output_csv)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_txt)), exist_ok=True)

    # Resultados anteriores: com --retomar, mantem o que ja foi concluido.
    # Sem --retomar e sem --sobrescrever, nunca apaga um resultado existente:
    # grava em arquivos novos, com a data/hora no nome.
    anteriores = {}
    if retomar:
        anteriores = carregar_csv_anterior(output_csv, algorithms)
    elif not sobrescrever:
        sufixo = datetime.now().strftime("%Y%m%d-%H%M%S")
        novo_csv = caminho_livre(output_csv, sufixo)
        novo_txt = caminho_livre(output_txt, sufixo)
        if novo_csv != output_csv or novo_txt != output_txt:
            print(
                "[AVISO] Já existem resultados nos arquivos de saída; eles serão preservados.\n"
                "        Use --retomar para continuar a execução anterior ou --sobrescrever para substituí-la."
            )
        output_csv, output_txt = novo_csv, novo_txt

    selecionadas = {chave_execucao(inst[0], a) for inst in instancias for a in alphas}
    # mantidas: execucoes completas, ou de fora da selecao atual (preservadas como estao)
    mantidas = {
        chave: linha
        for chave, linha in anteriores.items()
        if linha["_completa"] or chave not in selecionadas
    }

    # Inicia o arquivo CSV (regravando primeiro as execucoes mantidas)
    csv_file = open(output_csv, "w", newline="", encoding="utf-8")
    csv_writer = csv.DictWriter(csv_file, fieldnames=campos_csv(algorithms))
    csv_writer.writeheader()
    for linha in mantidas.values():
        csv_writer.writerow(linha_para_csv(linha, algorithms))
    csv_file.flush()

    pendentes = sum(1 for chave in selecionadas if chave not in mantidas)
    contador = 0
    linhas_resultados = list(mantidas.values())

    print("=" * 80)
    print("INICIANDO BENCHMARK CNP EM ÁRVORES")
    print(f"Data/Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Plataforma: {descrever_plataforma()}")
    print(f"Diretório de instâncias: {instances_dir}")
    print(f"Instâncias selecionadas ({len(instancias)}): {[inst[0] for inst in instancias]}")
    print(f"Valores de alpha ({len(alphas)}): {alphas}")
    print(f"Algoritmos: {algorithms}")
    print(f"Timeout por algoritmo: {timeout} s (0 = sem timeout)")
    if retomar:
        print(f"Retomando: {len(selecionadas) - pendentes} execuções já concluídas serão puladas")
    print(f"Execuções a fazer: {pendentes}")
    print(f"Arquivo CSV: {output_csv}")
    print(f"Arquivo TXT: {output_txt}")
    print("=" * 80)

    try:
        for inst_name, filepath, n in instancias:
            if all(chave_execucao(inst_name, a) in mantidas for a in alphas):
                continue

            graph = Graph(filepath)
            m = graph.num_edges()

            # Cria objeto Arvore para o algoritmo exato (se necessario)
            arvore = Arvore(graph) if "exato" in algorithms else None

            for alpha in alphas:
                if chave_execucao(inst_name, alpha) in mantidas:
                    continue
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
                    f"[{contador:>3}/{pendentes}] {inst_name:<8} (n={n}, a={alpha:.1f}, k={k}):"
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
                calcular_gaps(linha, algorithms)

                # Imprime progresso em tempo real na tela
                print(" | ".join(log_parts), flush=True)

                # Salva linha incremental no CSV
                csv_writer.writerow(linha_para_csv(linha, algorithms))
                csv_file.flush()

                linhas_resultados.append(linha)

    except KeyboardInterrupt:
        print("\n[AVISO] Benchmark interrompido pelo usuário! Salvando dados parciais...")
    finally:
        csv_file.close()

    if not linhas_resultados:
        print("Nenhum resultado gerado.")
        return

    linhas_resultados.sort(key=lambda r: (r["n"], natural_key(r["instancia"]), r["alpha"]))

    # Gera relatorio consolidado para exibicao e arquivo TXT
    tabela_txt = formatar_tabela_relatorio(linhas_resultados, algorithms)
    agregado_txt = formatar_agregado(linhas_resultados, algorithms)
    stats_txt = formatar_estatisticas(linhas_resultados, algorithms)

    relatorio_completo = (
        f"RELATÓRIO DE BENCHMARK — PROBLEMA DOS NÓS CRÍTICOS (CNP EM ÁRVORES)\n"
        f"Data de Execução: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"Plataforma: {descrever_plataforma()}\n"
        f"Diretório de instâncias: {instances_dir}\n"
        f"Algoritmos testados: {', '.join(EXECUTORES[a][0] for a in algorithms)}\n"
        f"Timeout por algoritmo: {timeout} s (0 = sem timeout)\n\n"
        f"{tabela_txt}\n\n"
        + (f"{agregado_txt}\n\n" if agregado_txt else "")
        + f"{stats_txt}\n"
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
        "--sementes",
        nargs="+",
        type=int,
        default=DEFAULT_SEEDS,
        help="Sementes das instancias a usar (padrao: 42 = arquivos n_<n>.txt; "
        "outras = n_<n>_s<semente>.txt)",
    )
    parser.add_argument(
        "--retomar",
        action="store_true",
        help="Mantem as execucoes ja concluidas no CSV de saida e roda so as que faltam",
    )
    parser.add_argument(
        "--sobrescrever",
        action="store_true",
        help="Substitui o CSV/TXT de saida existente (sem esta opcao, um resultado "
        "existente e preservado e a saida vai para um arquivo com data/hora no nome)",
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
        seeds=args.sementes,
        retomar=args.retomar,
        sobrescrever=args.sobrescrever,
    )


if __name__ == "__main__":
    main()
