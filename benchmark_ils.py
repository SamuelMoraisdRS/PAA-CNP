#!/usr/bin/env python3
"""
Benchmark do ILS no CNP — execucao unica: 10 runs por instancia.

Sem opcoes de linha de comando: o script sempre executa 10 runs em cada
uma das 16 instancias de Ventresca (2012), com K e KBV de Zhou et al. (2019).

"""

from __future__ import annotations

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

from algorithms.ils import PARAMETROS_PADRAO, ils
from f_function import f_function
from graph import Graph

# ===========================================================================
# Configuracao fixa (sem CLI)
# ===========================================================================
INSTANCES_DIR = os.path.join(BASE_DIR, "Ventresca")
RESULTS_DIR = os.path.join(BASE_DIR, "resultados/ILS")
RUNS_CSV = os.path.join(RESULTS_DIR, "ils_runs.csv")
SUMMARY_CSV = os.path.join(RESULTS_DIR, "ils_summary.csv")
TXT = os.path.join(RESULTS_DIR, "ils_benchmark.txt")

N_RUNS = 10
SEEDS = list(range(N_RUNS))            # 0..9

TEMPO_LIMITE = PARAMETROS_PADRAO["tempo_limite"]        # segundos (timeout por run)
MAX_SEM_MELHORA = PARAMETROS_PADRAO["max_sem_melhora"]  # parada por convergencia (ajuste_ils.py)
# O ILS so confere o tempo entre iteracoes, entao uma run pode passar um pouco de TEMPO_LIMITE.
SAFETY_TIMEOUT = 2 * TEMPO_LIMITE      # margem de seguranca (rede de protecao contra travamento)

# 16 instancias de Ventresca (2012), K e KBV de Zhou et al. (2019).
# Para ER2344, WS250, WS500, WS1000 e WS1500, o KBV e o do MACNP (melhor global).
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
    """Lancada se o ILS travar (rede de seguranca)."""


@contextmanager
def time_limit(seconds: int):
    """Aborta a execucao se ela ultrapassar 'seconds' (caso o ILS trave)."""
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


