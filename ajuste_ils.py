#!/usr/bin/env python3
"""
Ajuste de parametros do ILS (algorithms/ils.py). Usa apenas a biblioteca padrao.

O ILS tem um parametro de busca: max_sem_melhora (quantas iteracoes seguidas sem melhorar a
melhor solucao antes de parar). A busca local (primeira melhoria na vizinhanca N1), a
perturbacao (cobertura de vertices do maior componente + regra gulosa 1) e a aceitacao
(f(S') <= f(S)) nao tem parametros numericos.

Conjunto de ajuste: os 4 menores grafos de Ventresca, um de cada modelo (BA500, ER235,
FF250, WS250), e a arvore n_500 com K = 100 (alfa = 0,4), cujo otimo (227) foi calculado
pelo algoritmo exato do trabalho 2. Sementes 1000 a 1004 (o benchmark usa 0 a 29).
Tempo limite de 60 s por execucao.

Grade: max_sem_melhora em {25, 50, 100, 200, 400}.
Criterio: o menor max_sem_melhora cujo gap medio (media, sobre as instancias, do gap da
media das execucoes) fica a no maximo 0,5 ponto percentual do menor gap medio da grade.
Valores maiores so aumentam o tempo, com ganho pequeno.

Saidas: resultados/ILS/ajuste.csv (uma linha por execucao) e resultados/ILS/ajuste.txt.

Uso: python3 ajuste_ils.py
"""

from __future__ import annotations

import csv
import os
import platform
import random
import statistics
import sys
import time
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from algorithms.ils import ils
from f_function import f_function
from graph import Graph

RESULTS_DIR = os.path.join(BASE_DIR, "resultados", "ILS")

# (nome, arquivo, K, referencia): KBV de Zhou et al. (2019) ou otimo do algoritmo exato
INSTANCIAS_AJUSTE = [
    ("BarabasiAlbert_n500m1", "Ventresca/BarabasiAlbert_n500m1.txt", 50, 195),
    ("ErdosRenyi_n250", "Ventresca/ErdosRenyi_n250.txt", 50, 295),
    ("ForestFire_n250", "Ventresca/ForestFire_n250.txt", 50, 194),
    ("WattsStrogatz_n250", "Ventresca/WattsStrogatz_n250.txt", 70, 3083),
    ("n_500 (alfa=0,4)", "instancias-exato/n_500.txt", 100, 227),
]
GRADE_MAX_SEM_MELHORA = [25, 50, 100, 200, 400]
SEMENTES = list(range(1000, 1005))
TEMPO_LIMITE = 60
TOLERANCIA_PP = 0.5  # pontos percentuais


def gap(f, ref):
    return 100.0 * (f - ref) / ref if ref else 0.0


def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    grafos = {nome: Graph(os.path.join(BASE_DIR, arq)) for nome, arq, _, _ in INSTANCIAS_AJUSTE}
    linhas_csv = []
    resumo = {}  # msm -> (gap medio, tempo medio, detalhes por instancia)
    t_total = time.perf_counter()

    for msm in GRADE_MAX_SEM_MELHORA:
        print(f"\n=== max_sem_melhora = {msm} ===", flush=True)
        detalhes = []
        for nome, _, K, ref in INSTANCIAS_AJUSTE:
            g = grafos[nome]
            fs, tempos = [], []
            for seed in SEMENTES:
                t0 = time.perf_counter()
                S, f, n_iter, motivo = ils(g, K, max_sem_melhora=msm, tempo_limite=TEMPO_LIMITE,
                                           rng=random.Random(seed))
                dt = time.perf_counter() - t0
                if len(S) > K or f_function(g, S) != f:
                    raise RuntimeError(f"Solucao inconsistente em {nome}, semente {seed}")
                fs.append(f)
                tempos.append(dt)
                linhas_csv.append({"max_sem_melhora": msm, "instancia": nome, "K": K, "referencia": ref,
                                   "semente": seed, "f": f, "gap_pct": f"{gap(f, ref):.4f}",
                                   "tempo_s": f"{dt:.4f}", "iteracoes": n_iter, "motivo_parada": motivo})
            d = {"instancia": nome, "ref": ref, "melhor": min(fs), "media": statistics.mean(fs),
                 "gap_media": gap(statistics.mean(fs), ref), "tempo": statistics.mean(tempos)}
            detalhes.append(d)
            print(f"  {nome:<22} ref={ref:<6} melhor={d['melhor']:<6} media={d['media']:9.1f} "
                  f"gap_media={d['gap_media']:7.2f}% tempo={d['tempo']:6.1f}s", flush=True)
        resumo[msm] = (statistics.mean(d["gap_media"] for d in detalhes),
                       statistics.mean(d["tempo"] for d in detalhes), detalhes)
        print(f"  -> gap medio {resumo[msm][0]:.2f}% | tempo medio {resumo[msm][1]:.1f} s", flush=True)

    melhor_gap = min(v[0] for v in resumo.values())
    escolhido = min(msm for msm, v in resumo.items() if v[0] <= melhor_gap + TOLERANCIA_PP)

    with open(os.path.join(RESULTS_DIR, "ajuste.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas_csv[0].keys()))
        w.writeheader()
        w.writerows(linhas_csv)

    cpu = platform.processor() or platform.machine()
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            cpu = next(l.split(":", 1)[1].strip() for l in f if l.startswith("model name"))
    except (OSError, StopIteration):
        pass
    linhas = [
        "AJUSTE DE PARÂMETROS DO ILS",
        f"Data: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Plataforma: {cpu} | {platform.system()} {platform.release()} | Python {platform.python_version()}",
        f"Conjunto de ajuste: {', '.join(n for n, _, _, _ in INSTANCIAS_AJUSTE)}",
        f"{len(SEMENTES)} execuções por instância (sementes {SEMENTES[0]}..{SEMENTES[-1]}), "
        f"tempo limite {TEMPO_LIMITE} s",
        f"Critério: menor max_sem_melhora com gap médio <= menor gap médio + {TOLERANCIA_PP} p.p.",
        "",
        f"{'max_sem_melhora':>15} {'gap médio (%)':>14} {'tempo médio (s)':>16}",
    ]
    for msm, (g_med, t_med, _) in resumo.items():
        marca = "  <= escolhido" if msm == escolhido else ""
        linhas.append(f"{msm:>15} {g_med:>14.2f} {t_med:>16.1f}{marca}")
    linhas += ["", "Por instância (melhor / média das execuções / gap da média / tempo médio):"]
    for msm, (_, _, detalhes) in resumo.items():
        linhas.append(f"  max_sem_melhora = {msm}")
        for d in detalhes:
            linhas.append(f"    {d['instancia']:<22} ref={d['ref']:<6} melhor={d['melhor']:<6} "
                          f"media={d['media']:9.1f} gap={d['gap_media']:7.2f}% tempo={d['tempo']:6.1f}s")
    linhas += ["", f"Escolhido: max_sem_melhora = {escolhido}",
               f"Tempo total do ajuste: {(time.perf_counter() - t_total) / 60:.1f} min"]
    texto = "\n".join(linhas) + "\n"
    with open(os.path.join(RESULTS_DIR, "ajuste.txt"), "w", encoding="utf-8") as f:
        f.write(texto)
    print("\n" + texto)
    print("[OK] resultados/ILS/ajuste.csv e resultados/ILS/ajuste.txt")


if __name__ == "__main__":
    main()
