# AI 基础 2.0 · 第 3 周 第 3 节（week03 / day07）：多语言向量 vs 关键词基线同批题前后对照
# 目标：用同一批 dev 基准题对比第 2 周倒排关键词排序与第 3 周多语言向量检索的排名、命中率、退步与耗时成本

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from day06_build_embeddings import (
    CHUNKS_JSON,
    EMB_NPY,
    META_JSON,
    encode_texts,
    load_encoder,
)

WEEK02_DIR = Path(__file__).resolve().parent.parent / "week02"
sys.path.insert(0, str(WEEK02_DIR))
from day04_search_rank import build_inverted_index, search_chunks  # noqa: E402

BENCHMARK_JSON = Path(r"D:\ai-learning\paper-evidence\data\benchmark.json")
COMPARE_OUT_JSON = Path(r"D:\ai-learning\paper-evidence\data\week3_compare_dev.json")


def load_embeddings_checked(chunks: list[dict]) -> tuple[np.ndarray, dict]:
    """加载向量矩阵并校验行号与 chunks.json 的 chunk_id 顺序严格对齐。"""
    if not EMB_NPY.exists() or not META_JSON.exists():
        raise FileNotFoundError("未找到向量库文件，请先运行 day06_build_embeddings.py")

    embeddings = np.load(EMB_NPY)
    meta = json.loads(META_JSON.read_text(encoding="utf-8"))
    chunk_ids = [c["chunk_id"] for c in chunks]
    if len(embeddings) != len(chunks) or meta.get("chunk_ids") != chunk_ids:
        raise ValueError("embeddings.npy 与 chunks.json 顺序或条数不一致，请重跑 day06_build_embeddings.py")
    return embeddings, meta


def search_semantic(
    chunks: list[dict],
    embeddings: np.ndarray,
    query: str,
    tokenizer,
    model,
    top_k: int = 5,
) -> list[dict]:
    """将查询编为单位向量，通过矩阵点积计算与全部段落的余弦相似度并降序返回。"""
    q_vec = encode_texts([query], tokenizer, model, prefix="query: ", batch_size=1)[0]
    scores = embeddings @ q_vec
    order = np.argsort(scores)[::-1][:top_k]

    results = []
    for idx in order:
        c = chunks[int(idx)]
        results.append({
            "score": round(float(scores[int(idx)]), 4),
            "chunk_id": c["chunk_id"],
            "paper": c["paper"],
            "page_no": c["page_no"],
            "text": c["text"],
        })
    return results