def executar_ils_uma_run(graph: Graph, k: int, seed: int) -> dict:
    """
    Executa uma run do ILS com semente fixa.

    Usa TEMPO_LIMITE (600 s) como orcamento interno do ILS; na pratica,
    a run termina antes por MAX_SEM_MELHORA. SAFETY_TIMEOUT e a rede de
    protecao contra travamento (o dobro do orcamento).
    """
    import random

    rng = random.Random(seed)
    start = time.perf_counter()

    try:
        with time_limit(SAFETY_TIMEOUT):
            S, f_val, n_iter, motivo = ils(
                graph,
                k,
                tempo_limite=TEMPO_LIMITE,
                max_sem_melhora=MAX_SEM_MELHORA,
                rng=rng,
            )
        elapsed = time.perf_counter() - start
        # confere a solucao: no maximo K vertices e f recalculado igual ao informado
        confere = len(S) <= k and f_function(graph, set(S)) == f_val
        return {
            "f_obtido": f_val if confere else None,
            "tempo_s": elapsed,
            "iteracoes": n_iter,
            "motivo_parada": motivo,
            "status": "OK" if confere else "ERROR: solucao nao confere",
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


def listar_instancias(instances_dir: str) -> list[tuple[str, str, int, int, int, int]]:
    """Lista as 16 instancias cujo .txt existe em 'instances_dir'."""
    selecionadas = []
    for nome, (n, m, K, kbv) in INSTANCIAS_ZHOU.items():
        filepath = os.path.join(instances_dir, f"{nome}.txt")
        if not os.path.exists(filepath):
            print(f"[AVISO] Ignorando {nome}: {filepath} nao encontrado")
            continue
        selecionadas.append((nome, filepath, n, m, K, kbv))
    selecionadas.sort(key=lambda x: (x[2], x[0]))
    return selecionadas


def _agregar(df_runs: pd.DataFrame) -> pd.DataFrame:
    """DataFrame resumo (uma linha por instancia)."""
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
    summary["gap_melhor_pct"] = 100.0 * (summary["f_melhor"] - summary["kbv"]) / summary["kbv"]
    summary["gap_media_pct"] = 100.0 * (summary["f_media"] - summary["kbv"]) / summary["kbv"]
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
    return summary[
        [
            "instancia", "n", "m", "K", "kbv", "n_runs",
            "tempo_medio", "tempo_min", "tempo_max",
            "f_melhor", "f_media", "f_pior",
            "gap_melhor_pct", "gap_media_pct",
            "hits_melhor", "hits_kbv",
            "iteracoes_media", "n_convergencia",
        ]
    ]


def _gerar_txt(df_summary: pd.DataFrame) -> str:
    """Relatorio formatado (tabela + sumario) como string."""
    n_total = int(df_summary["n_runs"].sum())
    n_conv = int(df_summary["n_convergencia"].sum())
    hits_kbv = int(df_summary["hits_kbv"].sum())
    pct_conv = (100.0 * n_conv / n_total) if n_total > 0 else 0.0
    pct_kbv = (100.0 * hits_kbv / n_total) if n_total > 0 else 0.0

    linhas = [
        "BENCHMARK ILS — PROBLEMA DOS NOS CRITICOS",
        f"Data: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Instancias: {len(df_summary)} de Ventresca (2012), K/KBV de Zhou et al. (2019)",
        f"Configuracao: {N_RUNS} runs x {TEMPO_LIMITE}s, "
        f"max_sem_melhora={MAX_SEM_MELHORA}, seeds={SEEDS[0]}..{SEEDS[-1]}",
        "",
        df_summary.to_string(index=False, float_format=lambda v: f"{v:.4f}"),
        "",
        "RESUMO ESTATISTICO",
        "-" * 70,
        f"Execucoes totais: {n_total}",
        f"Execucoes que pararam por convergencia: {n_conv} ({pct_conv:.1f}%)",
        f"Acertos do KBV: {hits_kbv}/{n_total} ({pct_kbv:.1f}%)",
        "",
        f"Gap (melhor) — media: {df_summary['gap_melhor_pct'].mean():+.2f}% "
        f"| max: {df_summary['gap_melhor_pct'].max():+.2f}% "
        f"| min: {df_summary['gap_melhor_pct'].min():+.2f}%",
        f"Gap (media)  — media: {df_summary['gap_media_pct'].mean():+.2f}% "
        f"| max: {df_summary['gap_media_pct'].max():+.2f}% "
        f"| min: {df_summary['gap_media_pct'].min():+.2f}%",
        "-" * 70,
    ]
    return "\n".join(linhas)


def run_benchmark() -> None:
    """Executa N_RUNS runs x 16 instancias. Sem parametros."""
    instancias = listar_instancias(INSTANCES_DIR)
    if not instancias:
        print(f"Nenhuma instancia encontrada em {INSTANCES_DIR}.")
        return

    for p in (RUNS_CSV, SUMMARY_CSV, TXT):
        os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)

    print("=" * 90)
    print("BENCHMARK ILS — 16 instancias de Ventresca (2012)")
    print(f"Data: {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"Diretorio: {INSTANCES_DIR}")
    print(f"Configuracao: {N_RUNS} runs x ate {TEMPO_LIMITE}s (convergencia em max_sem_melhora={MAX_SEM_MELHORA})")
    print(f"Seeds: {SEEDS}")
    print(f"AVISO: tempo total estimado em ~8 h (i7-11850H); ER2344, WS1000 e WS1500 usam o limite de tempo.")
    print(f"       Ctrl+C para interromper (dados parciais serao salvos).")
    print("=" * 90)

    rows = []
    t_inicio = time.perf_counter()

    interrompido = False
    try:
        for idx, (nome, filepath, _, _, K, kbv) in enumerate(instancias, 1):
            graph = Graph(filepath)
            n, m = graph.num_vertices(), sum(len(a) for a in graph.adj_list) // 2
            print(f"\n[{idx}/{len(instancias)}] {nome} (n={n}, m={m}, K={K}, KBV={kbv})")

            for run_idx, seed in enumerate(SEEDS):
                res = executar_ils_uma_run(graph, K, seed)
                f_val = res["f_obtido"]
                gap = (
                    (100.0 * (f_val - kbv) / kbv)
                    if (res["status"] == "OK" and kbv > 0)
                    else None
                )
                rows.append(
                    {
                        "instancia": nome, "n": n, "m": m, "K": K, "kbv": kbv,
                        "run": run_idx, "seed": seed,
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
                        f"  run {run_idx + 1:>2}/{N_RUNS} (seed={seed:>2}): "
                        f"f={f_val:<9} gap={gap:+7.2f}% "
                        f"t={res['tempo_s']:6.1f}s iter={res['iteracoes']:>4} "
                        f"({res['motivo_parada']})"
                    )
                else:
                    print(
                        f"  run {run_idx + 1:>2}/{N_RUNS} (seed={seed:>2}): "
                        f"{res['status']} t={res['tempo_s']:.1f}s"
                    )
    except KeyboardInterrupt:
        interrompido = True
        print("\n[AVISO] Interrompido (Ctrl+C): salvando as execucoes concluidas.")
        if not rows:
            return

    elapsed = time.perf_counter() - t_inicio

    # ===== DataFrames e saída =====
    df_runs = pd.DataFrame(rows)
    df_summary = _agregar(df_runs)

    df_runs.to_csv(RUNS_CSV, index=False, float_format="%.4f")
    df_summary.to_csv(SUMMARY_CSV, index=False, float_format="%.4f")
    with open(TXT, "w", encoding="utf-8") as f:
        f.write(_gerar_txt(df_summary))

    situacao = "INTERROMPIDO" if interrompido else "OK"
    print(f"\n[{situacao}] {df_runs['instancia'].nunique()} instancias processadas em {elapsed / 3600:.2f} h")
    print("\n" + df_summary.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"\n[OK] {RUNS_CSV}")
    print(f"[OK] {SUMMARY_CSV}")
    print(f"[OK] {TXT}")


if __name__ == "__main__":
    run_benchmark()
