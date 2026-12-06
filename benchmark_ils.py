#!/usr/bin/env python3

from __future__ import annotations

import argparse
import os
import signal
import sys
import time
from contextlib import contextmanager
from datetime import datetime

import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from algorithms.ils import ils
from graph import Graph

DEFAULT_INSTANCES_DIR = os.path.join(BASE_DIR, "Ventresca")
DEFAULT_RESULTS_DIR = os.path.join(BASE_DIR, "resultados/ILS")
DEFAULT_RUNS_CSV = os.path.join(DEFAULT_RESULTS_DIR, "ils_runs.csv")
DEFAULT_SUMMARY_CSV = os.path.join(DEFAULT_RESULTS_DIR, "ils_summary.csv")
DEFAULT_TXT = os.path.join(DEFAULT_RESULTS_DIR, "ils_benchmark.txt")

# 16 instâncias de Ventresca (2012), K e KBV de Zhou et al. (2019).
# Para ER2344, WS250, WS500, WS1000 e WS1500, o KBV é o do MACNP (melhor global).
INSTANCIAS_ZHOU = {
    "BarabasiAlbert_n500m1": (500, 499, 50, 195),
    "BarabasiAlbert_n1000m1": (1000, 999, 75, 558),
    "BarabasiAlbert_n2500m1": (2500, 2499, 100, 3704),
    "BarabasiAlbert_n5000m1": (5000, 4999, 150, 10196),
    "ErdosRenyi_n250": (235, 350, 50, 295),
    "ErdosRenyi_n500": (466, 700, 80, 1524),
    "ErdosRenyi_n1000": (941, 1400, 140, 5012),
    "ErdosRenyi_n2500": (2344, 3500, 200, 902498),
    "ForestFire_n250": (250, 514, 50, 194),
    "ForestFire_n500": (500, 828, 110, 257),
    "ForestFire_n1000": (1000, 1817, 150, 1260),
    "ForestFire_n2000": (2000, 3413, 200, 4545),
    "WattsStrogatz_n250": (250, 1246, 70, 3083),
    "WattsStrogatz_n500": (500, 1496, 125, 2072),
    "WattsStrogatz_n1000": (1000, 4996, 200, 109807),
    "WattsStrogatz_n1500": (1500, 4498, 265, 13098),
}


class TimeoutException(Exception):
    """Lançada se o ILS travar (rede de segurança)."""


@contextmanager
def time_limit(seconds: int):
    """Aborta a execução se ela ultrapassar 'seconds' (caso o ILS trave)."""
    if seconds <= 0 or not hasattr(signal, "SIGALRM"):
        yield
        return

    def _handler(signum, frame):
        raise TimeoutException(f"Tempo limite de {seconds}s atingido")

    prev = signal.signal(signal.SIGALRM, _handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prev)


def executar_ils_uma_run(graph, k, tempo_limite, max_sem_melhora, seed):
    """
    Executa uma run do ILS com semente fixa.
    Retorna dict com os campos de uma linha do CSV bruto.
    """
    import random

    rng = random.Random(seed)
    margem = max(30, int(tempo_limite * 2) + 10)
    start = time.perf_counter()

    try:
        with time_limit(margem):
            S, f_val, n_iter, motivo = ils(
                graph,
                k,
                tempo_limite=tempo_limite,
                max_sem_melhora=max_sem_melhora,
                rng=rng,
            )
        elapsed = time.perf_counter() - start
        return {
            "f_obtido": f_val,
            "tempo_s": elapsed,
            "iteracoes": n_iter,
            "motivo_parada": motivo,
            "status": "OK",
            "removidos": "|".join(str(v) for v in sorted(S)) if S else "",
        }
    except TimeoutException:
        return {
            "f_obtido": None,
            "tempo_s": time.perf_counter() - start,
            "iteracoes": 0,
            "motivo_parada": "hang",
            "status": "TIMEOUT_EXTERNO",
            "removidos": "",
        }
    except Exception as exc:
        return {
            "f_obtido": None,
            "tempo_s": time.perf_counter() - start,
            "iteracoes": 0,
            "motivo_parada": "erro",
            "status": f"ERROR: {exc}",
            "removidos": "",
        }


def listar_instancias(instances_dir, instance_filter=None):
    """Filtra as 16 instâncias para as quais o arquivo .txt existe."""
    selecionadas = []
    for nome, (n, m, K, kbv) in INSTANCIAS_ZHOU.items():
        if instance_filter and nome not in instance_filter:
            continue
        filepath = os.path.join(instances_dir, f"{nome}.txt")
        if not os.path.exists(filepath):
            print(f"[AVISO] Ignorando {nome}: {filepath} não encontrado")
            continue
        selecionadas.append((nome, filepath, n, m, K, kbv))
    selecionadas.sort(key=lambda x: (x[2], x[0]))
    return selecionadas


