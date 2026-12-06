# AI 基础 2.0 · 第 4 周（week04 / day09）：依据本地证据生成中文回答 + 引用编号校验回填 + 部分可答/拒答
# 目标：将第 3 周保留的改写+BM25 检索接入 DeepSeek 生成受证据约束的中文结论，由本地代码强制校验编号、
#       回填一字不差的论文名/PDF页码/英文原句，并落实 HTTP 分级重试与 JSONL 结构化日志

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)

WEEK03_DIR = Path(__file__).resolve().parent.parent / "week03"
sys.path.insert(0, str(WEEK03_DIR))
from day08_compare_rewrite import (  # noqa: E402
    CHUNKS_JSON,
    build_bm25_stats,
    rewrite_to_english_keywords,
    search_bm25,
)

QA_LOG_JSONL = Path(r"D:\ai-learning\paper-evidence\data\qa_logs.jsonl")
VALID_STATUSES = {"answered", "partial", "insufficient"}

QA_SYSTEM_PROMPT = """你是一个严谨的物理与AI学术文献证据问答助手。你必须严格遵守以下铁律：
1. 只能根据用户消息中提供的候选证据 [E1]..[Ek] 回答，绝不允许使用外部记忆、编造数字或引用不存在的编号。
2. 全部用中文撰写结论；不要自己抄写论文名、页码或英文原文——只需在每条结论的 evidence_ids 里列出支持该结论的证据编号（如 ["E1", "E3"]）。
3. 按证据充分程度严格分类 status：
   - "answered"：现有证据足以完整回答问题；
   - "partial"：现有证据只能回答其中一部分（例如只给了 A 的数值，缺少用来对比的 B 的数据）；此时先在 claims 中报告已知部分，再在 missing_evidence 中明确指出缺少什么证据；
   - "insufficient"：现有证据与问题无关或无法支撑任何结论（此时 claims 应为空列表 []，并在 missing_evidence 中说明缺少什么资料）。
4. 每一条 claim 必须至少绑定 1 个合法的 evidence_ids；严禁输出无证据编号的肯定结论。
5. 严格返回合法 JSON，格式如下：
{
  "status": "answered | partial | insufficient",
  "claims": [
    {"text": "中文结论内容", "evidence_ids": ["E1"]}
  ],
  "missing_evidence": "若为 partial 或 insufficient，写清具体缺口；若完全可答则写空字符串"
}"""


def call_deepseek_json(
    client: OpenAI,
    messages: list[dict],
    max_retries: int = 2,
) -> dict:
    """带 HTTP 分级重试的 DeepSeek JSON 调用：乙类错(401/400)立刻停止，甲类错(超时/429/5xx)退避重试。"""
    for attempt in range(max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model="deepseek-chat",
                temperature=0,
                response_format={"type": "json_object"},
                messages=messages,
                timeout=30,
            )
            content = resp.choices[0].message.content or "{}"
            return json.loads(content)
        except (AuthenticationError, BadRequestError) as exc:
            raise RuntimeError(
                f"API 确定性错误（不可重试，请检查 DEEPSEEK_API_KEY 或请求参数）：{type(exc).__name__}"
            ) from exc
        except (APITimeoutError, APIConnectionError, RateLimitError, InternalServerError, json.JSONDecodeError) as exc:
            if attempt >= max_retries:
                raise RuntimeError(
                    f"API 临时故障，已重试 {max_retries} 次仍失败：{type(exc).__name__}"
                ) from exc
            wait_sec = 1.5 * (attempt + 1)
            print(f"[HTTP重试] 遇到 {type(exc).__name__}，等待 {wait_sec:.1f}s 后重试 ({attempt + 1}/{max_retries})...")
            time.sleep(wait_sec)
    raise RuntimeError("未知调用失败")


def build_evidence_map(hits: list[dict]) -> tuple[dict[str, dict], str]:
    """将 Top-K 检索段落编号为 E1..Ek，返回查表字典与喂给模型的上下文文本。"""
    evidence_map: dict[str, dict] = {}
    blocks: list[str] = []
    for idx, hit in enumerate(hits, start=1):
        eid = f"E{idx}"
        evidence_map[eid] = hit
        blocks.append(f"[{eid}] (paper={hit['paper']}, page={hit['page_no']})\n{hit['text']}")
    return evidence_map, "\n\n".join(blocks)


