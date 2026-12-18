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
    consolidating scattered micro-facts into one focused master-review pass."""
    secs = notes_data["sections"]
    valid_pids = {sid: {p["id"] for p in s["points"]} for sid, s in secs.items()}

    raw_specs = [
        # ch0
        {
            "id": "curated-syn-001",
            "chapterId": "ch0",
            "chapterTitle": "导论",
            "sectionId": "ch0-s1",
            "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
            "type": "multiple",
            "stem": "关于马克思主义的科学内涵与基本特征，下列对应关系中准确的综合概括有（ ）。",
            "options": [
                {"key": "A", "text": "三大理论来源：德国古典哲学、英国古典政治经济学、英法空想社会主义"},
                {"key": "B", "text": "两大伟大发现：唯物史观和剩余价值学说"},
                {"key": "C", "text": "根本理论特征：实践基础上的科学性与革命性的统一"},
                {"key": "D", "text": "鲜明政治立场：维护一切阶级的共同抽象利益"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 导论总览",
            "notePointIds": ["ch0-s1-p1", "ch0-s1-p3"],
            "explanation": "A、B、C 准确整合了导论三大核心考点。马克思主义最鲜明的政治立场是人民至上，站在最广大人民（无产阶级和劳动人民）立场，而非超阶级的抽象“一切阶级”。",
        },
        {
            "id": "curated-syn-002",
            "chapterId": "ch0",
            "chapterTitle": "导论",
            "sectionId": "ch0-s1",
            "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
            "type": "single",
            "stem": "把马克思主义的理论基础、本质属性、政治立场与理论品质整合对照，其中被称为马克思主义“最重要的理论品质”的是（ ）。",
            "options": [
                {"key": "A", "text": "辩证唯物主义与历史唯物主义的世界观方法论"},
                {"key": "B", "text": "解放思想、实事求是、与时俱进"},
                {"key": "C", "text": "实现最广大人民的根本利益"},
                {"key": "D", "text": "人民性、实践性与发展性相统一"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 四个“最”对照",
            "notePointIds": ["ch0-s1-p3", "ch0-s1-p8"],
            "explanation": "易混“最”字一题搞定：最重要理论品质=解放思想、实事求是、与时俱进（选B）；A是世界观和方法论基础；C是最鲜明政治立场；最崇高社会理想=实现共产主义。",
        },
        # ch1-s1
        {
            "id": "curated-syn-003",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s1",
            "sectionTitle": "第一节 世界的多样性与物质统一性",
            "type": "multiple",
            "stem": "梳理马克思主义哲学基本问题与派别划分标准，下列说法成立的有（ ）。",
            "options": [
                {"key": "A", "text": "思维和存在何者为第一性，划分唯物主义和唯心主义"},
                {"key": "B", "text": "思维和存在有没有同一性，划分可知论和不可知论"},
                {"key": "C", "text": "古代朴素、近代形而上学和辩证唯物主义是唯物主义三种历史形态"},
                {"key": "D", "text": "存在与意识的关系同时也是划分辩证法与形而上学的直接标准"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 哲学基本问题与派别",
            "notePointIds": ["ch1-s1-p1", "ch1-s1-p7"],
            "explanation": "哲学基本问题两方面对应两对划分标准（A第一性→唯物/唯心；B同一性→可知/不可知），唯物主义经历三种形态（C）。划分辩证法与形而上学看“是否用联系、发展、全面观点看世界”，非D所述。",
        },
        {
            "id": "curated-syn-004",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s1",
            "sectionTitle": "第一节 世界的多样性与物质统一性",
            "type": "single",
            "stem": "把“物质特性、物质存在方式、运动根本属性、意识本质”对照记忆，下列四组配对完全准确的是（ ）。",
            "options": [
                {"key": "A", "text": "唯一特性=客观实在性；存在方式=运动；意识=人脑的分泌物"},
                {"key": "B", "text": "唯一特性=客观实在性；物质运动存在形式=时空；意识=客观存在的主观映象"},
                {"key": "C", "text": "根本属性=静止；存在方式=时空；意识=自然界长期发展的产物"},
                {"key": "D", "text": "唯一特性=可知性；存在方式=实践；意识=人脑对客观世界的机械照搬"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 物质/时空/意识四维配对",
            "notePointIds": ["ch1-s1-p2", "ch1-s1-p4"],
            "explanation": "一题记牢四个高频概念：物质唯一特性=客观实在性；运动是物质根本属性/存在方式，时空是运动着的物质的基本存在形式；意识是客观世界的主观映象（庸俗唯物主义才说人脑分泌物）。",
        },
        {
            "id": "curated-syn-005",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s1",
            "sectionTitle": "第一节 世界的多样性与物质统一性",
            "type": "multiple",
            "stem": "关于意识、人工智能与客观规律性、主观能动性的关系，下列判断正确的有（ ）。",
            "options": [
                {"key": "A", "text": "尊重客观规律是正确发挥主观能动性的前提"},
                {"key": "B", "text": "从实际出发、按客观规律办事是正确发挥能动性的基本途径"},
                {"key": "C", "text": "人工智能可以模拟甚至超越人类部分计算能力，但无法真正具备人的社会意识和实践目的性"},
                {"key": "D", "text": "只要充分发挥主观能动性，就能突破物质和客观规律的制约"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 能动性与人工智能",
            "notePointIds": ["ch1-s1-p11", "ch1-s1-p12"],
            "explanation": "尊重规律是前提、实践和从实际出发是条件/途径；AI 没有生命生理基础、社会实践和情感意志，不能取代人类意识；D 违背唯物论陷入唯意志论。",
        },
        # ch1-s2
        {
            "id": "curated-syn-006",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s2",
            "sectionTitle": "第二节 事物的普遍联系和变化发展",
            "type": "multiple",
            "stem": "将唯物辩证法三大规律在体系中的地位汇总对应，表述准确的有（ ）。",
            "options": [
                {"key": "A", "text": "对立统一规律是唯物辩证法的实质和核心，揭示发展的源泉和动力"},
                {"key": "B", "text": "量变质变规律揭示事物发展的形式和状态"},
                {"key": "C", "text": "否定之否定规律揭示事物发展的方向和道路"},
                {"key": "D", "text": "普遍联系与永恒发展规律是辩证法全部理论的实质与唯一核心"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 辩证法三大规律定位",
            "notePointIds": ["ch1-s2-p2", "ch1-s2-p4"],
            "explanation": "“总特征 vs 三大规律”一题拎清：联系和发展是两大“总特征”；三大规律中对立统一=实质与核心（源泉动力），量变质变=形式与状态，否定之否定=方向与道路（前进性与曲折性统一）。",
        },
        {
            "id": "curated-syn-007",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s2",
            "sectionTitle": "第二节 事物的普遍联系和变化发展",
            "type": "single",
            "stem": "在矛盾问题的原理中，常考“精髓”与“基础”之分：被称为矛盾问题精髓、且构成中国特色社会主义道路哲学基础的是（ ）。",
            "options": [
                {"key": "A", "text": "矛盾同一性与斗争性的辩证关系"},
                {"key": "B", "text": "矛盾普遍性与特殊性的辩证关系"},
                {"key": "C", "text": "主要矛盾与次要矛盾的平衡关系"},
                {"key": "D", "text": "事物发展内因与外因的相互关系"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 矛盾四大关系定位",
            "notePointIds": ["ch1-s2-p2", "ch1-s2-p3"],
            "explanation": "矛盾共性与个性（普遍性与特殊性）的辩证关系原理是关于事物矛盾问题的“精髓”，是马克思主义基本原理同各国具体实际相结合的哲学基础。",
        },
        {
            "id": "curated-syn-008",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s2",
            "sectionTitle": "第二节 事物的普遍联系和变化发展",
            "type": "multiple",
            "stem": "关于“新事物”“度”“辩证否定观”的辩证把握，下列表述正确的有（ ）。",
            "options": [
                {"key": "A", "text": "新事物的实质是符合历史前进方向、具有远大前途的东西，不以出现时间先后划分"},
                {"key": "B", "text": "“度”是保持事物质的稳定性的数量界限，认识度是坚持适度原则的前提"},
                {"key": "C", "text": "辩证否定的实质是“扬弃”，即既克服又保留、既批判又继承"},
                {"key": "D", "text": "凡是在形式上标新立异或最后出现的事物，在性质上就必然是新事物"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 发展/度/扬弃",
            "notePointIds": ["ch1-s2-p4", "ch1-s2-p7", "ch1-s2-p8"],
            "explanation": "新旧事物区分看合乎规律性与前途，不看出现早晚（排除D）；A、B、C 精准归纳了发展实质、度的界限以及辩证否定观的“扬弃”本质。",
        },
        # ch1-s3
        {
            "id": "curated-syn-009",
            "chapterId": "ch1",
            "chapterTitle": "第一章 世界的物质性及发展规律",
            "sectionId": "ch1-s3",
            "sectionTitle": "第三节 唯物辩证法是认识世界和改造世界的根本方法",
            "type": "multiple",
            "stem": "集中梳理唯物辩证法五对基本范畴，下列辨析正确的有（ ）。",
            "options": [
                {"key": "A", "text": "现象有真象也有假象，但无论是真象还是假象都客观表现了本质"},
                {"key": "B", "text": "必然性存在于偶然性之中，并通过大量偶然性表现出来"},
                {"key": "C", "text": "区分现实可能与抽象可能，关键在于考察在现实中有无充分根据和必要条件"},
                {"key": "D", "text": "错觉与假象完全等同，都是人脑主观臆造而脱离客观本质的虚幻印象"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 辩证法五对基本范畴",
            "notePointIds": ["ch1-s3-p1"],
            "explanation": "假象仍是客观现象（歪曲/反面表现本质），错觉才是主观感官错误，不能混淆（排除D）。A、B、C 高度浓缩了现象与本质、必然与偶然、可能与现实三大必考考点的考向。",
        },
        # ch2-s1
        {
            "id": "curated-syn-010",
            "chapterId": "ch2",
            "chapterTitle": "第二章 实践与认识及其发展规律",
            "sectionId": "ch2-s1",
            "sectionTitle": "第一节 实践与认识",
            "type": "multiple",
            "stem": "综合实践的三大基本特征、三种基本形式及其在认识中的地位，正确的有（ ）。",
            "options": [
                {"key": "A", "text": "实践具有客观实在性、自觉能动性和社会历史性三个基本特征"},
                {"key": "B", "text": "基本类型包括物质生产实践、社会政治实践和科学文化实践（其中物质生产实践最基本）"},
                {"key": "C", "text": "实践决定认识表现为：来源、动力、检验真理标准和最终目的"},
                {"key": "D", "text": "实践的直接现实性决定了一切真知都必须靠个人亲身实践获得直接经验"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 实践与认识全览",
            "notePointIds": ["ch2-s1-p1", "ch2-s1-p2"],
            "explanation": "一题拿下实践三大特征、三大类型和四条决定作用。人的多数知识来自间接经验（归根到底仍源于人类整体实践），不要求人人事必躬亲（排除D）。",
        },
        {
            "id": "curated-syn-011",
            "chapterId": "ch2",
            "chapterTitle": "第二章 实践与认识及其发展规律",
            "sectionId": "ch2-s1",
            "sectionTitle": "第一节 实践与认识",
            "type": "single",
            "stem": "对照“两条认识路线”与“感性—理性认识学派分歧”，下列配对完全准确的是（ ）。",
            "options": [
                {"key": "A", "text": "唯物主义反映论=先验论；唯理主义=片面夸大感性经验"},
                {"key": "B", "text": "唯物主义反映论=从物到感觉和思想；经验论=片面夸大感性认识而轻视理性思维"},
                {"key": "C", "text": "机械唯物主义反映论=能动革命的反映论；辩证唯物主义=直观反映论"},
                {"key": "D", "text": "理性认识到实践是认识过程第一次飞跃；实践到感性认识是第二次飞跃"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 认识路线与认识两度飞跃",
            "notePointIds": ["ch2-s1-p3", "ch2-s1-p7"],
            "explanation": "易混对比一次分清：两条路线（物→思想=唯物reflect论 vs 思想/感觉→物=唯心先验论）；感性→理性是第一次飞跃，理性→实践是第二次且更重要的飞跃（排除D）；机械唯物=消极直观反映论，辩证唯物=能动反映论（排除C）。",
        },
        # ch2-s2
        {
            "id": "curated-syn-012",
            "chapterId": "ch2",
            "chapterTitle": "第二章 实践与认识及其发展规律",
            "sectionId": "ch2-s2",
            "sectionTitle": "第二节 真理与价值",
            "type": "multiple",
            "stem": "把真理属性与检验标准整合考察，下列表述正确的有（ ）。",
            "options": [
                {"key": "A", "text": "真理的内容是客观的、形式是主观的，在同一条件下对同一客观对象的真理性认识只有一个（真理一元论）"},
                {"key": "B", "text": "真理的绝对性和相对性是同一客观真理的两重属性，二者相辅相成、相互包含"},
                {"key": "C", "text": "实践是检验真理的唯一标准，这是由真理的本性和实践的直接现实性共同决定的"},
                {"key": "D", "text": "实用主义主张“有用即真理”，正确指出了真理客观性与价值性无条件等价"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 真理核心考点集成",
            "notePointIds": ["ch2-s2-p1", "ch2-s2-p2", "ch2-s2-p3"],
            "explanation": "真理最核心四句话：客观内容决定一元性（A）、绝对与相对是同一真理的两重属性而非两种真理（B）、实践唯一标准因真理本性+实践直接现实性（C）。“有用即真理”混淆真理与主观实用价值（排除D）。",
        },
        {
            "id": "curated-syn-013",
            "chapterId": "ch2",
            "chapterTitle": "第二章 实践与认识及其发展规律",
            "sectionId": "ch2-s2",
            "sectionTitle": "第二节 真理与价值",
            "type": "single",
            "stem": "在区分哲学中的“价值特性”与“实践标准的确定性与不确定性”时，下列表述错误的是（ ）。",
            "options": [
                {"key": "A", "text": "价值的四个基本特性包括主体性、客观性、多维性与社会历史性"},
                {"key": "B", "text": "实践作为检验真理的标准既是绝对的（唯一性、最终性），又是相对的（具体历史局限性）"},
                {"key": "C", "text": "逻辑证明可以补充检验和推导真理，但最终必须经过实践检验，不能替代实践标准"},
                {"key": "D", "text": "由于价值具有主体性，所以价值大小完全随个人主观好恶而任意转移，不具有客观尺度"},
            ],
            "answer": ["D"],
            "subTopic": "集大成辨析 · 价值特性与实践标准辩证法",
            "notePointIds": ["ch2-s2-p4", "ch2-s2-p6"],
            "explanation": "价值主体性强调客体属性是否满足特定主体的需要，但主体需要和客体属性本身都是客观存在的，故价值兼具主体性与客观性（D错把主体性混为主观随意性）。",
        },
        # ch2-s3
        {
            "id": "curated-syn-014",
            "chapterId": "ch2",
            "chapterTitle": "第二章 实践与认识及其发展规律",
            "sectionId": "ch2-s3",
            "sectionTitle": "第三节 认识世界和改造世界",
            "type": "single",
            "stem": "从“必然王国”向“自由王国”飞跃的关键哲学理解是（ ）。",
            "options": [
                {"key": "A", "text": "摆脱一切自然与社会规律的制约，实现绝对无条件的心灵意志自由"},
                {"key": "B", "text": "在认识必然的基础上支配自然和人类自身的社会关系，自由是对必然的认识和对客观世界的改造"},
                {"key": "C", "text": "仅仅依靠科学技术的进步即可自发实现共产主义社会中的全面自由"},
                {"key": "D", "text": "停止主观能动活动，纯粹被动顺应历史必然趋势的自然演进"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 自由与必然辩证关系",
            "notePointIds": ["ch2-s3-p2"],
            "explanation": "马克思主义认为“自由是对必然的认识和对客观世界的改造”（B），自由与必然是对立统一的，不是摆脱规律制约的任性自由（A）。",
        },
        # ch3-s1
        {
            "id": "curated-syn-015",
            "chapterId": "ch3",
            "chapterTitle": "第三章 人类社会及其发展规律",
            "sectionId": "ch3-s1",
            "sectionTitle": "第一节 人类社会的存在与发展",
            "type": "multiple",
            "stem": "梳理社会存在与社会意识、社会基本矛盾的核心构成与关系，下列判断正确的有（ ）。",
            "options": [
                {"key": "A", "text": "地理环境、人口因素和物质生产方式构成社会存在，其中生产方式起决定作用"},
                {"key": "B", "text": "社会意识相对独立性最突出的表现，在于其对社会存在具有能动的反作用"},
                {"key": "C", "text": "政治法律制度、国家政权和意识形态构成的观念上层建筑统称上层建筑（政治上层建筑占主导）"},
                {"key": "D", "text": "生产力决定生产关系、经济基础决定上层建筑，两对矛盾中生产力是最活跃最革命的因素"},
            ],
            "answer": ["A", "B", "C", "D"],
            "subTopic": "集大成综合 · 唯物史观核心架构",
            "notePointIds": ["ch3-s1-p1", "ch3-s1-p2", "ch3-s1-p3", "ch3-s1-p4"],
            "explanation": "第三章第一节四块主干知识全囊括：社会存在三要素（生产方式决定）、社会意识相对独立性（最突出表现是能动反作用）、两对社会基本矛盾与政治上层建筑的核心（国家政权）。",
        },
        {
            "id": "curated-syn-016",
            "chapterId": "ch3",
            "chapterTitle": "第三章 人类社会及其发展规律",
            "sectionId": "ch3-s1",
            "sectionTitle": "第一节 人类社会的存在与发展",
            "type": "single",
            "stem": "围绕“经济基础”“生产力基本要素”和“社会形态”三个易混概念，下列表述准确的是（ ）。",
            "options": [
                {"key": "A", "text": "经济基础是指一定社会中所有生产力与生产关系的总和"},
                {"key": "B", "text": "生产关系中最根本、起决定作用的是生产资料所有制关系；社会经济形态是指同生产力一定阶段相适应的经济基础与上层建筑统一体"},
                {"key": "C", "text": "判断社会经济时代和生产力发展水平的主要标志是劳动者体力的强弱"},
                {"key": "D", "text": "“历史不过是追求着自己目的的人的活动而已”，否定社会发展客观规律的存在"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 经济基础与生产关系核心",
            "notePointIds": ["ch3-s1-p3", "ch3-s1-p4"],
            "explanation": "易混一并扫清：经济基础≠一切关系总和，而是占统治地位的生产关系总和；判断生产力与经济时代的主要标志是“生产工具”（排除C）；所有制关系在生产关系中决定其他两项（分配与人们地位关系）。",
        },
        # ch3-s2 & ch3-s3
        {
            "id": "curated-syn-017",
            "chapterId": "ch3",
            "chapterTitle": "第三章 人类社会及其发展规律",
            "sectionId": "ch3-s2",
            "sectionTitle": "第二节 社会历史发展的动力",
            "type": "single",
            "stem": "将社会发展的“根本动力、直接动力、重要动力与强大杠杆”一一对比，正确匹配是（ ）。",
            "options": [
                {"key": "A", "text": "根本动力=阶级斗争；直接动力（阶级社会）=社会基本矛盾；强大杠杆=改革"},
                {"key": "B", "text": "根本动力=社会基本矛盾；直接动力（阶级社会）=阶级斗争；强大杠杆=科学技术"},
                {"key": "C", "text": "根本动力=人民群众；直接动力=科技革命；强大杠杆=文化交流"},
                {"key": "D", "text": "根本动力=社会革命；重要动力=生产关系自我调整；强大杠杆=英雄人物"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 社会发展动力“帽子”对应",
            "notePointIds": ["ch3-s2-p1", "ch3-s2-p2", "ch3-s2-p4"],
            "explanation": "四个“动力”定位一次背准：根本动力=社会基本矛盾；阶级社会直接动力=阶级斗争（社会主义社会直接动力是改革）；社会形态更替决定力量=社会革命；强大杠杆/最高意义上的革命力量=科学技术。",
        },
        {
            "id": "curated-syn-018",
            "chapterId": "ch3",
            "chapterTitle": "第三章 人类社会及其发展规律",
            "sectionId": "ch3-s3",
            "sectionTitle": "第三节 人民群众在历史发展中的作用",
            "type": "multiple",
            "stem": "关于群众史观与历史人物作用评价，下列观点符合唯物史观的有（ ）。",
            "options": [
                {"key": "A", "text": "人民群众是社会物质财富、社会精神财富的创造者，也是社会变革的决定力量"},
                {"key": "B", "text": "唯物史观坚持“历史者，英雄之舞台也”，但认为个人创造历史不受社会条件制约"},
                {"key": "C", "text": "评价无产阶级领袖人物要坚持历史分析方法与阶级分析方法"},
                {"key": "D", "text": "杰出人物可以决定和加速具体历史事件的发生，但不能决定历史发展的总趋势"},
            ],
            "answer": ["A", "C", "D"],
            "subTopic": "集大成综合 · 人民群众与杰出人物",
            "notePointIds": ["ch3-s3-p1", "ch3-s3-p2", "ch3-s3-p3"],
            "explanation": "“历史者英雄之舞台”出自梁启超英雄史观（唯心史观），且任何人创造历史都要受客观经济与历史条件制约（排除B）。A、C、D 全面囊括唯物史观群众观点与人物评价原则。",
        },
        # ch4-s1
        {
            "id": "curated-syn-019",
            "chapterId": "ch4",
            "chapterTitle": "第四章 资本主义的本质及规律",
            "sectionId": "ch4-s1",
            "sectionTitle": "第一节 商品经济和价值规律",
            "type": "single",
            "stem": "政治经济学最关键的对应关系：“商品二因素 ← 劳动二重性”，下列因果与属性对照完全正确的一组是（ ）。",
            "options": [
                {"key": "A", "text": "具体劳动创造使用价值（自然属性，人与自然）；抽象劳动形成价值（社会属性，人与人关系）"},
                {"key": "B", "text": "抽象劳动创造使用价值（社会属性）；具体劳动形成价值（自然属性）"},
                {"key": "C", "text": "商品的价值量与社会必要劳动时间成反比，与社会劳动生产率成正比"},
                {"key": "D", "text": "商品经济的基本矛盾是使用价值与价值的矛盾，该矛盾在交换前即可彻底解决"},
            ],
            "answer": ["A"],
            "subTopic": "集大成辨析 · 商品与劳动二重性核心逻辑",
            "notePointIds": ["ch4-s1-p2", "ch4-s1-p3"],
            "explanation": "一题穿透第四章基石：具体劳动→使用价值（自然属性），抽象劳动→价值（唯一源泉、社会属性，A对B反）；商品价值量与社会必要劳动时间成正比、与劳动生产率成反比（C反）；私有制商品经济基本矛盾是私人劳动与社会劳动矛盾（排除D）。",
        },
        {
            "id": "curated-syn-020",
            "chapterId": "ch4",
            "chapterTitle": "第四章 资本主义的本质及规律",
            "sectionId": "ch4-s1",
            "sectionTitle": "第一节 商品经济和价值规律",
            "type": "multiple",
            "stem": "关于货币职能、价值规律作用及私有制商品经济基本矛盾，下列说法正确的有（ ）。",
            "options": [
                {"key": "A", "text": "执行价值尺度只需要观念上的货币；执行流通手段必须是现实的货币"},
                {"key": "B", "text": "货币最基本的两项职能是价值尺度与流通手段"},
                {"key": "C", "text": "价值规律通过价格围绕价值自发波动发挥配置资源、刺激技术改进和引发两极分化的作用"},
                {"key": "D", "text": "马克思认为劳动力成为商品是货币转化为资本、揭开商品拜物教全部秘密的唯一决定因素"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 货币职能与价值规律",
            "notePointIds": ["ch4-s1-p4", "ch4-s1-p5"],
            "explanation": "“劳动力成为商品”是货币转化为资本（进入第四章第二节资本流通）的前提条件，而非商品经济拜物教的唯一起源；A、B、C 准确汇总第一节高频必考组合。",
        },
        # ch4-s2
        {
            "id": "curated-syn-021",
            "chapterId": "ch4",
            "chapterTitle": "第四章 资本主义的本质及规律",
            "sectionId": "ch4-s2",
            "sectionTitle": "第二节 资本主义经济制度的本质",
            "type": "single",
            "stem": "马克思划分“不变资本（c）与可变资本（v）”以及衡量剥削程度“剩余价值率（m'）”，其中最准确的表述是（ ）。",
            "options": [
                {"key": "A", "text": "区分 c 和 v 的依据是资本周转速度与价值转移次数不同"},
                {"key": "B", "text": "可变资本用于购买劳动力，是剩余价值的真正源泉；剩余价值率 m'=m/v（或剩余劳动时间/必要劳动时间）"},
                {"key": "C", "text": "机器设备等生产资料能以自身物理损耗成倍创造出新增剩余价值"},
                {"key": "D", "text": "资本主义工资的本质是全部劳动（必要劳动+剩余劳动）的价值和价格"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 不变/可变资本与工资",
            "notePointIds": ["ch4-s2-p1", "ch4-s2-p3", "ch4-s2-p7"],
            "explanation": "一题对比三大易混点：区分 c 与 v 看“在剩余价值生产中所起的不同作用”（A说成周转次数那是固定资本vs流动资本！）；工资实质是劳动力价值或价格（不是劳动，排除D）；只有 v（活劳动）增殖，c 只转移旧价值（排除C）。",
        },
        {
            "id": "curated-syn-022",
            "chapterId": "ch4",
            "chapterTitle": "第四章 资本主义的本质及规律",
            "sectionId": "ch4-s2",
            "sectionTitle": "第二节 资本主义经济制度的本质",
            "type": "multiple",
            "stem": "比较绝对剩余价值、相对剩余价值与超额剩余价值，下列表述正确的有（ ）。",
            "options": [
                {"key": "A", "text": "绝对剩余价值是在必要劳动时间不变下靠延长工作日或提高劳动强度获得的"},
                {"key": "B", "text": "相对剩余价值是在工作日长度不变下靠全社会劳动生产率提高、缩短必要劳动时间获得的"},
                {"key": "C", "text": "超额剩余价值是个别资本家提高劳动生产率（个别价值低于社会价值）的结果，是暂时的"},
                {"key": "D", "text": "相对剩余价值生产是所有资本家长期自觉联合主动向社会让利形成的结果"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 三种剩余价值生产方式",
            "notePointIds": ["ch4-s2-p4"],
            "explanation": "相对剩余价值是通过各家资本家追逐“超额剩余价值”的无情竞争而在客观上共同实现的结果（排除D的“自觉让利”）。A、B、C 一眼看清三者区别与联系。",
        },
        {
            "id": "curated-syn-023",
            "chapterId": "ch4",
            "chapterTitle": "第四章 资本主义的本质及规律",
            "sectionId": "ch4-s2",
            "sectionTitle": "第二节 资本主义经济制度的本质",
            "type": "multiple",
            "stem": "关于产业资本循环、资本积累与资本主义经济危机，下列论断准确的有（ ）。",
            "options": [
                {"key": "A", "text": "产业资本依次经过购买、生产、售卖三阶段，采取货币资本、生产资本、商品资本三种职能形式"},
                {"key": "B", "text": "产业资本连续循环必须满足：三种职能空间上并存、时间上继起"},
                {"key": "C", "text": "资本有机构成提高直接造成相对过剩人口和资本主义积累的历史趋势，资本积累本质是剩余价值资本化"},
                {"key": "D", "text": "经济危机的本质特征是社会绝对物质产品极度匮乏导致工人无法存活"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 资本循环/积累/经济危机",
            "notePointIds": ["ch4-s2-p5", "ch4-s2-p6", "ch4-s2-p8"],
            "explanation": "经济危机的本质特征是“生产相对过剩”（相对于劳动人民有支付能力的需求过剩，而非绝对匮乏，排除D），根源在资本主义基本矛盾。A、B、C 把后半节核心要点一口气串齐。",
        },
        # ch4-s3
        {
            "id": "curated-syn-024",
            "chapterId": "ch4",
            "chapterTitle": "第四章 资本主义的本质及规律",
            "sectionId": "ch4-s3",
            "sectionTitle": "第三节 资本主义政治制度和意识形态",
            "type": "single",
            "stem": "揭示资本主义政治制度与意识形态的阶级本质，最核心的判断是（ ）。",
            "options": [
                {"key": "A", "text": "它是全人类超阶级普世价值的终极实现，完全消除了一切形式不平等"},
                {"key": "B", "text": "本质上是资产阶级进行政治统治和维持资本剥削的观念上层建筑与国家工具，具有历史进步性与阶级局限性双重面"},
                {"key": "C", "text": "其民主制度实现了实质意义上的全民共治，所有选民对经济命脉拥有平等支配权"},
                {"key": "D", "text": "资本主义政治法律制度完全由国家元首个人品德决定，与经济基础无必然联系"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 资本主义上层建筑本质",
            "notePointIds": ["ch4-s3-p1", "ch4-s3-p2"],
            "explanation": "资本主义政治与意识形态建立在私有制与雇佣劳动基础上，既有反对封建专制的历史进步性，本质上仍是为资产阶级专政服务的阶级统治工具。",
        },
        # ch5-s1
        {
            "id": "curated-syn-025",
            "chapterId": "ch5",
            "chapterTitle": "第五章 资本主义的发展及其趋势",
            "sectionId": "ch5-s1",
            "sectionTitle": "第一节 垄断资本主义形成与发展",
            "type": "multiple",
            "stem": "关于私人垄断、国家垄断以及经济全球化核心考点，下列表述正确的有（ ）。",
            "options": [
                {"key": "A", "text": "垄断产生于自由竞争引起的生产集中和资本集中，且垄断并未消灭竞争，反而使竞争更剧烈、形式更多样"},
                {"key": "B", "text": "金融寡头经济上通过“参与制”、政治上通过“个人联合”实行统治"},
                {"key": "C", "text": "国家垄断资本主义实质仍是私人垄断资本利用国家机器为垄断资产阶级利益服务（本质未变）"},
                {"key": "D", "text": "经济全球化的三大根本动因可概括为：科学技术的进步、跨国公司的发展以及各国经济体制变革"},
            ],
            "answer": ["A", "B", "C", "D"],
            "subTopic": "集大成综合 · 第五章核心总览",
            "notePointIds": ["ch5-s1-p1", "ch5-s1-p2", "ch5-s1-p3", "ch5-s1-p8"],
            "explanation": "A、B、C、D 将第五章最核心的“垄断与竞争关系”、“金融寡头手段”、“国家垄断实质”以及“经济全球化三大动因”高度集大成整合，全选均为必背考点。",
        },
        {
            "id": "curated-syn-026",
            "chapterId": "ch5",
            "chapterTitle": "第五章 资本主义的发展及其趋势",
            "sectionId": "ch5-s2",
            "sectionTitle": "第二节 正确认识当代资本主义的新变化",
            "type": "single",
            "stem": "看待二战后当代资本主义在劳资关系、分配制度与生产资料所有制方面的新变化，最根本的结论是（ ）。",
            "options": [
                {"key": "A", "text": "工人持有少量股票说明资本主义已彻底转变为人民所有制的社会主义"},
                {"key": "B", "text": "这些变化是在资本主义制度基本框架内的局部自我调节，并未改变资本主义剥削雇佣劳动的根本性质和基本矛盾"},
                {"key": "C", "text": "资本再生产周期性经济危机已经被国家宏观调控彻底消灭"},
                {"key": "D", "text": "当代资本主义新变化的主要根源在于资本家个人道德良知的自发觉醒"},
            ],
            "answer": ["B"],
            "subTopic": "集大成辨析 · 当代资本主义新变化实质",
            "notePointIds": ["ch5-s2-p1", "ch5-s2-p2"],
            "explanation": "核心一句话记住：无论股权分散、福利完善或跨国调配怎么“微调”，生产资料私人占有与雇佣劳动实质未变，资本主义基本矛盾依然存在。",
        },
        # ch6-s1
        {
            "id": "curated-syn-027",
            "chapterId": "ch6",
            "chapterTitle": "第六章 社会主义的发展及其规律",
            "sectionId": "ch6-s1",
            "sectionTitle": "第一节 社会主义五百年的历史进程",
            "type": "multiple",
            "stem": "汇总社会主义五百年两次伟大飞跃及列宁探索时期节点，说法准确的有（ ）。",
            "options": [
                {"key": "A", "text": "空想社会主义经历早期空想、平均主义和19世纪初批判空想社会主义（圣西门、傅立叶、欧文）三阶段"},
                {"key": "B", "text": "科学社会主义创立实现了社会主义从空想到科学的飞跃（标志是1848年《共产党宣言》发表）"},
                {"key": "C", "text": "俄国十月革命胜利实现了社会主义从理想到现实、一国到多国发展的实践飞跃"},
                {"key": "D", "text": "列宁实行“新经济政策”的核心特色是完全废除商品货币关系和禁止一切市场贸易"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "集大成综合 · 社会主义五百年关键节点",
            "notePointIds": ["ch6-s1-p1", "ch6-s1-p2", "ch6-s1-p3"],
            "explanation": "完全废除商品货币的是“战时共产主义政策”；列宁新经济政策（1921）恰恰是利用商品货币关系、粮食税和国家资本主义发展生产力（排除D）。",
        },
        # ch7-s1
        {
            "id": "curated-syn-028",
            "chapterId": "ch7",
            "chapterTitle": "第七章 共产主义崇高理想及其最终实现",
            "sectionId": "ch7-s1",
            "sectionTitle": "第一节 展望未来共产主义新社会",
            "type": "multiple",
            "stem": "概括展望未来共产主义新社会的方法论原则与基本特征，准确的有（ ）。",
            "options": [
                {"key": "A", "text": "立足于剖析资本主义旧世界并从中发现新世界（科学预见一般特征而不细化具体细节）"},
                {"key": "B", "text": "物质财富极大丰富，消费资料实行按需分配"},
                {"key": "C", "text": "社会关系高度和谐，人们精神境界极大提高，国家消亡"},
                {"key": "D", "text": "每个人自由而全面的发展，人类从必然王国向自由王国飞跃"},
            ],
            "answer": ["A", "B", "C", "D"],
            "subTopic": "集大成综合 · 第七章必背精华总览",
            "notePointIds": ["ch7-s1-p1", "ch7-s1-p2"],
            "explanation": "一题覆盖第七章最核心全貌：科学方法论（从剖析旧世界入手、只讲大方向不画空想细节）+ 三大基本特征（物质按需分配、社会和谐+国家消亡、人的自由全面发展）。",
        },
        # --- Enriched syllabus coverage: curated-syn-029 .. 054 ---
        {
            "id": "curated-syn-029",
            "chapterId": "ch0",
            "chapterTitle": "导论",
            "sectionId": "ch0-s1",
            "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
            "type": "multiple",
            "stem": "自觉学习和运用马克思主义，需要重点掌握贯穿其中的基本方法，下列属于马克思主义基本方法的有（ ）。",
            "options": [
                {"key": "A", "text": "实事求是的方法、辩证分析的方法"},
                {"key": "B", "text": "社会基本矛盾和主要矛盾的分析方法"},
                {"key": "C", "text": "历史分析的方法、阶级分析的方法和群众路线的方法"},
                {"key": "D", "text": "超越一切时代历史条件的概念先验演绎法"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 马克思主义基本方法",
            "notePointIds": ["ch0-s1-p4", "ch0-s1-p1"],
            "explanation": "导论明确指出马克思主义的基本方法主要包括实事求是、辩证分析、社会基本矛盾和主要矛盾分析、历史分析、阶级分析及群众路线的方法；D项脱离客观实践与历史条件，属于唯心主义先验思辨。",
        },
        {
            "id": "curated-syn-030",
            "chapterId": "ch0",
            "chapterTitle": "导论",
            "sectionId": "ch0-s1",
            "sectionTitle": "马克思主义是关于无产阶级和人类解放的科学",
            "type": "multiple",
            "stem": "马克思主义的创立既吸收了 19 世纪自然科学重大成果，又批判继承了人类优秀思想成果，下列对应准确的包括（ ）。",
            "options": [
                {"key": "A", "text": "三大自然科学基础：细胞学说、能量守恒与转化定律、生物进化论"},
                {"key": "B", "text": "德国古典哲学：批判吸收费尔巴哈唯物论基本内核与黑格尔辩证法合理内核"},
                {"key": "C", "text": "英国古典政治经济学与英法空想社会主义：亚当·斯密、大卫·李嘉图及圣西门、傅里叶、欧文"},
                {"key": "D", "text": "直接全盘照搬黑格尔的客观唯心主义体系和费尔巴哈的半截子唯物主义"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 科学基础与批判继承",
            "notePointIds": ["ch0-s1-p2", "ch0-s1-p7"],
            "explanation": "19 世纪三大科学发现提供自然科学前提，马恩批判吸收（而非照搬）德古哲学、英古经济学（斯密、李嘉图劳动价值论）和法英空想社会主义（圣西门、傅里叶、欧文）合理成分，创立新世界观。",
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
                {"key": "A", "text": "它是观察当代世界变化的认识工具"},
                {"key": "B", "text": "它是指引当代中国发展的行动指南"},
                {"key": "C", "text": "它是引领人类社会进步的科学真理"},
                {"key": "D", "text": "它是取代一切具体自然科学学科检验标准的终极百科全书"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 当代价值",
            "notePointIds": ["ch0-s1-p9", "ch0-s1-p3"],
            "explanation": "教材概括马克思主义当代价值包括认识工具、行动指南、科学真理三个维度；马克思主义提供世界观方法论指导，不能代替具体科学本身的研究与实验（D 错）。",
        },
        {
            "id": "curated-syn-032",
            "chapterId": "ch1",
            "chapterTitle": "第一章",
            "sectionId": "ch1-s1",
            "sectionTitle": "第一节 世界的多样性与物质统一性",
            "type": "multiple",
            "stem": "马克思主义不仅认为自然界是物质的，还论证了人类社会的物质性，以下能科学说明“人类社会具有物质性”和正确发挥主观能动性条件的有（ ）。",
            "options": [
                {"key": "A", "text": "人类社会是自然界长期发展的产物，依然依赖和受制于自然界规律"},
                {"key": "B", "text": "人类获取生活资料的实践活动是以物质力量改造物质对象的客观活动"},
                {"key": "C", "text": "物质资料的生产方式（生产力与生产关系总和）构成了人类社会存在和发展的基础"},
                {"key": "D", "text": "只要观念和意志足够坚定，就可以不依赖一定物质条件和手段改造世界"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 人类社会物质性与实践条件",
            "notePointIds": ["ch1-s1-p5", "ch1-s1-p12"],
            "explanation": "人类社会的物质性体现为自然前提、物质实践和物质资料生产方式基础；正确发挥主观能动性必须尊重客观规律、通过社会实践，并依赖于一定的物质条件和物质手段（D 错）。",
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
                {"key": "A", "text": "质是一事物区别于其他事物的内在规定性；量是可以用规模、速度等数量关系表示的规定性"},
                {"key": "B", "text": "度是保持事物质稳定性的数量界限，度两端极限叫关节点或临界点"},
                {"key": "C", "text": "量变和质变相互渗透：在总的量变过程包含部分质变，在质变过程也包含量的扩张与收缩"},
                {"key": "D", "text": "凡是发生事物场所变更或数量小幅增减，就一定意味着根本性质的改变"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 质、量、度与量变质变复杂性",
            "notePointIds": ["ch1-s2-p4", "ch1-s2-p7"],
            "explanation": "量变是数量增减和组成要素排列次序变动，在“度”的范围内并不改变事物根本性质；只有超出关节点才能实现质变，且量变质变呈现出渐进性与飞跃性相统一的复杂形态。",
        },
        {
            "id": "curated-syn-034",
            "chapterId": "ch1",
            "chapterTitle": "第一章",
            "sectionId": "ch1-s2",
            "sectionTitle": "第二节 事物的普遍联系和变化发展",
            "type": "single",
            "stem": "把握唯物辩证法否定之否定规律与“可能性和现实性”范畴时，下列判断完全符合教材原理的是（ ）。",
            "options": [
                {"key": "A", "text": "事物发展表现出的“回复性”意味着原封不动回到起点，陷入简单循环"},
                {"key": "B", "text": "现实性是指已经产生出来的有内在根据的、合乎必然性的存在；可能性和现实性相互依存、相互转化"},
                {"key": "C", "text": "没有现实也能孤立存在脱离现实条件的纯粹抽象可能"},
                {"key": "D", "text": "否定是外在力量一次完成的彻底销毁，不存在中间阶段倒退或曲折"},
            ],
            "answer": ["B"],
            "subTopic": "考点精炼 · 回复性曲折性与可能现实范畴",
            "notePointIds": ["ch1-s2-p8", "ch1-s2-p11"],
            "explanation": "否定之否定的“回复性”是高一级基础上的螺旋式上升而非简单循环（A 错）；没有现实就没有可能，反之亦然，区别现实可能与抽象可能重在看现实依据是否充分（C 错）。",
        },
        {
            "id": "curated-syn-035",
            "chapterId": "ch1",
            "chapterTitle": "第一章",
            "sectionId": "ch1-s3",
            "sectionTitle": "第三节 唯物辩证法是认识世界和改造世界的根本方法",
            "type": "multiple",
            "stem": "唯物辩证法既是世界观又是科学的认识方法。下列属于教材系统阐述的“辩证思维基本方法”的有（ ）。",
            "options": [
                {"key": "A", "text": "归纳与演绎相统一（从个别到一般，再从一般到个别）"},
                {"key": "B", "text": "分析与综合相统一（分解要素与整合全体）"},
                {"key": "C", "text": "抽象与具体相统一（感性具体→思维抽象→思维具体）"},
                {"key": "D", "text": "逻辑与历史相统一（逻辑进程反映并修正历史进程的必然规律）"},
            ],
            "answer": ["A", "B", "C", "D"],
            "subTopic": "考点精炼 · 辩证思维四大基本方法",
            "notePointIds": ["ch1-s3-p2", "ch1-s3-p5"],
            "explanation": "辩证思维方法体系正由归纳与演绎、分析与综合、抽象与具体（含两次飞跃区分“感性具体”与“思维具体”）、逻辑与历史相统一四大方法构成，是提升五大现代思维能力的工具基础。",
        },
        {
            "id": "curated-syn-036",
            "chapterId": "ch2",
            "chapterTitle": "第二章",
            "sectionId": "ch2-s1",
            "sectionTitle": "第一节 实践与认识",
            "type": "multiple",
            "stem": "实践活动是以改造客观世界为目的、主体与客体通过中介相互作用的过程，下列关于实践主体、客体与中介的表述正确的有（ ）。",
            "options": [
                {"key": "A", "text": "实践主体是具有思维能力、从事社会实践和认识活动的现实的人"},
                {"key": "B", "text": "实践中介包括作为人肢体延长与体能放大的物质性工具系统，以及语言符号工具系统"},
                {"key": "C", "text": "实践的基本形式包括物质生产实践、社会政治实践和科学文化实践（其中物质生产实践最基本）"},
                {"key": "D", "text": "凡是宇宙中存在的所有自然物，不论是否进入实践范围都已经成为实践客体"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 实践要素结构与中介系统",
            "notePointIds": ["ch2-s1-p5", "ch2-s1-p1"],
            "explanation": "实践客体仅指实践活动所指向的客观事物——只有纳入主体实践和认识对象范围的客观存在才成为实践与认识的客体（排除 D）；实践中介分为物质工具系统和语言符号工具系统两类。",
        },
        {
            "id": "curated-syn-037",
            "chapterId": "ch2",
            "chapterTitle": "第二章",
            "sectionId": "ch2-s1",
            "sectionTitle": "第一节 实践与认识",
            "type": "single",
            "stem": "在认识本质问题上存在着两条根本对立的认识路线，并且非理性因素也在认识过程中发挥不可忽视的作用。下列定位准确的选项是（ ）。",
            "options": [
                {"key": "A", "text": "唯物主义坚持“从思想和感觉到物”的反映论路线"},
                {"key": "B", "text": "唯心主义坚持“从物到感觉和思想”的先验论路线"},
                {"key": "C", "text": "唯物主义反映论坚持“从物到感觉和思想”；情感意志等非理性因素对认识起激活、驱动和控制作用"},
                {"key": "D", "text": "情感意志等非理性因素只能干扰科学理性判断，毫无积极作用"},
            ],
            "answer": ["C"],
            "subTopic": "考点精炼 · 两条认识路线与非理性因素",
            "notePointIds": ["ch2-s1-p3", "ch2-s1-p8"],
            "explanation": "两条路线切忌颠倒：唯物主义反映论=从物到感觉和思想；唯心主义先验论=从感觉和思想到物（认为认识头脑自生或上帝启示）。非理性因素虽不能脱离理性引导，但有激活、驱动和控制的积极作用。",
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
                {"key": "A", "text": "实践标准的确定性（绝对性）是指它是检验真理的唯一标准，归根结底能对一切认识作出最终检验"},
                {"key": "B", "text": "实践标准的不确定性（相对性）是指一定历史阶段的具体实践总受具体条件制约，不能一次性全部完成检验"},
                {"key": "C", "text": "实践检验真理是一个历史过程，应该把实践看作全部人类的、历史发展着的整个社会的实践"},
                {"key": "D", "text": "因为实践具有不确定性，所以逻辑证明在最后阶段能够取代实践成为最高裁决标准"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 实践标准的确定性与不确定性",
            "notePointIds": ["ch2-s2-p3", "ch2-s2-p8"],
            "explanation": "逻辑证明是检验真理的补充工具而非最终标准（D 错）：逻辑证明所用前提与推理规则本身的真理性归根结底仍要由社会实践检验。",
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
                {"key": "A", "text": "科学的价值评价必须建立在对客体状况的正确认识和主体需要的正确认识基础之上"},
                {"key": "B", "text": "价值评价在实践中起着激励、制约和导向三大重要功能"},
                {"key": "C", "text": "价值观是对社会存在反映并决定评价标准；我国从国家、社会、个人三个层面凝练社会主义核心价值观"},
                {"key": "D", "text": "价值评价纯粹取决于个人主观偏好，不存在客观的是非善恶衡量准绳"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 价值评价标准与核心价值观",
            "notePointIds": ["ch2-s2-p4", "ch2-s2-p6"],
            "explanation": "评价虽以主客体价值关系为内容，但绝非任意主观臆测——符合客观规律并与社会人民根本利益相一致才是正确评价标准；价值评价在实践中具有激励、制约和导向三大作用。",
        },
        {
            "id": "curated-syn-040",
            "chapterId": "ch3",
            "chapterTitle": "第三章",
            "sectionId": "ch3-s1",
            "sectionTitle": "第一节 人类社会的存在与发展",
            "type": "multiple",
            "stem": "社会意识具有复杂的内部结构并发挥重要文化功能。关于社会意识的分类与文化作用，下列划分和判断正确的有（ ）。",
            "options": [
                {"key": "A", "text": "按主体划分为个体意识和群体意识；按层次划分为社会心理和系统化的社会意识形式"},
                {"key": "B", "text": "政治法律思想、道德、宗教等属于社会意识形态；自然科学、语言学和一部分社会科学属于非意识形态"},
                {"key": "C", "text": "文化在社会发展中主要起到提供思想保证、精神动力、凝聚力量和智力支持的重要作用"},
                {"key": "D", "text": "逻辑学、语言学和自然科学与社会意识形态一样，都随不同经济基础而直接具有鲜明阶级性"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 社会意识结构与文化功能",
            "notePointIds": ["ch3-s1-p8", "ch3-s1-p2"],
            "explanation": "社会意识形式划分为上层建筑意识形态和非上层建筑的科学/思维工具（自然科学、语言学、形式逻辑等通常没有阶级性，可直接服务于不同社会制度）。",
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
                {"key": "A", "text": "生产力的三个基本要素是劳动资料（劳动手段）、劳动对象和劳动者（其中劳动者是最活跃因素）"},
                {"key": "B", "text": "国家本质上是一个阶级统治另一个阶级的工具"},
                {"key": "C", "text": "国体指社会各阶级在国家中的地位；政体指统治阶级实现其阶级统治的具体组织形式（政权构成形式）"},
                {"key": "D", "text": "社会形态是同生产力一定发展阶段相适应的经济基础与上层建筑的统一体，仅表现为单一经济形态"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 生产力要素、国体政体与社会形态",
            "notePointIds": ["ch3-s1-p3", "ch3-s1-p9"],
            "explanation": "国体决定政体、政体服从并体现国体；社会形态则是“社会经济形态、政治形态、意识形态三者历史的、具体的统一”（D 漏掉了政治形态和意识形态）。",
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
                {"key": "A", "text": "唯物史观是群众史观，认为人民群众是历史的创造者；唯心史观是英雄史观，把历史归结为少数帝王将相活动"},
                {"key": "B", "text": "群众观点基本内容包括：坚信人民群众自己解放自己、全心全意为人民服务、一切向人民负责、虚心向人民学习"},
                {"key": "C", "text": "党的群众路线核心内容是一切为了群众，一切依靠群众，从群众中来，到群众中去"},
                {"key": "D", "text": "人民群众历史作用的发挥不受任何社会历史条件（经济、政治、文化）的客观制约"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 群众史观、群众观点与群众路线",
            "notePointIds": ["ch3-s3-p1", "ch3-s3-p3"],
            "explanation": "注意区分两组概念：群众观点解决“为了谁、向谁学、信谁”（坚信自己解放自己等四条）；群众路线强调工作领导方法（一切为了/依靠群众，从群众中来到群众中去）。群众创造历史同样受既定历史条件制约（D 错）。",
        },
        {
            "id": "curated-syn-043",
            "chapterId": "ch4",
            "chapterTitle": "第四章",
            "sectionId": "ch4-s2",
            "sectionTitle": "第二节 资本主义经济制度",
            "type": "multiple",
            "stem": "资本主义生产关系在封建社会内部孕育并通过资本原始积累加速确立，关于这一历史过程准确的描述有（ ）。",
            "options": [
                {"key": "A", "text": "资本主义生产关系产生的两条历史途径：从小商品经济分化出来、从商人和高利贷者转化而来"},
                {"key": "B", "text": "资本原始积累是通过暴力使直接生产者与生产资料相分离、使货币财富迅速集中于少数人手中的过程"},
                {"key": "C", "text": "资本原始积累的两大主要途径是用暴力手段剥夺农民土地（如英国圈地运动）和用暴力手段掠夺货币财富（殖民掠夺等）"},
                {"key": "D", "text": "资本原始积累主要靠资本家自身节衣缩食积累剩余价值完成"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 资本主义起源与原始积累",
            "notePointIds": ["ch4-s2-p5", "ch4-s2-p1"],
            "explanation": "资本原始积累不是靠资本家勤俭储蓄（D 是资产阶级粉饰说教），而是血腥暴力分离劳动者与土地、掠夺美洲亚洲金银及奴隶贸易，发生于资本主义正式确立之前。",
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
                {"key": "A", "text": "决定资本积累规模的主要因素包括剥削程度、劳动生产率高低、所用与所费资本差额以及资本家垫付资本大小"},
                {"key": "B", "text": "社会总产品按实物最终用途分为第Ⅰ部类（生产资料部类）和第Ⅱ部类（消费资料部类）"},
                {"key": "C", "text": "社会总产品按价值构成均由不变资本(c)、可变资本(v)和剩余价值(m)三部分构成"},
                {"key": "D", "text": "社会资本再生产顺利实现的唯一条件就是只要第Ⅰ部类尽量生产足够多的消费资料即可"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 资本积累因素与社会总资本再生产",
            "notePointIds": ["ch4-s2-p4", "ch4-s2-p8"],
            "explanation": "马克思《资本论》第二卷两大部类划分与价值三分（c+v+m）揭示社会总资本再生产的核心问题是实物补偿与价值补偿双双实现、两大部类之间保持恰当比例关系，且生产资料生产客观上优先增长。",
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
                {"key": "A", "text": "资本主义国家职能包括对内职能（政治统治职能与社会管理职能）和对外职能（国际交往与维护资产阶级国家利益）"},
                {"key": "B", "text": "资本主义政治制度主要包含资本主义民主制度、法制制度、国家政权分权制衡组织形式与选举政党制度等"},
                {"key": "C", "text": "资本主义分权制衡、普选制在形式上体现法治民主原则，实质上仍是资产阶级进行阶级统治、调节内部利益的工具"},
                {"key": "D", "text": "资本主义选举制度和多党制已实现全体无产阶级和资产阶级平等共享国家最高统治权"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 资本主义国家职能与政治制度",
            "notePointIds": ["ch4-s3-p1", "ch4-s3-p3"],
            "explanation": "资产阶级政权在历史上有打破封建专制的进步性，并建立分权制衡和议会竞选规则，但由于生产资料私有制与金钱政治制约，其根本阶级实质仍是少数资产阶级统治广大劳动人民。",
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
                {"key": "A", "text": "它属于纯中立超阶级的全人类永恒精神财富"},
                {"key": "B", "text": "它是资本主义社会条件下的观念上层建筑，本质上是为资本主义经济基础（资产阶级利益）服务的"},
                {"key": "C", "text": "资本主义自由平等观念自始至终在人类历史上没有任何进步作用"},
                {"key": "D", "text": "它独立于资本主义生产方式而自动形成"},
            ],
            "answer": ["B"],
            "subTopic": "考点精炼 · 资本主义意识形态本质",
            "notePointIds": ["ch4-s3-p2", "ch4-s3-p4"],
            "explanation": "资本主义意识形态是观念上层建筑，为资本主义私有制经济基础服务；反封建时“天赋人权、自由平等”曾有历史进步性，资产阶级掌权后则带有明显阶级局限性与虚伪性，需辩证批判看待。",
        },
        {
            "id": "curated-syn-047",
            "chapterId": "ch5",
            "chapterTitle": "第五章",
            "sectionId": "ch5-s1",
            "sectionTitle": "第一节 垄断资本主义的形成与发展",
            "type": "multiple",
            "stem": "在分析自由竞争资本主义向垄断资本主义过渡时，准确区分“生产集中与资本集中”及“垄断竞争与自由竞争”的有（ ）。",
            "options": [
                {"key": "A", "text": "生产集中是指生产资料、劳动力和商品生产日益集中于少数大企业；资本集中是大资本吞并小资本或小资本合并成大资本"},
                {"key": "B", "text": "垄断竞争在目的上旨在获取高额垄断利润和巩固垄断地位；自由竞争旨在追求更多普通利润和扩大积累"},
                {"key": "C", "text": "垄断竞争手段既包括经济手段也更包括政治外交等经济领域以外手段，范围覆盖国内与国际市场"},
                {"key": "D", "text": "垄断出现后已经完全彻底消除了资本主义竞争现象"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 两个集中与垄断竞争特点",
            "notePointIds": ["ch5-s1-p1", "ch5-s1-p5"],
            "explanation": "高发陷阱提醒：垄断产生于竞争但**不能消除竞争**，反而使垄断内部、垄断与非垄断企业间、各垄断集团间竞争更加激烈残酷（排除 D）。",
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
                {"key": "A", "text": "金融寡头在经济上通过“参与制”（掌握一定数量股票层层控制企业）实现统治，在政治上主要通过“个人联合”操控政权"},
                {"key": "B", "text": "垄断利润主要来自对本国无产阶级等劳动人民剥削加强、通过垄断高价/低价占有其他企业及发展中国家部分价值"},
                {"key": "C", "text": "垄断价格包括垄断高价和垄断低价，但垄断价格的产生并未否定价值规律，全社会商品价格总额依然约等于价值总额"},
                {"key": "D", "text": "因为实行了垄断价格，所以垄断资本家凭借市场权力可以脱离剩余价值直接创造无限社会新价值"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 金融寡头与垄断利润来源",
            "notePointIds": ["ch5-s1-p2", "ch5-s1-p5"],
            "explanation": "必考点对照：金融寡头经济靠“参与制”、政治靠“个人联合”；垄断价格并未推翻价值规律，而是使价值规律采取垄断价格这种新表现形式发挥作用，价值总量并未凭空增加。",
        },
        {
            "id": "curated-syn-049",
            "chapterId": "ch5",
            "chapterTitle": "第五章",
            "sectionId": "ch5-s1",
            "sectionTitle": "第一节 垄断资本主义的形成与发展",
            "type": "multiple",
            "stem": "关于国家垄断资本主义的历史定位、政府市场规制以及垄断资本国际化扩展后果，下列论断准确的是（ ）。",
            "options": [
                {"key": "A", "text": "国家垄断资本主义是垄断资本主义生产关系在自身范围内的部分质变，并未改变资本主义私有制本质"},
                {"key": "B", "text": "垄断资本在国际范围扩展对输入国带来资金技术的同时，也常带来债务负担、经济附庸化及环境代价"},
                {"key": "C", "text": "发达资本主义国家为维护国内市场秩序，常采用反托拉斯法与公共事业规制等手段限制极端不正当垄断"},
                {"key": "D", "text": "国家垄断资本主义由于国家介入国有企业，已经转变为社会主义公有制经济形态"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 国家垄断与资本国际化",
            "notePointIds": ["ch5-s1-p3", "ch5-s1-p6"],
            "explanation": "国家垄断资本主义（政权与私人垄断结合）是资本主义自身范围内部分质变——仍是“总资本家”代表资产阶级整体利益，不等于社会主义公有制（D 错）。",
        },
        {
            "id": "curated-syn-050",
            "chapterId": "ch5",
            "chapterTitle": "第五章",
            "sectionId": "ch5-s2",
            "sectionTitle": "第二节 正确认识当代资本主义的新变化",
            "type": "multiple",
            "stem": "二战后当代资本主义发生了一系列新变化，但 2008 年国际金融危机以来其内在矛盾冲突重新激化。下列判断正确的有（ ）。",
            "options": [
                {"key": "A", "text": "新变化表现涉及生产资料所有制（法人资本兴起）、劳资关系（职工持股福利缓解）、阶层结构、经济调节和政治制度"},
                {"key": "B", "text": "2008 年金融危机以来的深层病灶集中表现在：经济发展“失调”、政治体制“失灵”、社会融合机制“失效”"},
                {"key": "C", "text": "新变化根本原因仍是科技革命与生产力推动、工人斗争及资产阶级局部改良，本质仍是在资本主义框架内的自我调节"},
                {"key": "D", "text": "当代员工持股和高福利政策表明雇佣工人已经全部转化为资本企业真正主人，剥削彻底终结"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 战后新变化与当代危机矛盾",
            "notePointIds": ["ch5-s2-p1", "ch5-s2-p2"],
            "explanation": "员工持股比例微不足道且没有控制权，福利本质仍是劳动力再生产必要生活资料的另一种转移支付，故当代新变化并未触动资本主义私有制与雇佣剥削内核。",
        },
        {
            "id": "curated-syn-051",
            "chapterId": "ch6",
            "chapterTitle": "第六章",
            "sectionId": "ch6-s1",
            "sectionTitle": "第一节 社会主义五百年的历史进程",
            "type": "single",
            "stem": "19 世纪初期三大批判的空想社会主义者各自提出了经典理想社会构想，同时也存在根本历史局限性。下列人物与理想社会方案对应完全无误的是（ ）。",
            "options": [
                {"key": "A", "text": "圣西门提出“实业制度”；傅里叶设想建立“和谐社会”（以“法郎吉”为基本单位）；欧文实验“新和谐公社”"},
                {"key": "B", "text": "圣西门创立“新和谐公社”；傅里叶推行“实业制度”；欧文设计“法郎吉”"},
                {"key": "C", "text": "莫尔建立“巴黎公社”；康帕内拉构建“实业制度”；巴贝夫筹建第一国际"},
                {"key": "D", "text": "圣西门、傅里叶与欧文已经科学指明了无产阶级是埋葬资本主义的依靠力量和暴力革命道路"},
            ],
            "answer": ["A"],
            "subTopic": "考点精炼 · 空想社会主义流派与代表",
            "notePointIds": ["ch6-s1-p1", "ch6-s1-p2"],
            "explanation": "记住人物—名词精确配对：法圣西门=实业制度；法傅里叶=和谐社会（基层协作社“法郎吉”）；英欧文=新和谐公社；莫尔是早期代表作《乌托邦》。三大空想家的共同局限是只看到无产阶级受苦、幻想靠和平示范或劝说富人感化实现社会改造。",
        },
        {
            "id": "curated-syn-052",
            "chapterId": "ch6",
            "chapterTitle": "第六章",
            "sectionId": "ch6-s1",
            "sectionTitle": "第一节 社会主义五百年的历史进程",
            "type": "multiple",
            "stem": "梳理苏联探索社会主义道路及苏东剧变的经验教训，下列表述正确的有（ ）。",
            "options": [
                {"key": "A", "text": "战时共产主义政策以余粮征集制、取消商品货币和禁止自由贸易为特征，虽助赢得国内战争但脱离后来经济水平和农民需求"},
                {"key": "B", "text": "新经济政策改行粮食税、承认和利用商品货币关系允许贸易自由，并通过租赁制、合作制、雇佣制等多种形式利用国家资本主义"},
                {"key": "C", "text": "东欧剧变、苏联解体最根本的内部原因是放弃了社会主义道路、放弃了无产阶级专政和马克思主义政党领导"},
                {"key": "D", "text": "新经济政策实行允许商品贸易意味着苏俄主动倒退回纯粹私人垄断资本主义道路"},
            ],
            "answer": ["A", "B", "C"],
            "subTopic": "考点精炼 · 苏俄新经济政策与苏东剧变教训",
            "notePointIds": ["ch6-s1-p2", "ch6-s1-p4"],
            "explanation": "列宁新经济政策的伟大突破在于突破教条，认识到在经济落后大国不能直接跳过商品经济阶段（退一步是为了进两步），坚持国家掌控制高点前提下利用市场和国家资本主义推进生产力。",
        },
        {
            "id": "curated-syn-053",
            "chapterId": "ch6",
            "chapterTitle": "第六章",
            "sectionId": "ch6-s2",
            "sectionTitle": "第二节 科学社会主义基本原则",
            "type": "single",
            "stem": "马克思指出：“无论哪一个社会形态，在它所能容纳的全部生产力发挥出来以前，是决不会灭亡的；而新的更高的生产关系，在它的物质存在条件在旧社会的胎胞里成熟以前，是决不会出现的。”对“两个必然”与“两个决不会”关系理解正确的是（ ）。",
            "options": [
                {"key": "A", "text": "“两个决不会”否定了《共产党宣言》中“资产阶级灭亡和无产阶级胜利同样不可避免”的判断"},
                {"key": "B", "text": "两者相互矛盾，“两个必然”讲社会革命，“两个决不会”主张永远放弃社会变革"},
                {"key": "C", "text": "“两个必然”揭示社会主义代替资本主义的历史总趋势；“两个决不会”阐明这一替代实现必须具备的客观成熟条件与长期性"},
                {"key": "D", "text": "只要经济落后国家在政治上夺取政权，一天之内即可跨入最高级共产主义阶段"},
            ],
            "answer": ["C"],
            "subTopic": "考点精炼 · 两个必然与两个决不会",
            "notePointIds": ["ch6-s2-p1", "ch6-s2-p2"],
            "explanation": "两者内在统一、互为补充：“两个必然”是历史必然性与大方向，“两个决不会”进一步说明过渡实现需要物质条件充分孕育（解释为什么社会主义在曲折长期中探索推进）。",
        },
        {
            "id": "curated-syn-054",
            "chapterId": "ch7",
            "chapterTitle": "第七章",
            "sectionId": "ch7-s1",
            "sectionTitle": "第一节 展望未来共产主义新社会",
            "type": "multiple",
            "stem": "马克思主义经典作家之所以区别于各种空想乌托邦，在于坚持科学的方法论原则来预见未来共产主义社会，具体原则包括（ ）。",
            "options": [
                {"key": "A", "text": "在揭示人类社会发展一般规律的基础上指明社会发展的方向"},
                {"key": "B", "text": "在剖析资本主义旧世界的过程中阐发未来新世界的特点"},
                {"key": "C", "text": "在社会主义社会发展实践中不断深化对未来共产主义社会的认识"},
                {"key": "D", "text": "立足于揭示未来社会的一般特征，而不可能对各种细枝末节作具体描绘"},
            ],
            "answer": ["A", "B", "C", "D"],
            "subTopic": "考点精炼 · 预见未来社会四大方法论原则",
            "notePointIds": ["ch7-s1-p1", "ch7-s1-p2"],
            "explanation": "记住经典作家科学展望未来社会的四大方法论原则：规律引路、剖析旧世界照亮新世界、实践中深化、抓大放小（仅揭示一般本质特征而不替后人设计具体细节）。",
        },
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
