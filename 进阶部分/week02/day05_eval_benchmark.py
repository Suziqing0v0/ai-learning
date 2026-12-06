# AI 基础 2.0 · 第 2 周 第 3 节（week02 / day05）：固定基准题集批量评测
# 目标：用 benchmark.json 一次跑完指定分组全部题目，统计 Hit@K、RANK_LOW、NO_RECALL 与未覆盖题表现，并保存 JSON 基线报告

import argparse
import json
from pathlib import Path

from day04_search_rank import build_inverted_index, search_chunks

CHUNKS_JSON = Path(r"D:\ai-learning\paper-evidence\data\chunks.json")
BENCHMARK_JSON = Path(r"D:\ai-learning\paper-evidence\data\benchmark.json")
DEFAULT_OUT_JSON = Path(r"D:\ai-learning\paper-evidence\data\baseline_eval_dev.json")


def evaluate_question(
    chunks: list[dict],
    index: dict[str, list[int]],
    item: dict,
    top_k: int = 5,
    mode: str = "C",
) -> dict:
    """评测单道基准题：区分 HIT@K / RANK_LOW / NO_RECALL / UNANSWERABLE。"""
    all_ranked = search_chunks(
        chunks,
        index,
        item["question"],
        top_k=len(chunks),
        mode=mode,
    )
    top1 = all_ranked[0] if all_ranked else None
    top1_loc = f"{top1['paper']} p.{top1['page_no']}" if top1 else "-"
    top1_score = list(top1["score"]) if top1 else [0, 0]

    if item["category"] == "unanswerable":
        return {
            "id": item["id"],
            "split": item["split"],
            "category": item["category"],
            "status": "UNANSWERABLE",
            "first_hit_rank": None,
            "top1_score": top1_score,
            "top1_loc": top1_loc,
            "question": item["question"],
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
        "id": item["id"],
        "split": item["split"],
        "category": item["category"],
        "status": status,
        "first_hit_rank": first_hit_rank,
        "top1_score": top1_score,
        "top1_loc": top1_loc,
        "question": item["question"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="批量运行基准题集并输出检索基线报告")
    parser.add_argument(
        "--split",
        choices=["dev", "holdout", "all"],
        default="dev",
        help="评测分组（默认 dev，保护第 5 周 holdout 盲测题）",
    )
    parser.add_argument("--top-k", type=int, default=5, help="命中判定窗口 K（默认 5）")
    parser.add_argument("--mode", choices=["A", "B", "C"], default="C", help="排序策略（默认 C）")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_JSON, help="评测报告输出路径")
    args = parser.parse_args()

    if not CHUNKS_JSON.exists() or not BENCHMARK_JSON.exists():
        print("找不到 chunks.json 或 benchmark.json，请先确认 D:\\ai-learning\\paper-evidence\\data\\")
        return 1

    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    benchmark = json.loads(BENCHMARK_JSON.read_text(encoding="utf-8"))
    selected = benchmark if args.split == "all" else [q for q in benchmark if q["split"] == args.split]

    index = build_inverted_index(chunks)
    rows = [
        evaluate_question(chunks, index, q, top_k=args.top_k, mode=args.mode)
        for q in selected
    ]

    eval_pool = [r for r in rows if r["category"] != "unanswerable"]
    hit_count = sum(1 for r in eval_pool if r["status"].startswith("HIT@"))
    rank_low_count = sum(1 for r in eval_pool if r["status"] == "RANK_LOW")
    no_recall_count = sum(1 for r in eval_pool if r["status"] == "NO_RECALL")
    unans_rows = [r for r in rows if r["category"] == "unanswerable"]
    hit_rate = (hit_count / len(eval_pool)) if eval_pool else 0.0

    print(f"=== 检索基准批量评测 | split={args.split} | mode={args.mode} | Top-{args.top_k} ===")
    for r in rows:
        rank_str = f"rank={r['first_hit_rank']}" if r["first_hit_rank"] else "rank=-"
        print(
            f"{r['id']} [{r['category']:12s}] -> {r['status']:12s} | {rank_str:8s} | "
            f"Top1={tuple(r['top1_score'])} ({r['top1_loc']})"
        )

    print("-" * 72)
    print(
        f"可答题数(含部分可答): {len(eval_pool)} | Hit@{args.top_k}: {hit_count}/{len(eval_pool)} "
        f"({hit_rate:.1%}) | RANK_LOW: {rank_low_count} | NO_RECALL: {no_recall_count}"
    )
    print(f"资料未覆盖题数: {len(unans_rows)}（不计入 Hit@{args.top_k} 分母，仅作假高分参考）")

    report = {
        "split": args.split,
        "mode": args.mode,
        "top_k": args.top_k,
        "summary": {
            "answerable_total": len(eval_pool),
            "hit_at_k": hit_count,
            "hit_rate": round(hit_rate, 4),
            "rank_low": rank_low_count,
            "no_recall": no_recall_count,
            "unanswerable_total": len(unans_rows),
        },
        "results": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"基线报告已保存至: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