def validate_and_backfill(
    raw: dict,
    evidence_map: dict[str, dict],
) -> tuple[dict | None, list[str]]:
    """纯本地硬把关：校验 status、拦截无编号结论与越界编号，并从本地字典回填一字不差的出处与原句。"""
    errors: list[str] = []
    if not isinstance(raw, dict):
        return None, ["模型输出不是 JSON 对象。"]

    status = raw.get("status")
    if status not in VALID_STATUSES:
        errors.append(f"status 非法: {status!r}，只允许 {sorted(VALID_STATUSES)}")

    claims = raw.get("claims")
    if not isinstance(claims, list):
        errors.append("claims 必须是列表。")
        claims = []

    missing_evidence = raw.get("missing_evidence", "")
    if not isinstance(missing_evidence, str):
        errors.append("missing_evidence 必须是字符串。")
        missing_evidence = str(missing_evidence)

    if status in {"answered", "partial"} and len(claims) == 0:
        errors.append(f"status={status!r} 时至少需要 1 条带证据的结论。")
    if status in {"partial", "insufficient"} and not missing_evidence.strip():
        errors.append(f"status={status!r} 时必须在 missing_evidence 中写清证据缺口。")

    verified_claims: list[dict] = []
    for idx, claim in enumerate(claims, start=1):
        if not isinstance(claim, dict):
            errors.append(f"第 {idx} 条 claim 不是字典。")
            continue
        text = str(claim.get("text", "")).strip()
        eids = claim.get("evidence_ids")
        if not text:
            errors.append(f"第 {idx} 条 claim 缺少 text 内容。")
            continue
        if not isinstance(eids, list) or len(eids) == 0:
            errors.append(f"第 {idx} 条 claim 没有任何 evidence_ids（严禁输出无据结论）。")
            continue

        bad_eids = [eid for eid in eids if eid not in evidence_map]
        if bad_eids:
            errors.append(f"第 {idx} 条 claim 引用了不存在的证据编号: {bad_eids}（仅允许 {list(evidence_map.keys())}）")
            continue

        unique_eids = list(dict.fromkeys(eids))
        citations = [
            {
                "eid": eid,
                "chunk_id": evidence_map[eid]["chunk_id"],
                "paper": evidence_map[eid]["paper"],
                "page_no": evidence_map[eid]["page_no"],
                "quote": evidence_map[eid]["text"],
            }
            for eid in unique_eids
        ]
        verified_claims.append({"text": text, "citations": citations})

    if errors:
        return None, errors

    return {
        "status": status,
        "claims": verified_claims,
        "missing_evidence": missing_evidence.strip(),
    }, []


def append_qa_log(record: dict) -> None:
    """将单次问答的结构化运行日志追加写入 JSONL 文件（不记录 API Key）。"""
    QA_LOG_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with QA_LOG_JSONL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def answer_question(
    client: OpenAI,
    chunks: list[dict],
    bm25_stats: tuple,
    question: str,
    top_k: int = 5,
    max_validation_retries: int = 1,
) -> dict:
    """端到端问答：改写检索 -> 编号封装 -> 生成与校验重试 -> 安全降级 -> 记录日志。"""
    t0 = time.perf_counter()
    token_counters, doc_lens, avg_len, inv_index = bm25_stats
    keywords = rewrite_to_english_keywords(client, question)
    hits = search_bm25(chunks, token_counters, doc_lens, avg_len, inv_index, keywords, top_k=top_k)
    top1_score = hits[0]["score"] if hits else 0.0

    if not hits:
        result = {
            "question": question,
            "keywords": keywords,
            "status": "insufficient",
            "claims": [],
            "missing_evidence": "本地论文库中未检索到与问题关键词相关的段落。",
            "validation_retries": 0,
            "fallback_reason": "",
            "candidates": [],
        }
    else:
        evidence_map, context_block = build_evidence_map(hits)
        messages = [
            {"role": "system", "content": QA_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"用户问题：{question}\n\n候选证据如下：\n{context_block}",
            },
        ]

        verified = None
        last_errors: list[str] = []
        retries_used = 0
        for attempt in range(max_validation_retries + 1):
            raw = call_deepseek_json(client, messages)
            verified, last_errors = validate_and_backfill(raw, evidence_map)
            if verified is not None:
                break
            if attempt < max_validation_retries:
                retries_used += 1
                messages.append({"role": "assistant", "content": json.dumps(raw, ensure_ascii=False)})
                messages.append({
                    "role": "user",
                    "content": (
                        "你的上一次输出未通过本地引用校验，具体错误如下：\n"
                        + "\n".join(f"- {e}" for e in last_errors)
                        + "\n请严格修正后重新返回合法 JSON。"
                    ),
                })

        if verified is not None:
            result = {
                "question": question,
                "keywords": keywords,
                **verified,
                "validation_retries": retries_used,
                "fallback_reason": "",
                "candidates": hits,
            }
        else:
            result = {
                "question": question,
                "keywords": keywords,
                "status": "insufficient",
                "claims": [],
                "missing_evidence": "模型回答多次未通过本地引用校验，已安全拦截并降级。",
                "validation_retries": retries_used,
                "fallback_reason": "; ".join(last_errors),
                "candidates": hits,
            }

    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
    result["latency_ms"] = latency_ms
    append_qa_log({
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "question": question,
        "keywords": keywords,
        "top1_score": top1_score,
        "status": result["status"],
        "claims_count": len(result["claims"]),
        "validation_retries": result["validation_retries"],
        "fallback_reason": result["fallback_reason"],
        "latency_ms": latency_ms,
    })
    return result


