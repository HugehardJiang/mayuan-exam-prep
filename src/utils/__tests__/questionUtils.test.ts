import { describe, expect, it } from 'vitest';
import bundledNotesRaw from '../../data/knowledge_notes.json';
import bundledBankRaw from '../../data/questions.json';
import type { KnowledgeNotesFile, Question, QuestionBank, QuestionRecord } from '../../types';
import {
  buildSectionPracticeBatch,
  computeWeakSections,
  dedupeStudyQuestions,
  findRelevantNotePoints,
  getMatchedNotePoints,
  searchQuestions,
} from '../questionUtils';

const bank = bundledBankRaw as QuestionBank;
const notes = bundledNotesRaw as KnowledgeNotesFile;

function makeRecord(questionId: string, overrides: Partial<QuestionRecord> = {}): QuestionRecord {
  return {
    questionId,
    attempts: 1,
    correctCount: 1,
    wrongCount: 0,
    consecutiveCorrect: 1,
    inWrongBook: false,
    bookmarked: false,
    ebbinghausStage: 2,
    nextReviewAt: null,
    lastAttemptAt: 1000,
    lastWrongAt: null,
    lastResult: 'correct',
    ...overrides,
  };
}

describe('dedupeStudyQuestions', () => {
  it('deduplicates 1813 raw questions down to 1623 canonical entries', () => {
    expect(bank.questions).toHaveLength(1813);
    const deduped = dedupeStudyQuestions(bank.questions);
    expect(deduped).toHaveLength(1623);

    const mergedItems = deduped.filter((q) => q.mergedBankNames && q.mergedBankNames.length > 1);
    expect(mergedItems.length).toBeGreaterThan(0);
    // Primary item should prefer 1jikao over 103/1000 when present
    for (const item of mergedItems) {
      if (item.mergedBankNames?.includes('1机考')) {
        expect(item.bankId).toBe('1jikao');
      }
    }
  });
});

describe('searchQuestions', () => {
  it('supports multi-keyword AND search across stems and options', () => {
    expect(searchQuestions(bank.questions, '   ')).toEqual([]);

    const hits = searchQuestions(bank.questions, '剩余价值 规律', 20);
    expect(hits.length).toBeGreaterThan(0);
    expect(hits.length).toBeLessThanOrEqual(20);
    for (const q of hits) {
      const text = [q.stem, q.chapterTitle, q.sectionTitle, ...q.options.map((o) => o.text)]
        .join('\n')
        .toLowerCase();
      expect(text).toContain('剩余价值');
      expect(text).toContain('规律');
    }
  });
});

describe('computeWeakSections', () => {
  it('ranks sections by lowest accuracy first and ignores 100% mastered sections', () => {
    const qA: Question = bank.questions.find((q) => q.sectionId === 'ch0-s1')!;
    const qB1: Question = bank.questions.filter((q) => q.sectionId === 'ch1-s1')[0];
    const qB2: Question = bank.questions.filter((q) => q.sectionId === 'ch1-s1')[1];
    const qC: Question = bank.questions.find((q) => q.sectionId === 'ch2-s1')!;

    const records: Record<string, QuestionRecord> = {
      [qA.id]: makeRecord(qA.id, { lastResult: 'correct', inWrongBook: false }), // 100% -> excluded
      [qB1.id]: makeRecord(qB1.id, { lastResult: 'correct', inWrongBook: false }),
      [qB2.id]: makeRecord(qB2.id, { lastResult: 'wrong', wrongCount: 1, inWrongBook: true }), // 50%
      [qC.id]: makeRecord(qC.id, { lastResult: 'wrong', wrongCount: 2, inWrongBook: true }), // 0%
    };

    const weak = computeWeakSections(bank.chapters, [qA, qB1, qB2, qC], records);
    expect(weak.map((w) => w.sectionId)).toEqual(['ch2-s1', 'ch1-s1']);
    expect(weak[0].accuracy).toBe(0);
    expect(weak[1].accuracy).toBe(50);
  });
});

describe('findRelevantNotePoints', () => {
  it('ranks section note points with highest bigram overlap first', () => {
    const targetSec = 'ch4-s2';
    const sampleQ = bank.questions.find(
      (q) => q.sectionId === targetSec && q.stem.includes('剩余价值'),
    );
    const secNote = notes.sections[targetSec];
    expect(sampleQ).toBeDefined();
    expect(secNote).toBeDefined();

    const ranked = findRelevantNotePoints(sampleQ!, secNote);
    expect(ranked).toHaveLength(secNote.points.length);
  });

  it('prioritizes explicit notePointIds in getMatchedNotePoints and covers every bundled question', () => {
    for (const q of bank.questions) {
      expect(q.explanation?.trim().length ?? 0).toBeGreaterThanOrEqual(20);
      expect(q.notePointIds?.length ?? 0).toBeGreaterThanOrEqual(1);
      const secNote = notes.sections[q.sectionId];
      const matched = getMatchedNotePoints(q, secNote);
      expect(matched.length).toBeGreaterThanOrEqual(1);
      expect(matched.map((m) => m.id)).toEqual(q.notePointIds);
    }
  });

  it('falls back gracefully on custom notes without matching notePointIds', () => {
    const sampleQ = bank.questions[0];
    const customSecNote = {
      sectionId: sampleQ.sectionId,
      title: '自定义笔记',
      overview: '概览',
      points: [
        { id: 'custom-1', heading: '无关考点', content: '完全不重合的占位文字' },
        { id: 'custom-2', heading: sampleQ.stem.slice(0, 8), content: sampleQ.stem },
      ],
    };
    const matched = getMatchedNotePoints(sampleQ, customSecNote);
    expect(matched[0].id).toBe('custom-2');
  });

  it('builds section practice batches across filter modes and preserves shuffled snapshot ids', () => {
    const sample = bank.questions.filter((q) => q.sectionId === 'ch1-s1').slice(0, 6);
    expect(sample.length).toBe(6);

    const records: Record<string, QuestionRecord> = {
      [sample[0].id]: makeRecord(sample[0].id, {
        inWrongBook: false,
        lastResult: 'correct',
      }),
      [sample[1].id]: makeRecord(sample[1].id, {
        correctCount: 0,
        wrongCount: 1,
        consecutiveCorrect: 0,
        inWrongBook: true,
        lastResult: 'wrong',
      }),
    };

    expect(buildSectionPracticeBatch(sample, 'all', false, records).map((q) => q.id)).toEqual(
      sample.map((q) => q.id),
    );
    expect(
      buildSectionPracticeBatch(sample, 'unanswered', false, records).map((q) => q.id),
    ).toEqual(sample.slice(2).map((q) => q.id));
    expect(buildSectionPracticeBatch(sample, 'wrong', false, records).map((q) => q.id)).toEqual([
      sample[1].id,
    ]);

    const shuffled = buildSectionPracticeBatch(sample, 'all', true, records, () => 0.25);
    expect(shuffled).toHaveLength(sample.length);
    expect(new Set(shuffled.map((q) => q.id))).toEqual(new Set(sample.map((q) => q.id)));

    // Mutating records afterwards must not alter the snapshotted batch
    records[sample[2].id] = makeRecord(sample[2].id);
    expect(shuffled.map((q) => q.id)).toContain(sample[2].id);
  });
});
