import { BookOpen, Menu, PenLine, Shuffle } from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { FOCUS_RING } from '../lib/motion';
import { cn } from '../lib/utils';
import type {
  BankFilter,
  BankMeta,
  ChapterMeta,
  Question,
  QuestionRecord,
  SectionMeta,
  SectionNote,
} from '../types';
import { shuffleArray } from '../utils/examGenerator';
import { type DailyStats, isDueForEbbinghaus } from '../utils/storage';
import { DailyMomentumBar } from './DailyMomentumBar';
import { NotesCard } from './NotesCard';
import { PracticeView } from './PracticeView';
import { SidebarDrawer, SidebarTree } from './SidebarTree';
import { Button, SmoothTabs, type SmoothTabItem } from './bui';

export type PracticeFilterMode = 'all' | 'unanswered' | 'judge' | 'single' | 'multiple' | 'wrong';

interface StudyModuleProps {
  chapters: ChapterMeta[];
  banks: BankMeta[];
  activeBank: BankFilter;
  onChangeBank: (bank: BankFilter) => void;
  dedupeEnabled: boolean;
  onToggleDedupe: () => void;
  rawAllCount: number;
  dedupedAllCount: number;
  questions: Question[];
  allQuestions: Question[];
  notesMap: Record<string, SectionNote>;
  records: Record<string, QuestionRecord>;
  dailyStats: DailyStats;
  masteredPoints: Record<string, boolean>;
  soundEnabled: boolean;
  autoAdvance: boolean;
  onToggleAutoAdvance: () => void;
  sectionCursors: Record<string, string>;
  onUpdateSectionCursor: (sectionId: string, questionId: string) => void;
  onCycleDailyGoal: () => void;
  onToggleMasteredPoint: (pointId: string) => void;
  onCelebrate: () => void;
  selectedSectionId: string;
  onSelectSection: (sectionId: string) => void;
  onRecordAnswer: (
    questionId: string,
    isCorrect: boolean,
    durationSec: number,
    comboAfterAnswer?: number,
  ) => { removedFromWrongBook: boolean; record: QuestionRecord };
  onToggleBookmark: (questionId: string) => void;
}