def print_answer_report(result: dict) -> None:
    """在终端清晰展示中文结论、本地回填引用及证据缺口。"""
    badges = {
        "answered": "明确可答 [answered]",
        "partial": "仅部分可答 [partial]",
        "insufficient": "证据不足 [insufficient]",
    }
    print("\n" + "=" * 78)
    print(f"问题: {result['question']}")
    print(f"改写关键词: {result['keywords']} | 状态: {badges.get(result['status'], result['status'])} | 耗时: {result['latency_ms']} ms | 校验重试: {result['validation_retries']} 次")

    if result["claims"]:
        print("\n[中文结论与本地回填证据]")
        for i, claim in enumerate(result["claims"], start=1):
            print(f"  {i}. {claim['text']}")
            for cit in claim["citations"]:
                quote_short = cit["quote"][:180] + ("..." if len(cit["quote"]) > 180 else "")
                print(f"     └─ [{cit['eid']}] {cit['paper']} | PDF第 {cit['page_no']} 页 ({cit['chunk_id']})")
                print(f"        原文: {quote_short}")

    if result["missing_evidence"]:
        print(f"\n[证据缺口 / 拒答说明] {result['missing_evidence']}")
    if result["fallback_reason"]:
        print(f"[拦截详情] {result['fallback_reason']}")


def main() -> int:
    parser = argparse.ArgumentParser(description="第 4 周：受本地证据约束的论文问答流程")
    parser.add_argument("question", nargs="?", help="要提问的中文或英文问题")
    parser.add_argument("--top-k", type=int, default=5, help="送入模型的候选证据数（默认 5）")
    parser.add_argument(
        "--demo-3cases",
        action="store_true",
        help="一次运行 4 道代表题，演示明确可答(英/中)、部分可答与证据不足",
    )
    args = parser.parse_args()

    if not args.question and not args.demo_3cases:
        parser.print_help()
        return 1

    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        print("未检测到环境变量 DEEPSEEK_API_KEY，请先配置后再运行。")
        return 1

    if not CHUNKS_JSON.exists():
        print(f"找不到段落索引文件：{CHUNKS_JSON}")
        return 1

    chunks = json.loads(CHUNKS_JSON.read_text(encoding="utf-8"))
    bm25_stats = build_bm25_stats(chunks)
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    questions = (
        [
            "GPT-4 first attempt FCI score missing items",
            "这个物理助教聊天机器人大概用多少行代码实现的？",
            "Compare GPT-4 and Claude 3 scores on FCI",
            "What is the annealing temperature of the titanium alloy sample?",
        ]
        if args.demo_3cases
        else [args.question]
    )

    for q in questions:
        res = answer_question(client, chunks, bm25_stats, q, top_k=args.top_k)
        print_answer_report(res)

    print(f"\n结构化日志已追加至: {QA_LOG_JSONL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