def _agregar(df_runs: pd.DataFrame) -> pd.DataFrame:
    """Constrói o DataFrame resumo (uma linha por instância)."""
    summary = df_runs.groupby(["instancia", "n", "m", "K", "kbv"], as_index=False).agg(
        n_runs=("f_obtido", "count"),
        tempo_medio=("tempo_s", "mean"),
        tempo_min=("tempo_s", "min"),
        tempo_max=("tempo_s", "max"),
        f_melhor=("f_obtido", "min"),
        f_media=("f_obtido", "mean"),
        f_pior=("f_obtido", "max"),
        iteracoes_media=("iteracoes", "mean"),
        n_convergencia=("motivo_parada", lambda s: int((s == "convergencia").sum())),
    )
    # Gaps contra o KBV
    summary["gap_melhor_pct"] = (
        100.0 * (summary["f_melhor"] - summary["kbv"]) / summary["kbv"]
    )
    summary["gap_media_pct"] = (
        100.0 * (summary["f_media"] - summary["kbv"]) / summary["kbv"]
    )
    # HITS: quantas runs atingiram o melhor da instância e o KBV
    hits_melhor = (
        df_runs.assign(
            hit=df_runs["f_obtido"]
            == df_runs.groupby("instancia")["f_obtido"].transform("min")
        )
        .groupby("instancia")["hit"]
        .sum()
    )
    hits_kbv = (
        df_runs.assign(hit=df_runs["f_obtido"] == df_runs["kbv"])
        .groupby("instancia")["hit"]
        .sum()
    )
    summary = summary.merge(hits_melhor.rename("hits_melhor"), on="instancia")
    summary = summary.merge(hits_kbv.rename("hits_kbv"), on="instancia")
    # Colunas na ordem do relatório
    return summary[
        [
            "instancia",
            "n",
            "m",
            "K",
            "kbv",
            "n_runs",
            "tempo_medio",
            "tempo_min",
            "tempo_max",
            "f_melhor",
            "f_media",
            "f_pior",
            "gap_melhor_pct",
            "gap_media_pct",
            "hits_melhor",
            "hits_kbv",
            "iteracoes_media",
            "n_convergencia",
        ]
    ]


def _gerar_txt(
    df_summary: pd.DataFrame, n_runs, tempo_limite, max_sem_melhora, seed_base
) -> str:
    """Relatório formatado (tabela + sumário) como string."""
    n_total = int(df_summary["n_runs"].sum())
    n_conv = int(df_summary["n_convergencia"].sum())
    hits_kbv = int(df_summary["hits_kbv"].sum())
    pct_conv = (100.0 * n_conv / n_total) if n_total > 0 else 0.0
    pct_kbv = (100.0 * hits_kbv / n_total) if n_total > 0 else 0.0

    linhas = [
        "BENCHMARK ILS — PROBLEMA DOS NÓS CRÍTICOS",
        f"Data: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Instâncias: {len(df_summary)} de Ventresca (2012), K/KBV de Zhou et al. (2019)",
        f"Parâmetros: {n_runs} runs × {tempo_limite}s, max_sem_melhora={max_sem_melhora}, seed_base={seed_base}",
        "",
        df_summary.to_string(index=False, float_format=lambda v: f"{v:.4f}"),
        "",
        "RESUMO ESTATÍSTICO",
        "-" * 70,
        f"Execuções totais: {n_total}",
        f"Execuções que pararam por convergência: {n_conv} ({pct_conv:.1f}%)",
        f"Acertos do KBV: {hits_kbv}/{n_total} ({pct_kbv:.1f}%)",
        "",
        f"Gap (melhor) — média: {df_summary['gap_melhor_pct'].mean():+.2f}% "
        f"| máx: {df_summary['gap_melhor_pct'].max():+.2f}% "
        f"| mín: {df_summary['gap_melhor_pct'].min():+.2f}%",
        f"Gap (média)  — média: {df_summary['gap_media_pct'].mean():+.2f}% "
        f"| máx: {df_summary['gap_media_pct'].max():+.2f}% "
        f"| mín: {df_summary['gap_media_pct'].min():+.2f}%",
        "-" * 70,
    ]
    return "\n".join(linhas)