export const StudyModule: React.FC<StudyModuleProps> = ({
  chapters,
  banks,
  activeBank,
  onChangeBank,
  dedupeEnabled,
  onToggleDedupe,
  rawAllCount,
  dedupedAllCount,
  questions,
  allQuestions,
  notesMap,
  records,
  dailyStats,
  masteredPoints,
  soundEnabled,
  autoAdvance,
  onToggleAutoAdvance,
  sectionCursors,
  onUpdateSectionCursor,
  onCycleDailyGoal,
  onToggleMasteredPoint,
  onCelebrate,
  selectedSectionId,
  onSelectSection,
  onRecordAnswer,
  onToggleBookmark,
}) => {
  const [viewMode, setViewMode] = useState<'notes' | 'practice'>('notes');
  const [filterMode, setFilterMode] = useState<PracticeFilterMode>('all');
  const [shuffleOrder, setShuffleOrder] = useState(false);
  const [mobileTreeOpen, setMobileTreeOpen] = useState(false);
  const [sprintQuestions, setSprintQuestions] = useState<Question[] | null>(null);
  const [highlightPointId, setHighlightPointId] = useState<string | null>(null);

  const questionsBySection = useMemo(() => {
    const map = new Map<string, Question[]>();
    for (const q of questions) {
      const list = map.get(q.sectionId);
      if (list) list.push(q);
      else map.set(q.sectionId, [q]);
    }
    return map;
  }, [questions]);

  const orderedSections = useMemo(
    () => chapters.flatMap((ch) => ch.sections.map((sec) => ({ chapter: ch, section: sec }))),
    [chapters],
  );

  const sectionLookup = useMemo(() => {
    const map = new Map<string, { chapter: ChapterMeta; section: SectionMeta; idx: number }>();
    orderedSections.forEach((item, idx) => {
      map.set(item.section.id, { ...item, idx });
    });
    return map;
  }, [orderedSections]);

  const currentInfo = sectionLookup.get(selectedSectionId) ?? { ...orderedSections[0], idx: 0 };

  const nextSectionItem =
    currentInfo.idx + 1 < orderedSections.length ? orderedSections[currentInfo.idx + 1] : null;

  const sectionQuestions = useMemo(
    () => questionsBySection.get(currentInfo.section.id) ?? [],
    [questionsBySection, currentInfo.section.id],
  );

  const counts = useMemo(() => {
    let unanswered = 0;
    let judge = 0;
    let single = 0;
    let multiple = 0;
    let wrong = 0;
    for (const q of sectionQuestions) {
      const rec = records[q.id];
      if (!rec || rec.attempts === 0) unanswered += 1;
      if (q.type === 'judge') judge += 1;
      else if (q.type === 'single') single += 1;
      else multiple += 1;
      if (rec?.inWrongBook) wrong += 1;
    }
    return { unanswered, judge, single, multiple, wrong };
  }, [sectionQuestions, records]);

  const practiceQuestions = useMemo(() => {
    let list = sectionQuestions;
    if (filterMode === 'unanswered') {
      list = sectionQuestions.filter((q) => !records[q.id] || records[q.id].attempts === 0);
    } else if (filterMode === 'judge') {
      list = sectionQuestions.filter((q) => q.type === 'judge');
    } else if (filterMode === 'single') {
      list = sectionQuestions.filter((q) => q.type === 'single');
    } else if (filterMode === 'multiple') {
      list = sectionQuestions.filter((q) => q.type === 'multiple');
    } else if (filterMode === 'wrong') {
      list = sectionQuestions.filter((q) => records[q.id]?.inWrongBook);
    }
    return shuffleOrder ? shuffleArray(list) : list;
  }, [sectionQuestions, filterMode, shuffleOrder, records]);

  // Resume cursor: only in ordered 'all' mode
  const initialQuestionId = useMemo(() => {
    if (filterMode !== 'all' || shuffleOrder || practiceQuestions.length === 0) return undefined;
    const savedId = sectionCursors[currentInfo.section.id];
    if (savedId) {
      const match = practiceQuestions.find((q) => q.id === savedId);
      if (match && (!records[match.id] || records[match.id].attempts === 0)) {
        return match.id;
      }
    }
    const firstUnattempted = practiceQuestions.find(
      (q) => !records[q.id] || records[q.id].attempts === 0,
    );
    return firstUnattempted?.id;
  }, [
    filterMode,
    shuffleOrder,
    practiceQuestions,
    sectionCursors,
    currentInfo.section.id,
    records,
  ]);

  const handleSelectSection = (secId: string) => {
    onSelectSection(secId);
    setSprintQuestions(null);
    setHighlightPointId(null);
    setViewMode('notes');
    setFilterMode('all');
    setMobileTreeOpen(false);
  };

  const handleJumpToNote = (sectionId: string, pointId?: string) => {
    if (sectionId && sectionId !== currentInfo.section.id) {
      onSelectSection(sectionId);
    }
    setSprintQuestions(null);
    setViewMode('notes');
    setHighlightPointId(pointId ?? null);
  };

  const handleQuickSprint = () => {
    const now = Date.now();
    const picked: Question[] = [];
    const seen = new Set<string>();

    const addFrom = (pool: Question[]) => {
      for (const q of pool) {
        if (picked.length >= 10) break;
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
    addFrom(
      shuffleArray(allQuestions.filter((q) => !records[q.id] || records[q.id].attempts === 0)),
    );
    addFrom(shuffleArray(allQuestions));

    setSprintQuestions(picked);
  };

  const filterChips: { id: PracticeFilterMode; label: string; count: number }[] = [
    { id: 'all', label: '全部', count: sectionQuestions.length },
    ...(counts.unanswered > 0 && counts.unanswered < sectionQuestions.length
      ? [{ id: 'unanswered' as const, label: '未做', count: counts.unanswered }]
      : []),
    ...(counts.multiple > 0
      ? [{ id: 'multiple' as const, label: '多选', count: counts.multiple }]
      : []),
    ...(counts.judge > 0 ? [{ id: 'judge' as const, label: '判断', count: counts.judge }] : []),
    ...(counts.wrong > 0 ? [{ id: 'wrong' as const, label: '错题', count: counts.wrong }] : []),
  ];

  const modeTabs: SmoothTabItem[] = useMemo(() => {
    const items: SmoothTabItem[] = [{ id: 'notes', title: '背诵要点', icon: BookOpen }];
    if (sectionQuestions.length > 0) {
      items.push({
        id: 'practice',
        title: '刷题练习',
        icon: PenLine,
        badge: sectionQuestions.length,
      });
    }
    return items;
  }, [sectionQuestions.length]);

  const activeViewMode = sectionQuestions.length === 0 ? 'notes' : viewMode;

  return (
    <div className="mx-auto max-w-6xl space-y-4 px-4 py-5 sm:px-6">
      <DailyMomentumBar
        stats={dailyStats}
        onCycleGoal={onCycleDailyGoal}
        onQuickSprint={handleQuickSprint}
      />

      {sprintQuestions ? (
        <div className="mx-auto max-w-3xl">
          <PracticeView
            title="3 分钟智能快刷（精选 10 题）"
            questions={sprintQuestions}
            records={records}
            notesMap={notesMap}
            source="practice"
            soundEnabled={soundEnabled}
            autoAdvance={autoAdvance}
            onToggleAutoAdvance={onToggleAutoAdvance}
            onJumpToNote={handleJumpToNote}
            onCelebrate={onCelebrate}
            onRecordAnswer={onRecordAnswer}
            onToggleBookmark={onToggleBookmark}
            exitLabel="返回章节学习"
            onExit={() => setSprintQuestions(null)}
          />
        </div>
      ) : (
        <>
          {/* Mobile Drawer Trigger */}
          <div className="flex items-center justify-between gap-3 lg:hidden">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setMobileTreeOpen(true)}
              className="shrink-0 gap-1.5"
            >
              <Menu aria-hidden="true" className="size-3.5" />
              <span>目录</span>
            </Button>
            <span className="min-w-0 truncate text-xs text-zinc-500 dark:text-zinc-400">
              {currentInfo.chapter.title} · {currentInfo.section.title}
            </span>
          </div>

          {/* Mobile BUI Drawer */}
          <SidebarDrawer
            open={mobileTreeOpen}
            onClose={() => setMobileTreeOpen(false)}
            chapters={chapters}
            banks={banks}
            activeBank={activeBank}
            onChangeBank={onChangeBank}
            dedupeEnabled={dedupeEnabled}
            onToggleDedupe={onToggleDedupe}
            rawAllCount={rawAllCount}
            dedupedAllCount={dedupedAllCount}
            questionsBySection={questionsBySection}
            records={records}
            selectedSectionId={currentInfo.section.id}
            onSelectSection={handleSelectSection}
          />

          <div className="grid grid-cols-1 gap-5 lg:grid-cols-[264px_minmax(0,1fr)]">
            {/* Desktop Sidebar */}
            <div className="hidden lg:sticky lg:top-20 lg:block lg:h-[calc(100vh-6.5rem)]">
              <SidebarTree
                chapters={chapters}
                banks={banks}
                activeBank={activeBank}
                onChangeBank={onChangeBank}
                dedupeEnabled={dedupeEnabled}
                onToggleDedupe={onToggleDedupe}
                rawAllCount={rawAllCount}
                dedupedAllCount={dedupedAllCount}
                questionsBySection={questionsBySection}
                records={records}
                selectedSectionId={currentInfo.section.id}
                onSelectSection={handleSelectSection}
              />
            </div>

            {/* Main Focus Area: 1 Mode at a Time */}
            <div className="min-w-0 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2.5">
                <SmoothTabs
                  items={modeTabs}
                  value={activeViewMode}
                  label="学习模式"
                  onChange={(id) => {
                    setHighlightPointId(null);
                    setViewMode(id as 'notes' | 'practice');
                  }}
                />

                {activeViewMode === 'practice' && sectionQuestions.length > 0 && (
                  <div className="flex flex-wrap items-center gap-1.5">
                    {filterChips.map((chip) => {
                      const active = filterMode === chip.id;
                      return (
                        <button
                          key={chip.id}
                          type="button"
                          aria-pressed={active}
                          onClick={() => setFilterMode(chip.id)}
                          className={cn(
                            'rounded-full px-3 py-1 text-xs font-medium tabular-nums transition-colors duration-150',
                            active
                              ? 'bg-zinc-900 text-zinc-50 dark:bg-zinc-100 dark:text-zinc-900'
                              : 'border border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
                            FOCUS_RING,
                          )}
                        >
                          {chip.label} {chip.count}
                        </button>
                      );
                    })}

                    <Button
                      variant={shuffleOrder ? 'default' : 'outline'}
                      size="pill"
                      aria-pressed={shuffleOrder}
                      onClick={() => setShuffleOrder((v) => !v)}
                      className="h-7 gap-1 px-2.5 text-xs"
                    >
                      <Shuffle aria-hidden="true" className="size-3" />
                      <span>随机</span>
                    </Button>
                  </div>
                )}
              </div>

              {activeViewMode === 'notes' ? (
                <NotesCard
                  key={currentInfo.section.id}
                  chapterTitle={currentInfo.chapter.title}
                  section={currentInfo.section}
                  note={notesMap[currentInfo.section.id]}
                  totalQuestions={sectionQuestions.length}
                  masteredPoints={masteredPoints}
                  soundEnabled={soundEnabled}
                  highlightPointId={highlightPointId}
                  onToggleMasteredPoint={onToggleMasteredPoint}
                  onStartPractice={() => {
                    setFilterMode('all');
                    setHighlightPointId(null);
                    setViewMode('practice');
                  }}
                />
              ) : (
                <PracticeView
                  title={`${currentInfo.chapter.title} · ${currentInfo.section.title}`}
                  questions={practiceQuestions}
                  records={records}
                  notesMap={notesMap}
                  source="practice"
                  wrongBookMode={filterMode === 'wrong'}
                  soundEnabled={soundEnabled}
                  autoAdvance={autoAdvance}
                  onToggleAutoAdvance={onToggleAutoAdvance}
                  initialQuestionId={initialQuestionId}
                  onIndexChange={(qid) => onUpdateSectionCursor(currentInfo.section.id, qid)}
                  onJumpToNote={handleJumpToNote}
                  onCelebrate={onCelebrate}
                  onNextSection={
                    nextSectionItem
                      ? () => handleSelectSection(nextSectionItem.section.id)
                      : undefined
                  }
                  nextSectionLabel={
                    nextSectionItem ? `下一节：${nextSectionItem.section.title}` : undefined
                  }
                  onRecordAnswer={onRecordAnswer}
                  onToggleBookmark={onToggleBookmark}
                  exitLabel="回看笔记"
                  onExit={() => setViewMode('notes')}
                />
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
