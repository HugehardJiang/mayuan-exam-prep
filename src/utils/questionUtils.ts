import type { ChapterMeta, NotePoint, Question, QuestionRecord, SectionNote } from '../types';
import { normalizeStemForDedup, shuffleArray } from './examGenerator';
import { isDueForEbbinghaus } from './storage';

const BANK_PRIORITY: Record<string, number> = {
  '1jikao': 0,
  '103': 1,
  '1000': 2,
};

function shortBankName(bankName: string): string {
  return bankName.split('·')[0] || bankName;
}

/**
 * Deduplicate questions across all 3 banks by normalized stem + type,
 * prioritizing 1jikao > 103 > 1000 while recording merged source names
 * and preserving canonical chapter/section order.
 */
export function dedupeStudyQuestions(questions: readonly Question[]): Question[] {
  const byOrder = [...questions].sort(
    (a, b) => (BANK_PRIORITY[a.bankId] ?? 9) - (BANK_PRIORITY[b.bankId] ?? 9),
  );

  const chosenByKey = new Map<string, { primary: Question; banks: string[] }>();

  for (const q of byOrder) {
    const key = `${q.type}:${normalizeStemForDedup(q.stem)}`;
    const shortName = shortBankName(q.bankName);
    const existing = chosenByKey.get(key);
    if (!existing) {
      chosenByKey.set(key, { primary: q, banks: [shortName] });
    } else if (!existing.banks.includes(shortName)) {
      existing.banks.push(shortName);
    }
  }

  // Re-emit in original order of the selected primary items
  const primarySet = new Map<string, Question>();
  for (const entry of chosenByKey.values()) {
    const item =
      entry.banks.length > 1 ? { ...entry.primary, mergedBankNames: entry.banks } : entry.primary;
    primarySet.set(entry.primary.id, item);
  }

  const result: Question[] = [];
  for (const q of questions) {
    const mapped = primarySet.get(q.id);
    if (mapped) result.push(mapped);
  }
  return result;
}

const searchHaystackCache = new WeakMap<readonly Question[], string[]>();

function getSearchHaystacks(questions: readonly Question[]): string[] {
  let haystacks = searchHaystackCache.get(questions);
  if (!haystacks) {
    haystacks = questions.map((q) =>
      [q.stem, q.chapterTitle, q.sectionTitle, q.subTopic ?? '', ...q.options.map((o) => o.text)]
        .join('\n')
        .toLowerCase(),
    );
    searchHaystackCache.set(questions, haystacks);
  }
  return haystacks;
}

/**
 * Multi-term case-insensitive search across stem, options, chapter, section, subTopic.
 */
export function searchQuestions(
  questions: readonly Question[],
  keyword: string,
  limit = 60,
): Question[] {
  const terms = keyword.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (terms.length === 0) return [];

  const haystacks = getSearchHaystacks(questions);
  const matches: Question[] = [];
  for (let i = 0; i < questions.length; i++) {
    const haystack = haystacks[i];
    if (terms.every((t) => haystack.includes(t))) {
      matches.push(questions[i]);
      if (matches.length >= limit) break;
    }
  }
  return matches;
}

export interface WeakSectionStat {
  sectionId: string;
  chapterTitle: string;
  sectionTitle: string;
  attempted: number;
  correct: number;
  accuracy: number;
  wrongCount: number;
}

export function computeWeakSections(
  chapters: readonly ChapterMeta[],
  questions: readonly Question[],
  records: Record<string, QuestionRecord>,
): WeakSectionStat[] {
  const bySec = new Map<string, { attempted: number; correct: number; wrongCount: number }>();

  for (const q of questions) {
    const rec = records[q.id];
    if (!rec || rec.attempts === 0) continue;
    let bucket = bySec.get(q.sectionId);
    if (!bucket) {
      bucket = { attempted: 0, correct: 0, wrongCount: 0 };
      bySec.set(q.sectionId, bucket);
    }
    bucket.attempted += 1;
    if (rec.lastResult === 'correct') bucket.correct += 1;
    if (rec.inWrongBook) bucket.wrongCount += 1;
  }

  const stats: WeakSectionStat[] = [];
  for (const ch of chapters) {
    for (const sec of ch.sections) {
      const b = bySec.get(sec.id);
      if (!b || b.attempted === 0) continue;
      const accuracy = Math.round((b.correct / b.attempted) * 100);
      if (accuracy < 100 || b.wrongCount > 0) {
        stats.push({
          sectionId: sec.id,
          chapterTitle: ch.title,
          sectionTitle: sec.title,
          attempted: b.attempted,
          correct: b.correct,
          accuracy,
          wrongCount: b.wrongCount,
        });
      }
    }
  }

  stats.sort((a, b) => {
    if (a.accuracy !== b.accuracy) return a.accuracy - b.accuracy;
    return b.wrongCount - a.wrongCount;
  });

  return stats;
}

function extractBigrams(text: string): Set<string> {
  const cleaned = text.replace(/[\s（）()，。,.、：:？?！!“”"'{}《》—-]/g, '');
  const grams = new Set<string>();
  for (let i = 0; i < cleaned.length - 1; i++) {
    grams.add(cleaned.slice(i, i + 2));
  }
  return grams;
}

/**
 * Rank a section's NotePoints by CJK bigram overlap with question stem + options.
 */
export function findRelevantNotePoints(
  question: Question,
  sectionNote: SectionNote | undefined,
): NotePoint[] {
  if (!sectionNote || sectionNote.points.length === 0) return [];
  const qText = `${question.stem} ${question.options.map((o) => o.text).join(' ')}`;
  const qGrams = extractBigrams(qText);

  const scored = sectionNote.points.map((pt, idx) => {
    const ptGrams = extractBigrams(`${pt.heading} ${pt.content}`);
    let overlap = 0;
    for (const g of ptGrams) {
      if (qGrams.has(g)) overlap += 1;
    }
    return { pt, idx, overlap };
  });

  scored.sort((a, b) => {
    if (b.overlap !== a.overlap) return b.overlap - a.overlap;
    return a.idx - b.idx;
  });

  return scored.map((s) => s.pt);
}

/**
 * Pick up to `limit` questions for a 3-minute smart sprint, prioritizing
 * Ebbinghaus-due items, wrong-book items, unattempted 1jikao items, and other unattempted items.
 */
export function buildQuickSprintQuestions(
  allQuestions: readonly Question[],
  records: Record<string, QuestionRecord>,
  now = Date.now(),
  limit = 10,
): Question[] {
  const picked: Question[] = [];
  const seen = new Set<string>();

  const addFrom = (pool: Question[]) => {
    for (const q of pool) {
      if (picked.length >= limit) break;
      if (seen.has(q.id)) continue;
      seen.add(q.id);
      picked.push(q);
    }
  };

  addFrom(shuffleArray(allQuestions.filter((q) => isDueForEbbinghaus(records[q.id], now))));
  addFrom(shuffleArray(allQuestions.filter((q) => records[q.id]?.inWrongBook)));
  addFrom(
    shuffleArray(
      allQuestions.filter(
        (q) => q.bankId === '1jikao' && (!records[q.id] || records[q.id].attempts === 0),
      ),
    ),
  );
  addFrom(shuffleArray(allQuestions.filter((q) => !records[q.id] || records[q.id].attempts === 0)));
  addFrom(shuffleArray(allQuestions));

  return picked;
}