def run_benchmark(
    instances_dir=DEFAULT_INSTANCES_DIR,
    n_runs=10,
    tempo_limite=60.0,
    max_sem_melhora=50,
    seed_base=42,
    output_runs_csv=DEFAULT_RUNS_CSV,
    output_summary_csv=DEFAULT_SUMMARY_CSV,
    output_txt=DEFAULT_TXT,
    instance_filter=None,
):
    instancias = listar_instancias(instances_dir, instance_filter)
    if not instancias:
        print("Nenhuma instância encontrada para os critérios informados.")
        return

    for p in (output_runs_csv, output_summary_csv, output_txt):
        os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)

    print("=" * 90)
    print("BENCHMARK ILS")
    print(f"Data: {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"Diretório: {instances_dir}")
    print(f"Instâncias ({len(instancias)}): {[i[0] for i in instancias]}")
    print(
        f"Configuração: {n_runs} runs × {tempo_limite}s, "
        f"max_sem_melhora={max_sem_melhora}, seed_base={seed_base}"
    )
    print("=" * 90)

    rows = []
    t_inicio = time.perf_counter()

    for idx, (nome, filepath, _, _, K, kbv) in enumerate(instancias, 1):
        graph = Graph(filepath)
        n, m = graph.num_vertices(), sum(len(a) for a in graph.adj_list) // 2
        print(f"\n[{idx}/{len(instancias)}] {nome} (n={n}, m={m}, K={K}, KBV={kbv})")

        for run in range(n_runs):
            seed = seed_base + run
            res = executar_ils_uma_run(graph, K, tempo_limite, max_sem_melhora, seed)
            f_val = res["f_obtido"]
            gap = (
                (100.0 * (f_val - kbv) / kbv)
                if (res["status"] == "OK" and kbv > 0)
                else None
            )
            rows.append(
                {
                    "instancia": nome,
                    "n": n,
                    "m": m,
                    "K": K,
                    "kbv": kbv,
                    "run": run,
                    "seed": seed,
                    "tempo_s": res["tempo_s"],
                    "f_obtido": f_val,
                    "gap_pct": gap,
                    "iteracoes": res["iteracoes"],
                    "motivo_parada": res["motivo_parada"],
                    "status": res["status"],
                    "removidos": res["removidos"],
                }
            )
            if res["status"] == "OK":
                print(
                    f"  run {run + 1:>3}/{n_runs}: f={f_val:<9} "
                    f"gap={gap:+7.2f}% t={res['tempo_s']:6.2f}s "
                    f"iter={res['iteracoes']:>4} ({res['motivo_parada']})"
                )
            else:
                print(
                    f"  run {run + 1:>3}/{n_runs}: {res['status']} "
                    f"t={res['tempo_s']:.2f}s"
                )

    elapsed = time.perf_counter() - t_inicio

    # ===== DataFrames =====
    df_runs = pd.DataFrame(rows)
    df_summary = _agregar(df_runs)

    df_runs.to_csv(output_runs_csv, index=False, float_format="%.4f")
    df_summary.to_csv(output_summary_csv, index=False, float_format="%.4f")
    with open(output_txt, "w", encoding="utf-8") as f:
        f.write(
            _gerar_txt(df_summary, n_runs, tempo_limite, max_sem_melhora, seed_base)
        )

    print(f"\n[OK] {len(instancias)} instâncias processadas em {elapsed / 60:.1f} min")
    print("\n" + df_summary.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"\n[OK] {output_runs_csv}")
    print(f"[OK] {output_summary_csv}")
    print(f"[OK] {output_txt}")


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark do ILS no CNP — 16 instâncias de Ventresca (2012)."
    )
    parser.add_argument("--instances-dir", default=DEFAULT_INSTANCES_DIR)
    parser.add_argument(
        "--instances",
        nargs="+",
        default=None,
        help="Filtra instâncias específicas (nomes).",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=10,
        help="Número de runs por instância (padrão: 10).",
    )
    parser.add_argument(
        "--tempo",
        type=float,
        default=60.0,
        help="Tempo limite por run em segundos (padrão: 60).",
    )
    parser.add_argument(
        "--max-sem-melhora",
        type=int,
        default=50,
        help="Iterações sem melhoria antes de parar (padrão: 50).",
    )
    parser.add_argument(
        "--seed", type=int, default=42, help="Seed base; run i usa seed+i (padrão: 42)."
    )
    parser.add_argument("--output-runs-csv", default=DEFAULT_RUNS_CSV)
    parser.add_argument("--output-summary-csv", default=DEFAULT_SUMMARY_CSV)
    parser.add_argument("--output-txt", default=DEFAULT_TXT)
    parser.add_argument(
        "--quick", action="store_true", help="Modo rápido (3 runs × 15 s) para testes."
    )
    args = parser.parse_args()

    if args.quick:
        args.runs, args.tempo = 3, 15.0

    run_benchmark(
        instances_dir=args.instances_dir,
        n_runs=args.runs,
        tempo_limite=args.tempo,
        max_sem_melhora=args.max_sem_melhora,
        seed_base=args.seed,
        output_runs_csv=args.output_runs_csv,
        output_summary_csv=args.output_summary_csv,
        output_txt=args.output_txt,
        instance_filter=args.instances,
    )


if __name__ == "__main__":
    main()
