#!/usr/bin/env python3
"""Generate the public curated high-efficiency question bank (`curated_bank.json`)
aligned with the comprehensive study outline, plus its text-free telemetry catalog.

Reads:
  - src/data/questions.json
  - src/data/knowledge_notes.json
  - Local reference zip (全面版.pdf only as an alignment/weight rubric; NO private
    text, gray commentary, or passcodes are emitted into public outputs).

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

import pack_vault as pv  # noqa: E402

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
    """Build 28 high-density cross-point & anti-confusion synthesis questions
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
    parser = argparse.ArgumentParser(description="Build public curated_bank.json aligned to 全面版 rubric")
    parser.add_argument(
        "--zip",
        default=r"C:\Users\Hugehard\Downloads\马原期末资料.zip",
        help="Local study materials zip containing 全面版.pdf for topic-alignment rubric",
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

    zip_path = Path(args.zip)
    if zip_path.is_file():
        docs = pv.load_pdfs_from_zip(zip_path)
        try:
            comp = pv.parse_comprehensive(docs["全面版.pdf"])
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

    # Score every canonical question against its corresponding 全面版 section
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

        # Exclude off-outline questions (especially in ch6/ch7 or non-全面版 trivia)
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

    # Determine per-section budget proportional to 全面版 weight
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
            "description": "严格对齐精讲考点范围，按核心知识块智能去重合并，并融合高频跨考点综合辨析题。",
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