def eval_ranked(item: dict, all_ranked: list[dict], top_k: int) -> dict:
    """统一评测单道题的排名与状态（HIT@K / RANK_LOW / NO_RECALL / UNANSWERABLE）。"""
    top1 = all_ranked[0] if all_ranked else None
    top1_score = top1["score"] if top1 else 0
    top1_loc = f"{top1['paper']} p.{top1['page_no']}" if top1 else "-"
    top1_text = top1["text"] if top1 else ""

    if item["category"] == "unanswerable":
        return {
            "status": "UNANSWERABLE",
            "first_hit_rank": None,
            "top1_score": top1_score,
            "top1_loc": top1_loc,
            "top1_text": top1_text,
        }

    gold_pairs = {(g["paper"], g["page_no"]) for g in item["gold_evidences"]}
    first_hit_rank = next(
        (
            rank
            for rank, res in enumerate(all_ranked, start=1)
            if (res["paper"], res["page_no"]) in gold_pairs
        ),
        None,
    )
    if first_hit_rank is not None and first_hit_rank <= top_k:
        status = f"HIT@{top_k}"
    elif first_hit_rank is not None:
        status = "RANK_LOW"
    else:
        status = "NO_RECALL"

    return {
        "status": status,
        "first_hit_rank": first_hit_rank,
        "top1_score": top1_score,
        "top1_loc": top1_loc,
        "top1_text": top1_text,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="第 3 周前后对照：关键词基线 vs 多语言语义向量")
    parser.add_argument("--split", choices=["dev", "holdout", "all"], default="dev")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    benchmark = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
    selected = benchmark if args.split == "all" else [q for q in benchmark if q["split"] == args.split]

    embeddings, meta = load_embeddings_checked(chunks)
    inv_index = build_inverted_index(chunks)
    tokenizer, model = load_encoder(meta["model_name"])

    t_kw0 = time.perf_counter()
    kw_rows = [
        eval_ranked(
            q,
            search_chunks(chunks, inv_index, q["question"], top_k=len(chunks), mode="C"),
            args.top_k,
        )
        for q in selected
    ]
    kw_ms = (time.perf_counter() - t_kw0) * 1000

    t_sem0 = time.perf_counter()
    sem_rows = [
        eval_ranked(
            q,
            search_semantic(chunks, embeddings, q["question"], tokenizer, model, top_k=len(chunks)),
            args.top_k,
        )
        for q in selected
    ]
    sem_ms = (time.perf_counter() - t_sem0) * 1000

    print(f"=== 第 3 周前后对照 | split={args.split} | 基线(关键词C) vs 改进(多语言E5向量) | Top-{args.top_k} ===")
    compare_rows = []
    for q, kw, sem in zip(selected, kw_rows, sem_rows):
        kw_r = f"r={kw['first_hit_rank']}" if kw["first_hit_rank"] else "r=-"
        sem_r = f"r={sem['first_hit_rank']}" if sem["first_hit_rank"] else "r=-"

        if q["category"] == "unanswerable":
            delta = "无答案观察"
        elif kw["first_hit_rank"] is None and sem["first_hit_rank"] is not None:
            delta = "↑ 召回突破"
        elif sem["first_hit_rank"] is not None and (kw["first_hit_rank"] is None or sem["first_hit_rank"] < kw["first_hit_rank"]):
            delta = "↑ 排名提升"
        elif sem["first_hit_rank"] == kw["first_hit_rank"]:
            delta = "= 持平"
        else:
            delta = "↓ 排名退步"

        print(
            f"{q['id']} [{q['category']:12s}] | 基线:{kw['status']:12s}({kw_r:4s}) "
            f"-> 向量:{sem['status']:12s}({sem_r:4s}) | {delta:8s} | 向量Top1={sem['top1_score']:.4f} ({sem['top1_loc']})"
        )
        compare_rows.append({"id": q["id"], "category": q["category"], "question": q["question"], "baseline": kw, "semantic": sem, "delta": delta})

    def summarize(rows_list: list[dict]) -> tuple[int, int, int, int]:
        pool = [r for q, r in zip(selected, rows_list) if q["category"] != "unanswerable"]
        hit = sum(1 for r in pool if r["status"].startswith("HIT@"))
        low = sum(1 for r in pool if r["status"] == "RANK_LOW")
        no_rec = sum(1 for r in pool if r["status"] == "NO_RECALL")
        return hit, len(pool), low, no_rec

    kw_hit, total_p, kw_low, kw_no = summarize(kw_rows)
    sem_hit, _, sem_low, sem_no = summarize(sem_rows)
    emb_mb = EMB_NPY.stat().st_size / (1024 * 1024)

    print("-" * 88)
    print(f"Hit@{args.top_k}: 基线 {kw_hit}/{total_p} ({kw_hit/total_p:.1%}) -> 向量 {sem_hit}/{total_p} ({sem_hit/total_p:.1%})")
    print(f"RANK_LOW: {kw_low} -> {sem_low} | NO_RECALL: {kw_no} -> {sem_no}")
    print(f"查询耗时({len(selected)}题): 基线 {kw_ms:.2f} ms (均 {kw_ms/len(selected):.2f} ms/题) vs 向量 {sem_ms:.2f} ms (均 {sem_ms/len(selected):.2f} ms/题)")
    print(f"新增存储与建库成本: 向量矩阵 {emb_mb:.2f} MB | 离线建库 {meta.get('build_seconds', '?')} s | 缓存模型约 470 MB (D盘)")

    print("\n=== 代表题与变化题 Top-1 证据人工核对 ===")
    watch_ids = {"Q06", "Q10", "Q11", "Q12"}
    for row in compare_rows:
        if row["id"] in watch_ids or "退步" in row["delta"]:
            sem = row["semantic"]
            print(f"[{row['id']}] {row['question']} -> ({row['delta']}) Top1={sem['top1_score']:.4f} @ {sem['top1_loc']}")
            print(f"   原文: {sem['top1_text'][:220]}")

    COMPARE_OUT_JSON.write_text(json.dumps(compare_rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n对照结果已保存至: {COMPARE_OUT_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
