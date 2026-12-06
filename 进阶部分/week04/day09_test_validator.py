# 第 4 周离线硬把关单测：不调任何在线 API，验证 validate_and_backfill 对非法编号、空引用和合法回填的拦截与处理

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from day09_qa_pipeline import validate_and_backfill  # noqa: E402


def main() -> int:
    evidence_map = {
        "E1": {
            "chunk_id": "01_west2023_gpt4_fci_2303.17012_p2_b26",
            "paper": "01_west2023_gpt4_fci_2303.17012.pdf",
            "page_no": 2,
            "text": "GPT-4, by contrast, achieved a staggering 28/30 on its first attempt, missing items 19 and 26.",
        }
    }

    # 用例 1：模型胡编不存在的编号 E9 -> 必须拦截
    out1, err1 = validate_and_backfill(
        {"status": "answered", "claims": [{"text": "GPT-4 得 28/30", "evidence_ids": ["E9"]}], "missing_evidence": ""},
        evidence_map,
    )
    assert out1 is None and any("E9" in e for e in err1), f"用例1失败: {err1}"
    print("[PASS] 用例1：成功拦截不存在的编号 E9 ->", err1[0])

    # 用例 2：模型输出肯定结论但 evidence_ids 为空 -> 必须拦截
    out2, err2 = validate_and_backfill(
        {"status": "answered", "claims": [{"text": "Claude 3 得了满分", "evidence_ids": []}], "missing_evidence": ""},
        evidence_map,
    )
    assert out2 is None and err2, f"用例2失败: {err2}"
    print("[PASS] 用例2：成功拦截空证据列表 ->", err2[0])

    # 用例 3：partial 状态没写 missing_evidence -> 必须拦截
    out3, err3 = validate_and_backfill(
        {"status": "partial", "claims": [{"text": "GPT-4 得 28/30", "evidence_ids": ["E1"]}], "missing_evidence": ""},
        evidence_map,
    )
    assert out3 is None and err3, f"用例3失败: {err3}"
    print("[PASS] 用例3：成功拦截缺失 missing_evidence 的 partial ->", err3[0])

    # 用例 4：合法 partial -> 必须通过并一字不差回填本地出处与英文原句
    out4, err4 = validate_and_backfill(
        {
            "status": "partial",
            "claims": [{"text": "GPT-4 在 FCI 首次测试中答对 28/30 题。", "evidence_ids": ["E1"]}],
            "missing_evidence": "本地论文中未包含 Claude 3 的 FCI 成绩。",
        },
        evidence_map,
    )
    assert out4 is not None and not err4, f"用例4失败: {err4}"
    cit = out4["claims"][0]["citations"][0]
    assert cit["paper"] == "01_west2023_gpt4_fci_2303.17012.pdf" and cit["page_no"] == 2
    assert "28/30" in cit["quote"]
    print("[PASS] 用例4：合法 partial 通过，回填出处 ->", cit["paper"], f"p.{cit['page_no']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
