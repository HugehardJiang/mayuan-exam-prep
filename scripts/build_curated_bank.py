#!/usr/bin/env python3
"""Generate the public curated high-efficiency question bank (`curated_bank.json`)
aligned with the textbook core knowledge rubric, plus its text-free telemetry catalog.

Reads:
  - src/data/questions.json
  - src/data/knowledge_notes.json
  - Optional external rubric archive (if supplied via --zip; NO external text or
    commentary is emitted into public outputs).

Writes:
  - src/data/curated_bank.json
  - public/data/curated_telemetry_catalog.json
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

PUNCT_RE = re.compile(r"[^\w\u4e00-\u9fff]+")
BANK_PRIORITY = {"1jikao": 0, "103": 1, "1000": 2}

SECTION_MAP: list[tuple[int, int, str]] = [
    (0, 0, "ch0-s1"),
    (1, 0, "ch1-s1"),
    (1, 1, "ch1-s2"),
    (1, 2, "ch1-s3"),
    (2, 0, "ch2-s1"),
    (2, 1, "ch2-s2"),
    (2, 2, "ch2-s3"),
    (3, 0, "ch3-s1"),
    (3, 1, "ch3-s2"),
    (3, 2, "ch3-s3"),
    (4, 0, "ch4-s1"),
    (4, 1, "ch4-s2"),
    (4, 2, "ch4-s3"),
    (5, 0, "ch5-s1"),
    (5, 1, "ch5-s2"),
    (5, 2, "ch5-s3"),
    (6, 0, "ch6-s1"),
    (6, 1, "ch6-s2"),
    (6, 2, "ch6-s3"),
    (7, 0, "ch7-s1"),
    (7, 1, "ch7-s2"),
    (7, 2, "ch7-s3"),
]


def norm_stem(text: str) -> str:
    return PUNCT_RE.sub("", text).lower()


def extract_bigrams(text: str) -> set[str]:
    clean = PUNCT_RE.sub("", text)
    return {clean[i : i + 2] for i in range(max(0, len(clean) - 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def dedupe_canonical(questions: list[dict]) -> list[dict]:
    ordered = sorted(questions, key=lambda q: BANK_PRIORITY.get(q["bankId"], 9))
    chosen: dict[tuple[str, str], dict] = {}
    merged_banks: dict[tuple[str, str], list[str]] = {}
    for q in ordered:
        key = (q["type"], norm_stem(q["stem"]))
        short = str(q["bankName"]).split("·")[0] or q["bankName"]
        if key not in chosen:
            chosen[key] = q
            merged_banks[key] = [short]
        elif short not in merged_banks[key]:
            merged_banks[key].append(short)

    by_id: dict[str, dict] = {}
    for key, primary in chosen.items():
        copy = dict(primary)
        if len(merged_banks[key]) > 1:
            copy["mergedBankNames"] = merged_banks[key]
        by_id[primary["id"]] = copy

    return [by_id[q["id"]] for q in questions if q["id"] in by_id]


def question_focus_text(q: dict) -> str:
    ans_set = set(q.get("answer", []))
    ans_texts = [o["text"] for o in q.get("options", []) if o["key"] in ans_set]
    return f"{q.get('stem', '')} {' '.join(ans_texts)}"


def build_synthesized_questions(notes_data: dict) -> list[dict]:
    """Build 54 high-density cross-point & anti-confusion synthesis questions
    with balanced answers, matched option lengths, and textbook-grade distractors."""
    secs = notes_data["sections"]
    valid_pids = {sid: {p["id"] for p in s["points"]} for sid, s in secs.items()}

    raw_specs = [
    {
        "id": "curated-syn-001",
        "chapterId": "ch0",
        "chapterTitle": "导论",
        "sectionId": "ch0-s1",
        "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
        "type": "multiple",
        "stem": "关于马克思主义的科学内涵与基本特征，下列对应关系中准确的综合概括有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "三大直接理论来源：德国古典哲学、英国古典政治经济学、英法空想社会主义"
            },
            {
                "key": "B",
                "text": "三大主要组成部分：细胞学说、能量守恒与转化定律、生物进化论"
            },
            {
                "key": "C",
                "text": "鲜明政治立场：以全人类普遍理性和超阶级正义为根本出发点"
            },
            {
                "key": "D",
                "text": "两大伟大发现：唯物史观和剩余价值学说"
            }
        ],
        "answer": [
            "A",
            "D"
        ],
        "subTopic": "集大成综合 · 导论总览",
        "notePointIds": [
            "ch0-s1-p1",
            "ch0-s1-p3"
        ],
        "explanation": "马克思主义三大直接理论来源是德古哲学、英古经济学和英法空想社会主义，两大发现是唯物史观与剩余价值学说。干扰项辨析：细胞学说、能量守恒、进化论是“三大自然科学前提”，不是“主要组成部分”（后者为哲学、政经、科社）；马克思主义最鲜明政治立场是人民至上，站在最广大人民立场而非抽象超阶级立场。"
    },
    {
        "id": "curated-syn-002",
        "chapterId": "ch0",
        "chapterTitle": "导论",
        "sectionId": "ch0-s1",
        "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
        "type": "single",
        "stem": "在马克思主义基本特征的定位中，被称为马克思主义“最重要的理论品质”的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "辩证唯物主义与历史唯物主义"
            },
            {
                "key": "B",
                "text": "解放思想、实事求是、与时俱进"
            },
            {
                "key": "C",
                "text": "致力于实现最广大人民根本利益"
            },
            {
                "key": "D",
                "text": "实践基础上的科学性与革命性统一"
            }
        ],
        "answer": [
            "B"
        ],
        "subTopic": "集大成辨析 · 四个“最”对照",
        "notePointIds": [
            "ch0-s1-p3",
            "ch0-s1-p8"
        ],
        "explanation": "易混“最”字对照：最重要的理论品质=解放思想、实事求是、与时俱进；最根本的世界观和方法论=辩证唯物主义与历史唯物主义；最鲜明的政治立场=致力于实现最广大人民根本利益；基本特征总概括=实践基础上的科学性与革命性的统一。"
    },
    {
        "id": "curated-syn-003",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s1",
        "sectionTitle": "第一节 世界的多样性与物质统一性",
        "type": "multiple",
        "stem": "梳理马克思主义哲学基本问题与派别划分标准，下列说法成立的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "思维和存在有没有同一性，同时是划分辩证法与形而上学的标准"
            },
            {
                "key": "B",
                "text": "思维和存在何者为第一性，划分唯物主义和唯心主义"
            },
            {
                "key": "C",
                "text": "思维和存在有没有同一性，划分可知论和不可知论"
            },
            {
                "key": "D",
                "text": "古代朴素、近代形而上学和辩证唯物主义是唯物主义三种历史形态"
            }
        ],
        "answer": [
            "B",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 哲学基本问题与派别",
        "notePointIds": [
            "ch1-s1-p1",
            "ch1-s1-p7"
        ],
        "explanation": "哲学基本问题两方面对应两对划分标准（第一性→唯物/唯心；同一性→可知/不可知），唯物主义经历三种历史形态。干扰项辨析：划分辩证法与形而上学的标准是“是否用联系、发展、全面的观点看世界”，而非同一性问题。"
    },
    {
        "id": "curated-syn-004",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s1",
        "sectionTitle": "第一节 世界的多样性与物质统一性",
        "type": "single",
        "stem": "把“物质特性、物质存在形式与意识本质”对照记忆，下列配对完全准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "唯一特性=客观实在性；时空=运动着物质存在形式；意识=客观存在的主观映象"
            },
            {
                "key": "B",
                "text": "唯一特性=客观实在性；存在方式=运动；意识=大脑自发分泌的特殊物质"
            },
            {
                "key": "C",
                "text": "根本属性=相对静止；存在方式=时空；意识=自然界长期发展的直接产物"
            },
            {
                "key": "D",
                "text": "唯一特性=可知性；存在方式=社会实践；意识=人脑对客观对象的直观照搬"
            }
        ],
        "answer": [
            "A"
        ],
        "subTopic": "集大成辨析 · 物质/时空/意识四维配对",
        "notePointIds": [
            "ch1-s1-p2",
            "ch1-s1-p4"
        ],
        "explanation": "物质唯一特性=客观实在性；运动是物质根本属性与存在方式，时空是运动着的物质的基本存在形式；意识是客观存在的主观映象。庸俗唯物主义才把意识说成“大脑分泌物”；直观反映论才把意识看作机械照搬；运动而非静止是根本属性。"
    },
    {
        "id": "curated-syn-005",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s1",
        "sectionTitle": "第一节 世界的多样性与物质统一性",
        "type": "multiple",
        "stem": "关于意识、人工智能与客观规律性、主观能动性的关系，下列判断正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "尊重客观规律是正确发挥主观能动性的前提"
            },
            {
                "key": "B",
                "text": "实践活动能够把人类意愿直接变为现实，从而在一定条件下改变客观规律本身"
            },
            {
                "key": "C",
                "text": "从实际出发、按客观规律办事是正确发挥能动性的基本途径"
            },
            {
                "key": "D",
                "text": "人工智能可模拟部分计算逻辑，但不具备人的社会属性与实践目的性"
            }
        ],
        "answer": [
            "A",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 能动性与人工智能",
        "notePointIds": [
            "ch1-s1-p11",
            "ch1-s1-p12"
        ],
        "explanation": "尊重规律是前提，实践是根本途径；人工智能是人类智能的物化，没有生理基础、社会属性与情感意志。干扰项辨析：实践只能认识、利用客观规律，绝不能改变、创造或消灭客观规律。"
    },
    {
        "id": "curated-syn-006",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s2",
        "sectionTitle": "第二节 事物的普遍联系和变化发展",
        "type": "multiple",
        "stem": "将唯物辩证法三大规律在体系中的地位汇总对应，表述准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "普遍联系与永恒发展是唯物辩证法的实质和核心"
            },
            {
                "key": "B",
                "text": "对立统一规律是唯物辩证法的实质和核心，揭示发展的源泉和动力"
            },
            {
                "key": "C",
                "text": "量变质变规律揭示事物发展的形式和状态"
            },
            {
                "key": "D",
                "text": "否定之否定规律揭示事物发展的根本源泉和内在动力"
            }
        ],
        "answer": [
            "B",
            "C"
        ],
        "subTopic": "集大成综合 · 辩证法三大规律定位",
        "notePointIds": [
            "ch1-s2-p2",
            "ch1-s2-p4"
        ],
        "explanation": "“总特征 vs 三大规律”常互换干扰：联系和发展是两大“总特征”（非实质与核心）；三大规律中对立统一=实质与核心（源泉动力），量变质变=形式与状态，否定之否定=方向与道路（前进性与曲折性统一）。"
    },
    {
        "id": "curated-syn-007",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s2",
        "sectionTitle": "第二节 事物的普遍联系和变化发展",
        "type": "single",
        "stem": "在矛盾问题的原理中，被称为“事物矛盾问题的精髓”并构成马克思主义普遍原理同中国实际相结合哲学基础的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "矛盾同一性与斗争性的辩证关系"
            },
            {
                "key": "B",
                "text": "主要矛盾与次要矛盾的不平衡关系"
            },
            {
                "key": "C",
                "text": "矛盾普遍性与特殊性的辩证关系"
            },
            {
                "key": "D",
                "text": "矛盾主要方面与次要方面的关系"
            }
        ],
        "answer": [
            "C"
        ],
        "subTopic": "集大成辨析 · 矛盾四大关系定位",
        "notePointIds": [
            "ch1-s2-p2",
            "ch1-s2-p3"
        ],
        "explanation": "矛盾共性与个性（普遍性与特殊性）的辩证关系原理是关于事物矛盾问题的“精髓”。干扰项辨析：同一性与斗争性揭示发展动力；主次矛盾决定发展进程；矛盾主次方面决定事物性质。"
    },
    {
        "id": "curated-syn-008",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s2",
        "sectionTitle": "第二节 事物的普遍联系和变化发展",
        "type": "multiple",
        "stem": "关于“新事物”“度”“辩证否定观”的辩证把握，下列表述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "新事物是合乎历史前进方向、具有远大前途的东西，不以出现先后划分"
            },
            {
                "key": "B",
                "text": "“度”是保持事物质的稳定性的数量界限，认识度是坚持适度原则的前提"
            },
            {
                "key": "C",
                "text": "辩证否定观认为否定是外部力量对旧事物施加的强制性变革"
            },
            {
                "key": "D",
                "text": "辩证否定的实质是“扬弃”，即既克服又保留、既批判又继承"
            }
        ],
        "answer": [
            "A",
            "B",
            "D"
        ],
        "subTopic": "集大成综合 · 发展/度/扬弃",
        "notePointIds": [
            "ch1-s2-p4",
            "ch1-s2-p7",
            "ch1-s2-p8"
        ],
        "explanation": "新旧事物区分看合乎规律性与前途，不看出现早晚；度是质稳定性的数量界限；辩证否定的实质是“扬弃”。干扰项辨析：辩证否定是事物的“自我否定”（内部矛盾推动），把否定归结为外力作用的是形而上学否定观。"
    },
    {
        "id": "curated-syn-009",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s3",
        "sectionTitle": "第三节 唯物辩证法是认识世界和改造世界的根本方法",
        "type": "multiple",
        "stem": "集中梳理唯物辩证法基本范畴，下列辨析正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "现象有真象也有假象，但真象和假象都客观表现了事物的本质"
            },
            {
                "key": "B",
                "text": "必然性存在于偶然性之中，并通过大量偶然性表现出来"
            },
            {
                "key": "C",
                "text": "区分现实可能与抽象可能，关键看现实中有无充分根据和必要条件"
            },
            {
                "key": "D",
                "text": "假象是对事物本质的歪曲反映，同错觉一样属于主观感官错误"
            }
        ],
        "answer": [
            "A",
            "B",
            "C"
        ],
        "subTopic": "集大成综合 · 辩证法五对基本范畴",
        "notePointIds": [
            "ch1-s3-p1"
        ],
        "explanation": "现象与本质中，假象仍是客观现象（从反面或歪曲形式表现本质），错觉才是人脑主观感官失误，二者不能混淆。其余三项准确概括了现象/本质、必然/偶然与可能/现实三大高频考点。"
    },
    {
        "id": "curated-syn-010",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s1",
        "sectionTitle": "第一节 实践与认识",
        "type": "multiple",
        "stem": "综合实践的基本特征、基本形式及其在认识中的地位，正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "实践具有客观实在性、自觉能动性和社会历史性三个基本特征"
            },
            {
                "key": "B",
                "text": "在三种基本实践形式中，科学文化实践是最基本的实践活动"
            },
            {
                "key": "C",
                "text": "实践决定认识表现为来源、动力、检验真理标准和最终目的"
            },
            {
                "key": "D",
                "text": "实践是认识的唯一来源，也是个人获取知识的唯一途径"
            }
        ],
        "answer": [
            "A",
            "C"
        ],
        "subTopic": "集大成综合 · 实践与认识全览",
        "notePointIds": [
            "ch2-s1-p1",
            "ch2-s1-p2"
        ],
        "explanation": "实践三大特征=客观实在性、自觉能动性、社会历史性；四条决定作用=来源、动力、检验标准、目的。干扰项辨析：物质生产实践（而非科学文化实践）是最基本的实践活动；实践是认识唯一来源，但个人获取知识的途径还包括间接经验（读书学习）。"
    },
    {
        "id": "curated-syn-011",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s1",
        "sectionTitle": "第一节 实践与认识",
        "type": "single",
        "stem": "对照“两条认识路线”与“感性—理性学派分歧”，下列配对完全准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "唯心主义先验论=从物到感觉和思想；唯理论=片面夸大感性经验"
            },
            {
                "key": "B",
                "text": "唯物主义反映论=从物到感觉和思想；经验论=片面夸大感性经验"
            },
            {
                "key": "C",
                "text": "旧唯物主义反映论=能动反映论；辩证唯物主义反映论=直观反映论"
            },
            {
                "key": "D",
                "text": "感性认识到理性认识=第二次飞跃；理性认识到实践=第一次飞跃"
            }
        ],
        "answer": [
            "B"
        ],
        "subTopic": "集大成辨析 · 认识路线与认识两度飞跃",
        "notePointIds": [
            "ch2-s1-p3",
            "ch2-s1-p7"
        ],
        "explanation": "两条路线：唯物主义反映论=从物到感觉和思想，唯心主义先验论=从思想和感觉到物；旧唯物主义=直观反映论，辩证唯物主义=能动反映论；感性→理性是第一次飞跃，理性→实践是第二次且更重要的飞跃。"
    },
    {
        "id": "curated-syn-012",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s2",
        "sectionTitle": "第二节 真理与价值",
        "type": "multiple",
        "stem": "把真理属性与检验标准整合考察，下列表述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "实用主义主张“有用即真理”，正确揭示了真理客观性与价值性的统一"
            },
            {
                "key": "B",
                "text": "真理的内容是客观的、形式是主观的，在同一条件下真理具有一元性"
            },
            {
                "key": "C",
                "text": "真理的绝对性和相对性是同一客观真理的两重属性，二者相互包含"
            },
            {
                "key": "D",
                "text": "实践是检验真理的唯一标准，由真理本性和实践直接现实性共同决定"
            }
        ],
        "answer": [
            "B",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 真理核心考点集成",
        "notePointIds": [
            "ch2-s2-p1",
            "ch2-s2-p2",
            "ch2-s2-p3"
        ],
        "explanation": "真理内容客观决定一元性；绝对与相对是同一真理两重属性而非两种真理；实践成为唯一标准源于真理本性（主客观相符）+实践直接现实性。干扰项辨析：“有用即真理”混淆真理与主观实用价值，否定了真理的客观性。"
    },
    {
        "id": "curated-syn-013",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s2",
        "sectionTitle": "第二节 真理与价值",
        "type": "single",
        "stem": "区分哲学中的“价值特性”与“实践标准的确定性与不确定性”时，下列表述错误的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "价值的主体性表明价值尺度随主体偏好转移，因而不具有客观性"
            },
            {
                "key": "B",
                "text": "价值的四个基本特性包括主体性、客观性、多维性与社会历史性"
            },
            {
                "key": "C",
                "text": "实践作为检验真理的标准既具有确定性，又具有不确定性"
            },
            {
                "key": "D",
                "text": "逻辑证明能补充论证认识真理性，但最终不能替代实践检验"
            }
        ],
        "answer": [
            "A"
        ],
        "subTopic": "集大成辨析 · 价值特性与实践标准辩证法",
        "notePointIds": [
            "ch2-s2-p4",
            "ch2-s2-p6"
        ],
        "explanation": "价值具有客观性、主体性、多维性与社会历史性。主体性指客体属性相对于主体需要而存在，但主体需要和客体属性本身都是客观的，因此价值兼具主体性与客观性，不能把主体性等同于主观随意性。"
    },
    {
        "id": "curated-syn-014",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s3",
        "sectionTitle": "第三节 认识世界和改造世界",
        "type": "single",
        "stem": "从“必然王国”向“自由王国”飞跃，下列对自由与必然关系的理解准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "自由在于摆脱客观规律制约以实现主体意志独立"
            },
            {
                "key": "B",
                "text": "只要科技水平足够发达就能自发实现人的全面自由"
            },
            {
                "key": "C",
                "text": "自由要求主体自觉放弃干预并顺应历史必然演进"
            },
            {
                "key": "D",
                "text": "自由是对必然的认识和对客观世界的能动改造"
            }
        ],
        "answer": [
            "D"
        ],
        "subTopic": "集大成辨析 · 自由与必然辩证关系",
        "notePointIds": [
            "ch2-s3-p2"
        ],
        "explanation": "马克思主义指出“自由是对必然的认识和对客观世界的改造”，自由与必然是辩证统一的。既不能把自由理解为摆脱规律制约的任意妄为，也不能陷入忽视主观能动性的机械宿命论。"
    },
    {
        "id": "curated-syn-015",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s1",
        "sectionTitle": "第一节 人类社会的存在与发展",
        "type": "multiple",
        "stem": "梳理社会存在与社会意识、社会基本矛盾的核心构成与关系，下列判断正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "地理环境、人口因素和物质生产方式构成社会存在，其中生产方式起决定作用"
            },
            {
                "key": "B",
                "text": "社会意识相对独立性最突出的表现，是其对社会存在具有能动的反作用"
            },
            {
                "key": "C",
                "text": "政治上层建筑和观念上层建筑构成上层建筑，其中政治上层建筑占主导地位"
            },
            {
                "key": "D",
                "text": "生产力决定生产关系、经济基础决定上层建筑，生产力是最活跃最革命的因素"
            }
        ],
        "answer": [
            "A",
            "B",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 唯物史观核心架构",
        "notePointIds": [
            "ch3-s1-p1",
            "ch3-s1-p2",
            "ch3-s1-p3",
            "ch3-s1-p4"
        ],
        "explanation": "第三章第一节四块主干知识全正确：社会存在三要素（生产方式决定）、社会意识相对独立性（最突出表现是能动反作用）、政治上层建筑占主导（核心是国家政权）、两对社会基本矛盾与生产力地位。"
    },
    {
        "id": "curated-syn-016",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s1",
        "sectionTitle": "第一节 人类社会的存在与发展",
        "type": "single",
        "stem": "围绕“经济基础”“生产关系”“生产力标志”三个概念，下列表述准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "经济基础是一定社会中全部生产力和生产关系的总和"
            },
            {
                "key": "B",
                "text": "衡量社会经济时代和生产力水平的主要标志是劳动对象"
            },
            {
                "key": "C",
                "text": "经济基础是指一定社会中各种生产关系彼此均等的集合"
            },
            {
                "key": "D",
                "text": "生产关系中最基本、起决定作用的是生产资料所有制关系"
            }
        ],
        "answer": [
            "D"
        ],
        "subTopic": "集大成辨析 · 经济基础与生产关系核心",
        "notePointIds": [
            "ch3-s1-p3",
            "ch3-s1-p4"
        ],
        "explanation": "经济基础是由社会一定发展阶段的生产力所决定的、占统治地位的生产关系总和（并非所有生产力+生产关系）；衡量生产力水平和区分经济时代的主要标志是“生产工具”（劳动资料核心，而非劳动对象）；生产资料所有制是生产关系中最基本的决定因素。"
    },
    {
        "id": "curated-syn-017",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s2",
        "sectionTitle": "第二节 社会历史发展的动力",
        "type": "single",
        "stem": "将社会发展的“根本动力、阶级社会直接动力与强大杠杆”对应，正确的一组是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "阶级斗争；社会基本矛盾；社会改革"
            },
            {
                "key": "B",
                "text": "社会基本矛盾；阶级斗争；科学技术"
            },
            {
                "key": "C",
                "text": "社会基本矛盾；社会革命；人民群众"
            },
            {
                "key": "D",
                "text": "社会革命；科学技术；生产关系调整"
            }
        ],
        "answer": [
            "B"
        ],
        "subTopic": "集大成辨析 · 社会发展动力“帽子”对应",
        "notePointIds": [
            "ch3-s2-p1",
            "ch3-s2-p2",
            "ch3-s2-p4"
        ],
        "explanation": "社会发展动力精准定位：根本动力=社会基本矛盾；阶级社会直接动力=阶级斗争（社会主义社会直接动力是改革）；社会形态更替决定性手段=社会革命；有力杠杆/最高意义上的革命力量=科学技术。"
    },
    {
        "id": "curated-syn-018",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s3",
        "sectionTitle": "第三节 人民群众在历史发展中的作用",
        "type": "multiple",
        "stem": "关于群众史观与历史人物作用评价，下列观点符合唯物史观的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "人民群众是社会物质财富、精神财富的创造者和社会变革的决定力量"
            },
            {
                "key": "B",
                "text": "社会历史人物的作用表现为既可顺应潮流，也可凭借主观意志改写历史总趋势"
            },
            {
                "key": "C",
                "text": "评价无产阶级领袖人物要坚持历史分析方法与阶级分析方法"
            },
            {
                "key": "D",
                "text": "杰出人物能影响具体历史进程，但不能决定历史发展的总趋势"
            }
        ],
        "answer": [
            "A",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 人民群众与杰出人物",
        "notePointIds": [
            "ch3-s3-p1",
            "ch3-s3-p2",
            "ch3-s3-p3"
        ],
        "explanation": "唯物史观坚持人民群众创造历史，评价历史人物须用历史分析与阶级分析方法；杰出人物只能加速或延缓具体事件发展，不能改变或决定历史发展的总趋势与社会形态更替规律。"
    },
    {
        "id": "curated-syn-019",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s1",
        "sectionTitle": "第一节 商品经济和价值规律",
        "type": "single",
        "stem": "政治经济学关键对应“商品二因素与劳动二重性”，下列表述准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "具体劳动创造使用价值，抽象劳动形成价值"
            },
            {
                "key": "B",
                "text": "抽象劳动创造使用价值，具体劳动形成价值"
            },
            {
                "key": "C",
                "text": "商品价值量与社会劳动生产率变化呈正比例"
            },
            {
                "key": "D",
                "text": "商品经济基本矛盾是使用价值与价值的矛盾"
            }
        ],
        "answer": [
            "A"
        ],
        "subTopic": "集大成辨析 · 商品与劳动二重性核心逻辑",
        "notePointIds": [
            "ch4-s1-p2",
            "ch4-s1-p3"
        ],
        "explanation": "劳动二重性决定商品二因素：具体劳动创造使用价值（自然属性），抽象劳动形成价值（社会属性、唯一源泉）；商品价值量与社会必要劳动时间成正比、与社会劳动生产率成反比；私有制商品经济的基本矛盾是私人劳动与社会劳动的矛盾。"
    },
    {
        "id": "curated-syn-020",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s1",
        "sectionTitle": "第一节 商品经济和价值规律",
        "type": "multiple",
        "stem": "关于货币职能与价值规律，下列说法正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "货币最基本的两项职能是价值尺度与支付手段"
            },
            {
                "key": "B",
                "text": "执行价值尺度只需观念上的货币，执行流通手段必须是现实的货币"
            },
            {
                "key": "C",
                "text": "在赊购赊销和发放工资时，货币主要执行的是流通手段职能"
            },
            {
                "key": "D",
                "text": "价值规律发挥作用的表现形式是商品价格围绕价值自发上下波动"
            }
        ],
        "answer": [
            "B",
            "D"
        ],
        "subTopic": "集大成综合 · 货币职能与价值规律",
        "notePointIds": [
            "ch4-s1-p4",
            "ch4-s1-p5"
        ],
        "explanation": "货币执行价值尺度只需观念货币、执行流通手段必须用现实货币，二者才是货币最基本职能；价值规律表现形式是价格围绕价值波动。干扰项辨析：赊购赊销、缴税、发工资等延期结算场合执行的是“支付手段”职能，而非流通手段。"
    },
    {
        "id": "curated-syn-021",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s2",
        "sectionTitle": "第二节 资本主义经济制度",
        "type": "single",
        "stem": "关于不变资本（c）、可变资本（v）、剩余价值率（m'）与工资实质，表述准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "区分不变资本和可变资本的依据是资本价值周转方式与速度不同"
            },
            {
                "key": "B",
                "text": "资本主义工资的本质是工人全部活劳动创造的价值或价格表现"
            },
            {
                "key": "C",
                "text": "可变资本购买劳动力是剩余价值源泉，剥削程度由 m'=m/v 衡量"
            },
            {
                "key": "D",
                "text": "生产资料在生产过程中通过技术升级能够直接创造新增剩余价值"
            }
        ],
        "answer": [
            "C"
        ],
        "subTopic": "集大成辨析 · 不变/可变资本与工资",
        "notePointIds": [
            "ch4-s2-p1",
            "ch4-s2-p3",
            "ch4-s2-p7"
        ],
        "explanation": "按在剩余价值生产中所起的作用不同区分 c（生产资料，只转移旧价值）和 v（购买劳动力，唯一增殖源泉），m'=m/v 反映剥削率。干扰项辨析：按价值周转方式区分的是“固定资本与流动资本”；资本主义工资的本质是“劳动力”而非“劳动”的价值或价格。"
    },
    {
        "id": "curated-syn-022",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s2",
        "sectionTitle": "第二节 资本主义经济制度",
        "type": "multiple",
        "stem": "比较绝对剩余价值、相对剩余价值与超额剩余价值，下列表述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "绝对剩余价值是在必要劳动时间不变下靠延长工作日或提高劳动强度获得的"
            },
            {
                "key": "B",
                "text": "超额剩余价值一经形成就会长期固定存在，并取代相对剩余价值成为普遍规律"
            },
            {
                "key": "C",
                "text": "相对剩余价值是在工作日不变下靠全社会劳动生产率提高、缩短必要劳动时间获得的"
            },
            {
                "key": "D",
                "text": "超额剩余价值是个别企业提高劳动生产率、个别价值低于社会价值的差额"
            }
        ],
        "answer": [
            "A",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 三种剩余价值生产方式",
        "notePointIds": [
            "ch4-s2-p4"
        ],
        "explanation": "相对剩余价值是各资本家追逐超额剩余价值竞争在客观上形成的结果；一旦新技术在全行业普及，个别价值等于社会价值，超额剩余价值就会消失，从而转化为全社会的相对剩余价值。"
    },
    {
        "id": "curated-syn-023",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s2",
        "sectionTitle": "第二节 资本主义经济制度",
        "type": "multiple",
        "stem": "关于产业资本循环、资本积累与资本主义经济危机，下列论断准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "产业资本依次经过购买、生产、售卖三阶段，采取货币、生产、商品资本三种职能形式"
            },
            {
                "key": "B",
                "text": "资本有机构成提高导致对劳动力需求相对减少，形成相对过剩人口"
            },
            {
                "key": "C",
                "text": "产业资本连续循环的条件是三种职能形式在时间上并存、在空间上继起"
            },
            {
                "key": "D",
                "text": "资本主义经济危机的本质特征是社会商品相对于绝对生活需要的过剩"
            }
        ],
        "answer": [
            "A",
            "B"
        ],
        "subTopic": "集大成综合 · 资本循环/积累/经济危机",
        "notePointIds": [
            "ch4-s2-p5",
            "ch4-s2-p6",
            "ch4-s2-p8"
        ],
        "explanation": "产业资本循环必须满足“空间上并存、时间上继起”（干扰项故意互换！）；资本积累使有机构成提高并形成相对过剩人口。经济危机的本质特征是生产“相对过剩”（相对于劳动人民有支付能力的需求而言），而非绝对过剩。"
    },
    {
        "id": "curated-syn-024",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s3",
        "sectionTitle": "第三节 资本主义上层建筑",
        "type": "single",
        "stem": "揭示资本主义政治制度与意识形态的阶级本质与历史作用，最准确的判断是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "是伴随大工业自然形成的超阶级全民普世治理体系"
            },
            {
                "key": "B",
                "text": "既具反封建历史进步性，本质上又服务于资产阶级统治"
            },
            {
                "key": "C",
                "text": "因建立在雇佣剥削基础上，自始至终毫无历史进步性"
            },
            {
                "key": "D",
                "text": "独立于资本主义私有制经济基础而自我演化的观念形式"
            }
        ],
        "answer": [
            "B"
        ],
        "subTopic": "集大成辨析 · 资本主义上层建筑本质",
        "notePointIds": [
            "ch4-s3-p1",
            "ch4-s3-p2"
        ],
        "explanation": "资本主义政治制度与意识形态建立在私有制经济基础之上，不能脱离经济基础，也不是超阶级的普世体系。需用历史唯物主义辩证看待：反封建时具有历史进步性，确立后则体现鲜明的资产阶级统治本质与局限性。"
    },
    {
        "id": "curated-syn-025",
        "chapterId": "ch5",
        "chapterTitle": "第五章",
        "sectionId": "ch5-s1",
        "sectionTitle": "第一节 垄断资本主义的形成与发展",
        "type": "multiple",
        "stem": "关于私人垄断、国家垄断以及经济全球化核心考点，下列表述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "垄断产生于自由竞争引起的集中，垄断并未消除竞争反而使其更剧烈"
            },
            {
                "key": "B",
                "text": "金融寡头经济上通过“参与制”、政治上通过“个人联合”实行统治"
            },
            {
                "key": "C",
                "text": "国家垄断资本主义实质是国家政权与私人垄断资本结合，本质未变"
            },
            {
                "key": "D",
                "text": "经济全球化的三大动因是科技进步、跨国公司发展和各国经济体制变革"
            }
        ],
        "answer": [
            "A",
            "B",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 第五章核心总览",
        "notePointIds": [
            "ch5-s1-p1",
            "ch5-s1-p2",
            "ch5-s1-p3",
            "ch5-s1-p8"
        ],
        "explanation": "四项精准整合第五章主干考点：垄断与竞争关系、金融寡头“参与制/个人联合”手段、国家垄断资本主义本质未变、经济全球化三大动因（注意区分：生产/贸易/金融/企业经营全球化属于“表现”而非“动因”）。"
    },
    {
        "id": "curated-syn-026",
        "chapterId": "ch5",
        "chapterTitle": "第五章",
        "sectionId": "ch5-s2",
        "sectionTitle": "第二节 正确认识当代资本主义的新变化",
        "type": "single",
        "stem": "看待二战后当代资本主义在所有制、劳资关系与分配制度方面的新变化，正确结论是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "职工持股普及表明资本雇佣关系已经演变为人民共有制度"
            },
            {
                "key": "B",
                "text": "国家宏观调控和福利制度已经消除资本主义周期性经济危机"
            },
            {
                "key": "C",
                "text": "跨国公司发展使剩余价值规律不再在当代西方企业中生效"
            },
            {
                "key": "D",
                "text": "是在资本主义制度框架内的自我调节，未改变其根本性质"
            }
        ],
        "answer": [
            "D"
        ],
        "subTopic": "集大成辨析 · 当代资本主义新变化实质",
        "notePointIds": [
            "ch5-s2-p1",
            "ch5-s2-p2"
        ],
        "explanation": "战后法人资本兴起、职工持股、福利制度完善等新变化，实质是科技革命、工人斗争与统治阶级危机应对共同作用下的局部自我调节；生产资料私有制与雇佣劳动本质未变，基本矛盾与经济危机依然存在。"
    },
    {
        "id": "curated-syn-027",
        "chapterId": "ch6",
        "chapterTitle": "第六章",
        "sectionId": "ch6-s1",
        "sectionTitle": "第一节 社会主义五百年的历史进程",
        "type": "multiple",
        "stem": "汇总社会主义五百年两次伟大飞跃及列宁探索时期节点，说法准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "列宁实行新经济政策的核心举措是推行余粮征集制并取消商品货币关系"
            },
            {
                "key": "B",
                "text": "空想社会主义经历早期空想、平均主义和19世纪初批判空想社会主义三阶段"
            },
            {
                "key": "C",
                "text": "科学社会主义创立实现了社会主义从空想到科学的飞跃"
            },
            {
                "key": "D",
                "text": "俄国十月革命胜利实现了社会主义从理想到现实、一国到多国发展的飞跃"
            }
        ],
        "answer": [
            "B",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 社会主义五百年关键节点",
        "notePointIds": [
            "ch6-s1-p1",
            "ch6-s1-p2",
            "ch6-s1-p3"
        ],
        "explanation": "推行余粮征集制、取消商品货币关系的是“战时共产主义政策”；列宁在 1921 年转向“新经济政策”，改行粮食税并利用商品货币关系和国家资本主义发展生产力。"
    },
    {
        "id": "curated-syn-028",
        "chapterId": "ch7",
        "chapterTitle": "第七章",
        "sectionId": "ch7-s1",
        "sectionTitle": "第一节 展望未来共产主义新社会",
        "type": "multiple",
        "stem": "概括展望未来共产主义新社会的方法论原则与基本特征，准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "立足于剖析资本主义旧世界并从中发现新世界（科学预见一般特征）"
            },
            {
                "key": "B",
                "text": "物质财富极大丰富，消费资料实行按需分配"
            },
            {
                "key": "C",
                "text": "社会关系高度和谐，人们精神境界极大提高，国家消亡"
            },
            {
                "key": "D",
                "text": "每个人自由而全面的发展，人类从必然王国向自由王国飞跃"
            }
        ],
        "answer": [
            "A",
            "B",
            "C",
            "D"
        ],
        "subTopic": "集大成综合 · 第七章必背精华总览",
        "notePointIds": [
            "ch7-s1-p1",
            "ch7-s1-p2"
        ],
        "explanation": "第七章最核心全貌：科学预见方法论（剖析旧世界、揭示一般特征不画细枝末节）+ 三大基本特征（物质极大丰富与按需分配、社会关系高度和谐与国家消亡、每个人自由而全面发展）。"
    },
    {
        "id": "curated-syn-029",
        "chapterId": "ch0",
        "chapterTitle": "导论",
        "sectionId": "ch0-s1",
        "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
        "type": "multiple",
        "stem": "自觉学习和运用马克思主义，需要重点掌握贯穿其中的基本方法。下列属于马克思主义基本方法的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "实事求是的方法、辩证分析的方法"
            },
            {
                "key": "B",
                "text": "社会基本矛盾和主要矛盾的分析方法"
            },
            {
                "key": "C",
                "text": "历史分析的方法、阶级分析的方法和群众路线的方法"
            },
            {
                "key": "D",
                "text": "以概念逻辑推演替代历史经验检验的先验思辨法"
            }
        ],
        "answer": [
            "A",
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 马克思主义基本方法",
        "notePointIds": [
            "ch0-s1-p4",
            "ch0-s1-p1"
        ],
        "explanation": "马克思主义基本方法主要包括实事求是、辩证分析、社会基本矛盾和主要矛盾分析、历史分析、阶级分析及群众路线的方法；以概念推演取代实践检验属于唯心主义先验方法。"
    },
    {
        "id": "curated-syn-030",
        "chapterId": "ch0",
        "chapterTitle": "导论",
        "sectionId": "ch0-s1",
        "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
        "type": "multiple",
        "stem": "马克思主义创立既吸收了 19 世纪自然科学重大成果，又批判继承了人类优秀思想成果，下列对应准确的包括（ ）。",
        "options": [
            {
                "key": "A",
                "text": "三大自然科学前提：细胞学说、能量守恒与转化定律、生物进化论"
            },
            {
                "key": "B",
                "text": "德国古典哲学批判继承：黑格尔唯物论基本内核与费尔巴哈辩证法合理内核"
            },
            {
                "key": "C",
                "text": "英国古典政治经济学代表：亚当·斯密与大卫·李嘉图的劳动价值论"
            },
            {
                "key": "D",
                "text": "法英空想社会主义代表：黑格尔、亚当·斯密与罗伯特·欧文"
            }
        ],
        "answer": [
            "A",
            "C"
        ],
        "subTopic": "考点精炼 · 科学基础与批判继承",
        "notePointIds": [
            "ch0-s1-p2",
            "ch0-s1-p7"
        ],
        "explanation": "易混张冠李戴辨析：德国古典哲学中是吸收费尔巴哈“唯物主义基本内核”与黑格尔“辩证法合理内核”（干扰项把二人互换！）；英法空想社会主义三大代表是圣西门、傅里叶、欧文。"
    },
    {
        "id": "curated-syn-031",
        "chapterId": "ch0",
        "chapterTitle": "导论",
        "sectionId": "ch0-s1",
        "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
        "type": "multiple",
        "stem": "尽管世界和时代发生了深刻变化，马克思主义依然闪耀着真理光芒。下列准确概括马克思主义“当代价值”的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "它是观察当代世界变化的认识工具"
            },
            {
                "key": "B",
                "text": "它是指引当代中国发展的行动指南"
            },
            {
                "key": "C",
                "text": "它是引领人类社会进步的科学真理"
            },
            {
                "key": "D",
                "text": "它是为各国解决具体问题提供现成方案的理论体系"
            }
        ],
        "answer": [
            "A",
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 当代价值",
        "notePointIds": [
            "ch0-s1-p9",
            "ch0-s1-p3"
        ],
        "explanation": "教材将马克思主义当代价值概括为三点：观察当代世界变化的认识工具、指引当代中国发展的行动指南、引领人类社会进步的科学真理。干扰项陷阱：恩格斯指出马克思的整个世界观不是教义而是方法，它不提供解决具体历史问题的现成答案或套用方案。"
    },
    {
        "id": "curated-syn-032",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s1",
        "sectionTitle": "第一节 世界的多样性与物质统一性",
        "type": "multiple",
        "stem": "马克思主义论证了人类社会的物质性。下列能科学说明“人类社会具有物质性”的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "人类社会是自然界长期发展的产物，依然依赖和受制于自然界规律"
            },
            {
                "key": "B",
                "text": "人类获取生活资料的实践活动是以物质力量改造物质对象的客观活动"
            },
            {
                "key": "C",
                "text": "社会关系和政治制度一经形成便作为先验观念决定物质生产方式"
            },
            {
                "key": "D",
                "text": "物质资料的生产方式构成了人类社会存在和发展的基础"
            }
        ],
        "answer": [
            "A",
            "B",
            "D"
        ],
        "subTopic": "考点精炼 · 人类社会物质性与实践条件",
        "notePointIds": [
            "ch1-s1-p5",
            "ch1-s1-p12"
        ],
        "explanation": "人类社会的物质性体现于三个层面：自然界前提、物质生产实践的客观性以及物质资料生产方式（生产力与生产关系统一）的基础决定作用。社会关系归根到底受物质生产方式决定，而非相反。"
    },
    {
        "id": "curated-syn-033",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s2",
        "sectionTitle": "第二节 事物的普遍联系和变化发展",
        "type": "multiple",
        "stem": "深入把握事物的质、量、度规定性以及量变质变规律的复杂性，下列理解准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "质与事物存在并不是直接同一的，而量与事物的存在是直接同一的"
            },
            {
                "key": "B",
                "text": "度是保持事物质稳定性的数量界限，其两端极限叫关节点或临界点"
            },
            {
                "key": "C",
                "text": "量变和质变相互渗透：总过程中包含部分质变，质变中也包含量的扩张与收缩"
            },
            {
                "key": "D",
                "text": "凡是构成事物成分的排列次序发生变化，必然立即引起根本性质改变"
            }
        ],
        "answer": [
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 质、量、度与量变质变复杂性",
        "notePointIds": [
            "ch1-s2-p4",
            "ch1-s2-p7"
        ],
        "explanation": "易混陷阱辨析：质与事物的存在“直接同一”，而量与事物的存在“不是直接同一的”（干扰项故意颠倒！）；量变包括数量增减和要素排列次序变动，在“度”的范围内并不改变事物根本性质，只有超出关节点才发生质变。"
    },
    {
        "id": "curated-syn-034",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s2",
        "sectionTitle": "第二节 事物的普遍联系和变化发展",
        "type": "single",
        "stem": "把握否定之否定规律与“可能性和现实性”范畴时，下列判断符合教材原理的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "事物发展的“回复性”意味着原封不动地回到原来出发点"
            },
            {
                "key": "B",
                "text": "现实性与可能性相互依存，二者在特定条件下可以相互转化"
            },
            {
                "key": "C",
                "text": "抽象可能因缺乏现实充分依据，在任何阶段都不具发展意义"
            },
            {
                "key": "D",
                "text": "辩证否定的过程通常通过外部力量一次性完成而无曲折性"
            }
        ],
        "answer": [
            "B"
        ],
        "subTopic": "考点精炼 · 回复性曲折性与可能现实范畴",
        "notePointIds": [
            "ch1-s2-p8",
            "ch1-s2-p11"
        ],
        "explanation": "否定之否定的“回复性”是更高基础上的螺旋式上升而非简单循环；辩证否定是自我否定而非外力一次性完成；抽象可能虽然当前依据不充分，但在条件变化后仍可能转化为现实可能。"
    },
    {
        "id": "curated-syn-035",
        "chapterId": "ch1",
        "chapterTitle": "第一章",
        "sectionId": "ch1-s3",
        "sectionTitle": "第三节 唯物辩证法是认识世界和改造世界的根本方法",
        "type": "multiple",
        "stem": "唯物辩证法既是世界观又是科学的认识方法。下列属于教材阐述的“辩证思维基本方法”的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "归纳与演绎相统一（从个别到一般，再从一般到个别）"
            },
            {
                "key": "B",
                "text": "分析与综合相统一（分解要素与整合全体）"
            },
            {
                "key": "C",
                "text": "抽象与具体相统一（感性具体→思维抽象→思维具体）"
            },
            {
                "key": "D",
                "text": "逻辑与历史相统一（逻辑进程反映并修正历史进程的必然规律）"
            }
        ],
        "answer": [
            "A",
            "B",
            "C",
            "D"
        ],
        "subTopic": "考点精炼 · 辩证思维四大基本方法",
        "notePointIds": [
            "ch1-s3-p2",
            "ch1-s3-p5"
        ],
        "explanation": "辩证思维四大基本方法：归纳与演绎、分析与综合、抽象与具体（注意区分起点“感性具体”与终点“思维具体”）、逻辑与历史相统一。"
    },
    {
        "id": "curated-syn-036",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s1",
        "sectionTitle": "第一节 实践与认识",
        "type": "multiple",
        "stem": "实践活动是以改造客观世界为目的、主体与客体通过中介相互作用的过程。下列关于实践要素的表述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "实践主体是具有思维能力、从事社会实践和认识活动的现实的人"
            },
            {
                "key": "B",
                "text": "一切客观存在的自然物，无论是否进入人类实践范围都属于实践客体"
            },
            {
                "key": "C",
                "text": "实践中介包括物质性工具系统和语言符号工具系统两类"
            },
            {
                "key": "D",
                "text": "实践客体是实践活动所指向的客观对象，具有历史演变性"
            }
        ],
        "answer": [
            "A",
            "C",
            "D"
        ],
        "subTopic": "考点精炼 · 实践要素结构与中介系统",
        "notePointIds": [
            "ch2-s1-p5",
            "ch2-s1-p1"
        ],
        "explanation": "只有被纳入主体实践和认识活动范围的客观事物才成为实践客体，未经接触的自在自然物还不是实践客体；实践中介包括物质工具（肢体延长）和语言符号工具两类。"
    },
    {
        "id": "curated-syn-037",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s1",
        "sectionTitle": "第一节 实践与认识",
        "type": "single",
        "stem": "关于认识路线与认识中的理性、非理性因素作用，下列定位准确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "唯物主义坚持“从思想到物”，理性因素具激活驱动作用"
            },
            {
                "key": "B",
                "text": "唯心主义坚持“从物到思想”，先验论重视感性实践检验"
            },
            {
                "key": "C",
                "text": "唯物主义坚持“从物到思想”，非理性因素具激活驱动作用"
            },
            {
                "key": "D",
                "text": "情感意志等非理性因素脱离理性制约，仅干扰科学判断"
            }
        ],
        "answer": [
            "C"
        ],
        "subTopic": "考点精炼 · 两条认识路线与非理性因素",
        "notePointIds": [
            "ch2-s1-p3",
            "ch2-s1-p8"
        ],
        "explanation": "唯物主义反映论=从物到感觉和思想，唯心主义先验论=从感觉和思想到物。情感、意志等非理性因素虽须接受理性引导，但对人的认识活动发挥着激活、驱动与控制的积极作用。"
    },
    {
        "id": "curated-syn-038",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s2",
        "sectionTitle": "第二节 真理与价值",
        "type": "multiple",
        "stem": "实践作为检验认识真理性的标准，既是确定的，又是不确定的。对这一辩证统一关系理解准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "经过当前具体实践证实的科学理论，便获得了永久不可推翻的绝对形态"
            },
            {
                "key": "B",
                "text": "实践标准的确定性是指它是检验真理的唯一标准，归根结底能对一切认识作出检验"
            },
            {
                "key": "C",
                "text": "在具体实践暂不能验证理论时，逻辑证明可以替代实践成为最终裁决标准"
            },
            {
                "key": "D",
                "text": "实践标准的不确定性是指特定历史阶段的具体实践受条件制约，不能一次完成检验"
            }
        ],
        "answer": [
            "B",
            "D"
        ],
        "subTopic": "考点精炼 · 实践标准的确定性与不确定性",
        "notePointIds": [
            "ch2-s2-p3",
            "ch2-s2-p8"
        ],
        "explanation": "具体实践总受历史条件局限，不能一次性彻底证实或驳倒所有理论（更不能断言“永久不可推翻”）；逻辑证明只是检验真理的补充推理手段，其前提和规则真理性归根到底仍要接受社会实践检验。"
    },
    {
        "id": "curated-syn-039",
        "chapterId": "ch2",
        "chapterTitle": "第二章",
        "sectionId": "ch2-s2",
        "sectionTitle": "第二节 真理与价值",
        "type": "multiple",
        "stem": "关于哲学上的价值评价及其社会功能、以及新时代培育社会主义核心价值观，下列阐述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "价值评价属于主客体关系范畴，因而可以脱离真理尺度而独立确立标准"
            },
            {
                "key": "B",
                "text": "科学的价值评价建立在对客体状况与主体需要的正确认识之上"
            },
            {
                "key": "C",
                "text": "价值评价在实践中起着激励、制约和导向三大重要功能"
            },
            {
                "key": "D",
                "text": "我国从国家、社会、个人三个层面凝练社会主义核心价值观"
            }
        ],
        "answer": [
            "B",
            "C",
            "D"
        ],
        "subTopic": "考点精炼 · 价值评价标准与核心价值观",
        "notePointIds": [
            "ch2-s2-p4",
            "ch2-s2-p6"
        ],
        "explanation": "正确的价值评价必须以坚持真理尺度（符合客观规律）和最广大人民根本利益为客观准绳，不能脱离真理尺度；价值评价具有激励、制约和导向三大功能。"
    },
    {
        "id": "curated-syn-040",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s1",
        "sectionTitle": "第一节 人类社会的存在与发展",
        "type": "multiple",
        "stem": "社会意识具有复杂的内部结构并发挥重要文化功能。关于社会意识分类，下列划分正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "按主体划分为个体意识和群体意识，按层次分为社会心理和社会意识形式"
            },
            {
                "key": "B",
                "text": "自然科学、语言学和形式逻辑属于社会意识形态，具有鲜明阶级性"
            },
            {
                "key": "C",
                "text": "社会心理是对社会存在进行系统化、理论化加工后的高层次思想体系"
            },
            {
                "key": "D",
                "text": "政治法律思想、道德、艺术、宗教属于社会意识形态"
            }
        ],
        "answer": [
            "A",
            "D"
        ],
        "subTopic": "考点精炼 · 社会意识结构与文化功能",
        "notePointIds": [
            "ch3-s1-p8",
            "ch3-s1-p2"
        ],
        "explanation": "易混陷阱辨析：自然科学、语言学、形式逻辑属于“非意识形态”，通常不具有阶级性；“社会心理”是低层次、自发、不系统的感性反映，经过系统化、理论化加工的才是“社会意识形式”。"
    },
    {
        "id": "curated-syn-041",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s1",
        "sectionTitle": "第一节 人类社会的存在与发展",
        "type": "multiple",
        "stem": "梳理社会结构基本要素、国家制度形态与社会形态统一性，下列表述准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "生产力三个基本要素是劳动资料、劳动对象和劳动者，其中劳动者最活跃"
            },
            {
                "key": "B",
                "text": "国家本质上是一个阶级统治另一个阶级的工具"
            },
            {
                "key": "C",
                "text": "国体指各阶级在国家中的地位，政体指统治阶级实现统治的政权组织形式"
            },
            {
                "key": "D",
                "text": "社会形态是指同生产力一定发展阶段相适应的经济基础与政体结构的总和"
            }
        ],
        "answer": [
            "A",
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 生产力要素、国体政体与社会形态",
        "notePointIds": [
            "ch3-s1-p3",
            "ch3-s1-p9"
        ],
        "explanation": "国体决定政体、政体服务于国体；社会形态是“经济基础和上层建筑的统一体”（具体表现为经济形态、政治形态和意识形态三者的历史统一），而非仅由经济基础与政体构成。"
    },
    {
        "id": "curated-syn-042",
        "chapterId": "ch3",
        "chapterTitle": "第三章",
        "sectionId": "ch3-s3",
        "sectionTitle": "第三节 人民群众在历史发展中的作用",
        "type": "multiple",
        "stem": "围绕群众史观与英雄史观的对立及无产阶级政党的群众路线，下列说法成立的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "唯物史观主张人民群众创造历史，唯心史观把历史归结为少数英雄人物活动"
            },
            {
                "key": "B",
                "text": "群众观点包括坚信群众自己解放自己、全心全意为人民服务、向人民负责、向人民学习"
            },
            {
                "key": "C",
                "text": "人民群众是“历史剧中”的决定力量，其创造作用不受既定经济和文化条件制约"
            },
            {
                "key": "D",
                "text": "群众路线核心是一切为了群众、一切依靠群众，从群众中来、到群众中去"
            }
        ],
        "answer": [
            "A",
            "B",
            "D"
        ],
        "subTopic": "考点精炼 · 群众史观、群众观点与群众路线",
        "notePointIds": [
            "ch3-s3-p1",
            "ch3-s3-p3"
        ],
        "explanation": "群众观点侧重对待群众的根本态度（四条），群众路线侧重工作与领导方法（从群众中来、到群众中去）；任何时代的人民群众创造历史都要受当时客观经济、政治与精神文化条件的制约。"
    },
    {
        "id": "curated-syn-043",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s2",
        "sectionTitle": "第二节 资本主义经济制度",
        "type": "multiple",
        "stem": "资本主义生产关系在封建社会内部孕育并通过资本原始积累加速确立，准确描述的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "资本原始积累是资本主义制度确立后依靠资本家节俭储蓄剩余价值完成的"
            },
            {
                "key": "B",
                "text": "资本主义生产关系产生于小商品经济分化和商人、高利贷者转化两条途径"
            },
            {
                "key": "C",
                "text": "资本原始积累的两大主要途径是暴力剥夺农民土地和暴力掠夺货币财富"
            },
            {
                "key": "D",
                "text": "资本原始积累通过市场等价交换使直接生产者自愿放弃土地进入工厂"
            }
        ],
        "answer": [
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 资本主义起源与原始积累",
        "notePointIds": [
            "ch4-s2-p5",
            "ch4-s2-p1"
        ],
        "explanation": "注意区分“资本原始积累”与“资本积累”：原始积累发生在资本主义生产方式正式确立之前，靠的是暴力剥夺土地（圈地运动）和殖民掠夺，而非和平等价交换或剩余价值资本化（后者才是确立之后的“资本积累”）。"
    },
    {
        "id": "curated-syn-044",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s2",
        "sectionTitle": "第二节 资本主义经济制度",
        "type": "multiple",
        "stem": "综合马克思关于资本积累决定因素与社会总资本再生产的分析，下列说法正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "影响资本积累规模的因素包括剥削程度、劳动生产率、所用与所费资本差额及垫付资本量"
            },
            {
                "key": "B",
                "text": "社会总产品按实物最终用途分为第Ⅰ部类（生产资料）和第Ⅱ部类（消费资料）"
            },
            {
                "key": "C",
                "text": "社会总产品按价值构成均由不变资本(c)、可变资本(v)和剩余价值(m)组成"
            },
            {
                "key": "D",
                "text": "社会总资本再生产的核心问题在于实现第Ⅰ与第Ⅱ部类之间的实物形态完全均等"
            }
        ],
        "answer": [
            "A",
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 资本积累因素与社会总资本再生产",
        "notePointIds": [
            "ch4-s2-p4",
            "ch4-s2-p8"
        ],
        "explanation": "社会总资本再生产实现的核心问题是社会总产品的“价值补偿与实物补偿”双双实现，要求两大部类之间按恰当比例交换（而非实物数量简单均等），并呈现生产资料生产优先增长的趋势。"
    },
    {
        "id": "curated-syn-045",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s3",
        "sectionTitle": "第三节 资本主义上层建筑",
        "type": "multiple",
        "stem": "全面把握资本主义国家职能和政治制度的阶级实质与结构，下列表述准确的包括（ ）。",
        "options": [
            {
                "key": "A",
                "text": "随着现代普选制普及，资本主义国家政治统治职能已经让位于社会管理职能"
            },
            {
                "key": "B",
                "text": "对内职能包括政治统治职能和社会管理职能，对外维护本国资产阶级利益"
            },
            {
                "key": "C",
                "text": "政治制度主要包含民主法制制度、国家政权分权制衡形式及选举政党制度等"
            },
            {
                "key": "D",
                "text": "分权制衡和选举制度实质上是调节资产阶级内部利益并维持其统治的工具"
            }
        ],
        "answer": [
            "B",
            "C",
            "D"
        ],
        "subTopic": "考点精炼 · 资本主义国家职能与政治制度",
        "notePointIds": [
            "ch4-s3-p1",
            "ch4-s3-p3"
        ],
        "explanation": "资本主义国家的社会管理职能虽日益扩大，但从属于并服务于政治统治职能（维护资产阶级整体利益），后者并未被前者取代。"
    },
    {
        "id": "curated-syn-046",
        "chapterId": "ch4",
        "chapterTitle": "第四章",
        "sectionId": "ch4-s3",
        "sectionTitle": "第三节 资本主义上层建筑",
        "type": "single",
        "stem": "关于资本主义意识形态的本质及其历史作用，最符合马克思主义观点的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "它是超越特定阶级立场的社会共同伦理准则"
            },
            {
                "key": "B",
                "text": "它在反对封建专制的历史时期未发挥进步作用"
            },
            {
                "key": "C",
                "text": "它是独立于生产方式演进的纯精神思想体系"
            },
            {
                "key": "D",
                "text": "它是观念上层建筑，本质上为资本主义经济基础服务"
            }
        ],
        "answer": [
            "D"
        ],
        "subTopic": "考点精炼 · 资本主义意识形态本质",
        "notePointIds": [
            "ch4-s3-p2",
            "ch4-s3-p4"
        ],
        "explanation": "资本主义意识形态属于观念上层建筑，归根结底反映并服务于资本主义私有制经济基础；反封建阶段曾具历史进步性，掌权后则表现出明显的阶级局限性和虚伪性。"
    },
    {
        "id": "curated-syn-047",
        "chapterId": "ch5",
        "chapterTitle": "第五章",
        "sectionId": "ch5-s1",
        "sectionTitle": "第一节 垄断资本主义的形成与发展",
        "type": "multiple",
        "stem": "在分析自由竞争资本主义向垄断资本主义过渡时，准确区分“两个集中”及竞争特点的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "生产集中指生产资料、劳动力和商品生产日益集中于少数大企业"
            },
            {
                "key": "B",
                "text": "资本集中主要是指个别资本家通过剩余价值资本化扩大原有企业规模"
            },
            {
                "key": "C",
                "text": "垄断竞争手段除经济手段外还常用政治外交等非经济手段"
            },
            {
                "key": "D",
                "text": "垄断形成后在垄断部门内部消除了自由竞争，仅在国际市场保留竞争"
            }
        ],
        "answer": [
            "A",
            "C"
        ],
        "subTopic": "考点精炼 · 两个集中与垄断竞争特点",
        "notePointIds": [
            "ch5-s1-p1",
            "ch5-s1-p5"
        ],
        "explanation": "高发陷阱辨析：通过剩余价值资本化扩大规模叫“资本积聚”，而大资本吞并小资本或小资本合并成大资本才叫“资本集中”；垄断形成后并未消除竞争，反而使垄断组织内部、垄断与非垄断企业间、各垄断集团间竞争更加剧烈。"
    },
    {
        "id": "curated-syn-048",
        "chapterId": "ch5",
        "chapterTitle": "第五章",
        "sectionId": "ch5-s1",
        "sectionTitle": "第一节 垄断资本主义的形成与发展",
        "type": "multiple",
        "stem": "关于金融寡头统治机制、垄断利润与垄断价格对价值规律的作用，下列归纳正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "金融寡头经济上靠“参与制”、政治上靠“个人联合”实行统治"
            },
            {
                "key": "B",
                "text": "垄断利润主要源于加强对劳动人民剥削及占有其他企业、他国部分价值"
            },
            {
                "key": "C",
                "text": "垄断高价的长期存在使全社会商品价格总额必然长期高于价值总额"
            },
            {
                "key": "D",
                "text": "垄断价格出现未否定价值规律，全社会商品价格总额仍约等于价值总额"
            }
        ],
        "answer": [
            "A",
            "B",
            "D"
        ],
        "subTopic": "考点精炼 · 金融寡头与垄断利润来源",
        "notePointIds": [
            "ch5-s1-p2",
            "ch5-s1-p5"
        ],
        "explanation": "垄断价格只是使价值规律通过新的形式（垄断高价/垄断低价）发挥作用：一部分商品高于价值出售时，必然对应另一些部分低于价值出售或工人及其他企业价值被再分配，全社会价格总额仍等于价值总额。"
    },
    {
        "id": "curated-syn-049",
        "chapterId": "ch5",
        "chapterTitle": "第五章",
        "sectionId": "ch5-s1",
        "sectionTitle": "第一节 垄断资本主义的形成与发展",
        "type": "multiple",
        "stem": "关于国家垄断资本主义的历史定位、政府规制以及资本国际化扩展后果，下列论断准确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "国家垄断资本主义是垄断资本主义生产关系在自身范围内的部分质变"
            },
            {
                "key": "B",
                "text": "国家通过国有化介入重要经济部门，使垄断资本逐步转为社会主义公有制"
            },
            {
                "key": "C",
                "text": "垄断资本国际化对输入国带来资金技术同时，也常带来债务与附庸风险"
            },
            {
                "key": "D",
                "text": "发达国家常采用反托拉斯法与公共事业规制等手段限制极端垄断"
            }
        ],
        "answer": [
            "A",
            "C",
            "D"
        ],
        "subTopic": "考点精炼 · 国家垄断与资本国际化",
        "notePointIds": [
            "ch5-s1-p3",
            "ch5-s1-p6"
        ],
        "explanation": "国家垄断资本主义是资产阶级国家代表总资本家利益介入经济，属于资本主义生产关系自身范围内的部分质变，并未改变私有制和剥削实质。"
    },
    {
        "id": "curated-syn-050",
        "chapterId": "ch5",
        "chapterTitle": "第五章",
        "sectionId": "ch5-s2",
        "sectionTitle": "第二节 正确认识当代资本主义的新变化",
        "type": "multiple",
        "stem": "二战后当代资本主义发生一系列新变化，2008 年国际金融危机以来其内在矛盾再度凸显。下列判断正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "职工持股比例扩大表明资本控制权已从金融寡头转移至普通劳动者群体"
            },
            {
                "key": "B",
                "text": "新变化涉及所有制（法人资本兴起）、劳资关系、阶层结构与调节机制"
            },
            {
                "key": "C",
                "text": "当代资本主义新变化的根本动因在于福利国家制度彻底化解了基本矛盾"
            },
            {
                "key": "D",
                "text": "金融危机后的深层病灶集中表现为经济发展失调、政治体制失灵和社会融合失效"
            }
        ],
        "answer": [
            "B",
            "D"
        ],
        "subTopic": "考点精炼 · 战后新变化与当代危机矛盾",
        "notePointIds": [
            "ch5-s2-p1",
            "ch5-s2-p2"
        ],
        "explanation": "法人资本与少量职工持股并未改变大资本的控股权；当代新变化根本原因在于科技革命与生产力发展、工人阶级长期斗争及统治阶级的局部改良，基本矛盾并未被化解。"
    },
    {
        "id": "curated-syn-051",
        "chapterId": "ch6",
        "chapterTitle": "第六章",
        "sectionId": "ch6-s1",
        "sectionTitle": "第一节 社会主义五百年的历史进程",
        "type": "single",
        "stem": "19 世纪初期三大批判的空想社会主义者与其理想社会构想，下列对应无误的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "圣西门=实业制度；傅里叶=法郎吉；欧文=新和谐公社"
            },
            {
                "key": "B",
                "text": "圣西门=新和谐公社；傅里叶=实业制度；欧文=法郎吉"
            },
            {
                "key": "C",
                "text": "圣西门=乌托邦；傅里叶=太阳城；欧文=新和谐公社"
            },
            {
                "key": "D",
                "text": "莫尔=实业制度；康帕内拉=法郎吉；欧文=太阳城"
            }
        ],
        "answer": [
            "A"
        ],
        "subTopic": "考点精炼 · 空想社会主义流派与代表",
        "notePointIds": [
            "ch6-s1-p1",
            "ch6-s1-p2"
        ],
        "explanation": "精准人物配对：法圣西门=“实业制度”；法傅里叶=“和谐社会”（基层协作社“法郎吉”）；英欧文=“新和谐公社”。《乌托邦》作者是莫尔，《太阳城》作者是康帕内拉（均属早期空想社会主义）。"
    },
    {
        "id": "curated-syn-052",
        "chapterId": "ch6",
        "chapterTitle": "第六章",
        "sectionId": "ch6-s1",
        "sectionTitle": "第一节 社会主义五百年的历史进程",
        "type": "multiple",
        "stem": "梳理苏俄社会主义道路探索及苏东剧变的经验教训，下列表述正确的有（ ）。",
        "options": [
            {
                "key": "A",
                "text": "新经济政策的实质是苏俄放弃社会主义方向并退回自由资本主义轨道"
            },
            {
                "key": "B",
                "text": "战时共产主义政策以余粮征集制、取消商品货币和禁止自由贸易为特征"
            },
            {
                "key": "C",
                "text": "新经济政策改行粮食税，利用商品货币关系和国家资本主义发展生产力"
            },
            {
                "key": "D",
                "text": "东欧剧变和苏联解体的最根本原因是单纯受外部西方和平演变策略决定"
            }
        ],
        "answer": [
            "B",
            "C"
        ],
        "subTopic": "考点精炼 · 苏俄新经济政策与苏东剧变教训",
        "notePointIds": [
            "ch6-s1-p2",
            "ch6-s1-p4"
        ],
        "explanation": "列宁新经济政策在国家掌控制高点前提下利用市场和国家资本主义推进生产力，绝非退回资本主义；苏东剧变最根本原因是内部放弃了社会主义道路、无产阶级专政和马克思主义政党领导（外因通过内因起作用）。"
    },
    {
        "id": "curated-syn-053",
        "chapterId": "ch6",
        "chapterTitle": "第六章",
        "sectionId": "ch6-s2",
        "sectionTitle": "第二节 科学社会主义基本原则",
        "type": "single",
        "stem": "马克思指出：“无论哪一个社会形态，在它所能容纳的全部生产力发挥出来以前，是决不会灭亡的……”对“两个必然”与“两个决不会”关系理解正确的是（ ）。",
        "options": [
            {
                "key": "A",
                "text": "后者修正并否定了《共产党宣言》关于资本主义必然灭亡的科学判断"
            },
            {
                "key": "B",
                "text": "前者强调革命实践主观能动性，后者主张经济落后国家放弃社会变革"
            },
            {
                "key": "C",
                "text": "前者揭示历史发展的总趋势，后者阐明实现替代的客观条件与长期性"
            },
            {
                "key": "D",
                "text": "两者针对不同历史时期分别适用，在社会主义建设阶段不再内在统一"
            }
        ],
        "answer": [
            "C"
        ],
        "subTopic": "考点精炼 · 两个必然与两个决不会",
        "notePointIds": [
            "ch6-s2-p1",
            "ch6-s2-p2"
        ],
        "explanation": "“两个必然”揭示社会主义代替资本主义的历史必然性与大方向；“两个决不会”揭示过渡实现必须具备充分成熟的物质生产力条件，阐明了其长期性与艰巨性，二者内在统一、缺一不可。"
    },
    {
        "id": "curated-syn-054",
        "chapterId": "ch7",
        "chapterTitle": "第七章",
        "sectionId": "ch7-s1",
        "sectionTitle": "第一节 展望未来共产主义新社会",
        "type": "multiple",
        "stem": "马克思主义经典作家区别于空想乌托邦，坚持科学的方法论原则预见未来共产主义社会，具体原则包括（ ）。",
        "options": [
            {
                "key": "A",
                "text": "在揭示人类社会发展一般规律的基础上指明社会发展的方向"
            },
            {
                "key": "B",
                "text": "在剖析资本主义旧世界的过程中阐发未来新世界的特点"
            },
            {
                "key": "C",
                "text": "在社会主义社会发展实践中不断深化对未来共产主义社会的认识"
            },
            {
                "key": "D",
                "text": "立足于揭示未来社会的一般特征，而不对细枝末节作具体描绘"
            }
        ],
        "answer": [
            "A",
            "B",
            "C",
            "D"
        ],
        "subTopic": "考点精炼 · 预见未来社会四大方法论原则",
        "notePointIds": [
            "ch7-s1-p1",
            "ch7-s1-p2"
        ],
        "explanation": "经典作家科学展望未来社会的四大方法论原则：规律引路、剖析旧世界照亮新世界、实践中深化、仅揭示一般特征而不替后人设计具体细节。"
    }
]

    for idx, q in enumerate(raw_specs, start=1):
        sid = q["sectionId"]
        for pid in q["notePointIds"]:
            assert pid in valid_pids[sid], f"Invalid notePointId {pid} in {q['id']}"
        q["bankId"] = "curated"
        q["bankName"] = "集大成精选库"
        q["number"] = idx
        q["answerStr"] = "".join(q["answer"])

    return raw_specs


def main() -> int:
    parser = argparse.ArgumentParser(description="Build public curated_bank.json aligned to textbook syllabus rubric")
    parser.add_argument(
        "--zip",
        default="",
        help="Optional local textbook outline archive path for weighting; falls back to knowledge_notes.json",
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "src" / "data" / "curated_bank.json"),
        help="Output curated bank JSON",
    )
    parser.add_argument(
        "--telemetry-out",
        default=str(ROOT / "public" / "data" / "curated_telemetry_catalog.json"),
        help="Output text-free telemetry catalog JSON for synthesized questions",
    )
    args = parser.parse_args()

    bank = json.loads((ROOT / "src" / "data" / "questions.json").read_text(encoding="utf-8"))
    notes = json.loads((ROOT / "src" / "data" / "knowledge_notes.json").read_text(encoding="utf-8"))

    comp_section_text: dict[str, str] = {}
    comp_section_paras: dict[str, int] = {}
    comp_bold_terms: dict[str, set[str]] = {}

    zip_path = Path(args.zip) if args.zip else None
    if zip_path is not None and zip_path.is_file():
        import pack_vault as pv
        docs = pv.load_pdfs_from_zip(zip_path)
        try:
            comp_doc = next((d for name, d in docs.items() if "全面" in name), None)
            if comp_doc is None:
                raise SystemExit("Comprehensive rubric PDF not found inside --zip archive")
            comp = pv.parse_comprehensive(comp_doc)
        finally:
            for d in docs.values():
                d.close()

        for ch_idx, sec_idx, sec_id in SECTION_MAP:
            sec = comp[ch_idx]["sections"][sec_idx]
            non_gray_parts: list[str] = []
            terms: set[str] = set()
            for para in sec["paragraphs"]:
                p_text = "".join(r["t"] for r in para if r.get("k") != "g")
                if p_text.strip():
                    non_gray_parts.append(p_text)
                for r in para:
                    if r.get("k") in ("b", "bc", "c"):
                        t = norm_stem(r["t"])
                        if len(t) >= 2:
                            terms.add(t)
            comp_section_text[sec_id] = "\n".join(non_gray_parts)
            comp_section_paras[sec_id] = len(sec["paragraphs"])
            comp_bold_terms[sec_id] = terms
    else:
        for ch in bank["chapters"]:
            for sec in ch["sections"]:
                sid = sec["id"]
                sec_note = notes["sections"][sid]
                comp_section_text[sid] = " ".join(p["heading"] + " " + p["content"] for p in sec_note["points"])
                comp_section_paras[sid] = max(12, len(sec_note["points"]) * 5)
                comp_bold_terms[sid] = set()

    comp_section_grams = {sid: extract_bigrams(txt) for sid, txt in comp_section_text.items()}
    canonical = dedupe_canonical(bank["questions"])

    # Score every canonical question against its corresponding syllabus section
    scored_by_group: dict[tuple[str, str], list[tuple[float, dict, set[str]]]] = defaultdict(list)
    for q in canonical:
        sid = q["sectionId"]
        pids = q.get("notePointIds") or []
        if not pids:
            continue
        primary_pid = pids[0]

        q_txt = question_focus_text(q) + " " + (q.get("explanation") or "")
        q_grams = extract_bigrams(q_txt)
        sec_grams = comp_section_grams.get(sid, set())
        overlap_cnt = len(q_grams & sec_grams)
        term_hits = sum(1 for t in comp_bold_terms.get(sid, set()) if t in norm_stem(q_txt))

        # Exclude off-outline trivial items
        if comp_section_grams.get(sid) and overlap_cnt < 4 and term_hits == 0:
            continue

        # Richness & source quality score
        bank_bonus = 24.0 if q["bankId"] == "1jikao" else (12.0 if q["bankId"] == "103" else 5.0)
        corrob_bonus = min(15.0, (len(q.get("mergedBankNames") or []) - 1) * 8.0)
        type_bonus = 6.0 if q["type"] in ("single", "multiple") else 2.0
        len_penalty = 0.0 if 12 <= len(q.get("stem", "")) <= 150 else -3.0
        quality = (
            bank_bonus
            + corrob_bonus
            + type_bonus
            + min(24.0, term_hits * 4.5 + overlap_cnt * 0.45)
            + len_penalty
        )
        scored_by_group[(sid, primary_pid)].append((quality, q, extract_bigrams(question_focus_text(q))))

    # Determine per-section budget proportional to syllabus weight
    # Heavy sections (>=50 paras): up to 2 complementary qs per notePoint
    # Medium sections (22..49 paras): up to 1-2 qs per notePoint
    # Light sections (<22 paras): top 1 q per distinct aligned notePoint, capped per section
    selected_ids_set: set[str] = set()
    canon_by_id = {q["id"]: q for q in canonical}

    for ch in bank["chapters"]:
        ch_id = ch["id"]
        for sec in ch["sections"]:
            sid = sec["id"]
            paras = comp_section_paras.get(sid, 20)
            sec_points = notes["sections"][sid]["points"]

            if ch_id == "ch7":
                max_per_point = 1
                sec_cap = 3 if sid == "ch7-s1" else 2
            elif ch_id == "ch6":
                max_per_point = 1 if paras < 30 else 2
                sec_cap = 6 if sid == "ch6-s1" else (4 if sid == "ch6-s2" else 3)
            elif paras >= 55:
                max_per_point = 2
                sec_cap = 26
            elif paras >= 25:
                max_per_point = 2
                sec_cap = 16
            else:
                max_per_point = 1
                sec_cap = 5

            sec_picked: list[dict] = []
            # Round 1: pick best question per notePoint; Round 2: complementary type/cluster
            for rnd in range(max_per_point):
                for pt in sec_points:
                    if len(sec_picked) >= sec_cap:
                        break
                    pid = pt["id"]
                    candidates = sorted(
                        scored_by_group.get((sid, pid), []),
                        key=lambda x: (-x[0], x[1]["id"]),
                    )
                    if not candidates:
                        continue
                    existing_for_pid = [q for q in sec_picked if (q.get("notePointIds") or [None])[0] == pid]
                    if len(existing_for_pid) > rnd:
                        continue

                    existing_grams = [extract_bigrams(question_focus_text(q)) for q in existing_for_pid]
                    existing_types = {q["type"] for q in existing_for_pid}

                    best_cand = None
                    best_eff = -1e9
                    for score, q, fg in candidates:
                        if q["id"] in selected_ids_set:
                            continue
                        if any(jaccard(fg, eg) >= 0.40 for eg in existing_grams):
                            continue
                        eff = score
                        if q["type"] not in existing_types and existing_types:
                            eff += 12.0  # Strongly reward pairing single + multiple per concept!
                        if eff > best_eff:
                            best_eff = eff
                            best_cand = q

                    if best_cand is not None:
                        selected_ids_set.add(best_cand["id"])
                        sec_picked.append(best_cand)

    synthesized = build_synthesized_questions(notes)

    # Order selectedIds canonically matching bank["questions"] order
    selected_ids = [q["id"] for q in canonical if q["id"] in selected_ids_set]

    all_curated = [canon_by_id[qid] for qid in selected_ids] + synthesized
    type_counts = Counter(q["type"] for q in all_curated)
    ch_counts = Counter(q["chapterId"] for q in all_curated)

    curated_payload = {
        "meta": {
            "id": "curated",
            "name": "集大成精选库",
            "description": "按教材核心知识体系智能去重整合，并融合高频跨考点综合辨析题，助你考前高效吃透全书重点。",
            "totalCount": len(all_curated),
            "selectedCount": len(selected_ids),
            "synthesizedCount": len(synthesized),
            "judgeCount": type_counts.get("judge", 0),
            "singleCount": type_counts.get("single", 0),
            "multipleCount": type_counts.get("multiple", 0),
        },
        "selectedIds": selected_ids,
        "synthesizedQuestions": synthesized,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(curated_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    tel_items = [
        {
            "id": q["id"],
            "type": q["type"],
            "optionKeys": [o["key"] for o in q["options"]],
            "answer": list(q["answer"]),
            "textLen": len(q["stem"]) + sum(len(o["text"]) for o in q["options"]),
        }
        for q in synthesized
    ]
    tel_path = Path(args.telemetry_out)
    tel_path.parent.mkdir(parents=True, exist_ok=True)
    tel_path.write_text(
        json.dumps({"questions": tel_items}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    print(
        f"Built {out_path}: {len(all_curated)} total "
        f"({len(selected_ids)} selected + {len(synthesized)} synthesized) | "
        f"types={dict(type_counts)}"
    )
    print("  By chapter:", dict(sorted(ch_counts.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
