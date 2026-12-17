import { BookOpen, Menu, Minimize2, PenLine, Shuffle } from 'lucide-react';
import React, { useMemo, useState } from 'react';
import { FOCUS_RING } from '../lib/motion';
import { cn } from '../lib/utils';
import type {
  BankFilter,
  BankMeta,
  ChapterMeta,
  Question,
  QuestionRecord,
  QuestionTelemetryStat,
  SectionMeta,
  SectionNote,
  TelemetryAnswerMeta,
} from '../types';
import {
  type SectionPracticeFilterMode,
  buildQuickSprintQuestions,
  buildSectionPracticeBatch,
} from '../utils/questionUtils';
import { type DailyStats } from '../utils/storage';
import { DailyMomentumBar } from './DailyMomentumBar';
import { NotesCard } from './NotesCard';
import { PracticeView } from './PracticeView';
import { SidebarDrawer, SidebarTree } from './SidebarTree';
import { Button, SmoothTabs, type SmoothTabItem } from './bui';

export type PracticeFilterMode = SectionPracticeFilterMode;

interface PracticeBatchSnapshot {
  sourceQuestions: readonly Question[];
  filterMode: PracticeFilterMode;
  shuffleOrder: boolean;
  questions: Question[];
  initialQuestionId?: string;
}

function computeInitialQuestionId(
  batch: readonly Question[],
  filterMode: PracticeFilterMode,
  shuffleOrder: boolean,
  savedCursorId: string | undefined,
  records: Record<string, QuestionRecord>,
  preferInstant?: boolean,
): string | undefined {
  if (preferInstant && batch.length > 0) {
    return (batch.find((q) => q.type !== 'multiple') ?? batch[0])?.id;
  }
  if (filterMode !== 'all' || shuffleOrder || batch.length === 0) return undefined;
  if (savedCursorId) {
    const match = batch.find((q) => q.id === savedCursorId);
    if (match && (!records[match.id] || records[match.id].attempts === 0)) {
      return match.id;
    }
  }
  const firstUnattempted = batch.find((q) => !records[q.id] || records[q.id].attempts === 0);
  return firstUnattempted?.id;
}

function createBatchSnapshot(
  sourceQuestions: readonly Question[],
  filterMode: PracticeFilterMode,
  shuffleOrder: boolean,
  savedCursorId: string | undefined,
  records: Record<string, QuestionRecord>,
  preferInstant?: boolean,
): PracticeBatchSnapshot {
  const batch = buildSectionPracticeBatch(sourceQuestions, filterMode, shuffleOrder, records);
  return {
    sourceQuestions,
    filterMode,
    shuffleOrder,
    questions: batch,
    initialQuestionId: computeInitialQuestionId(
      batch,
      filterMode,
      shuffleOrder,
      savedCursorId,
      records,
      preferInstant,
    ),
  };
}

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
  telemetryMap?: Record<string, QuestionTelemetryStat>;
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
  viewMode: 'notes' | 'practice';
  onChangeViewMode: (mode: 'notes' | 'practice') => void;
  highlightPointId: string | null;
  onHighlightPoint: (pointId: string | null) => void;
  onSprintActiveChange?: (active: boolean) => void;
  zenMode?: boolean;
  onExitZenMode?: () => void;
  tourActive?: boolean;
  tourResetNonce?: number;
  onTourClozeModeChange?: (enabled: boolean) => void;
  onTourClozeRevealed?: () => void;
  onRecordAnswer: (
    questionId: string,
    isCorrect: boolean,
    durationSec: number,
    comboAfterAnswer?: number,
  ) => { removedFromWrongBook: boolean; record: QuestionRecord };
  onTelemetryAnswer?: (meta: TelemetryAnswerMeta) => void;
  onToggleBookmark: (questionId: string) => void;
}

export const StudyModule: React.FC<StudyModuleProps> = React.memo(
  ({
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
    telemetryMap,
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
    viewMode,
    onChangeViewMode,
    highlightPointId,
    onHighlightPoint,
    onSprintActiveChange,
    zenMode = false,
    onExitZenMode,
    tourActive = false,
    tourResetNonce = 0,
    onTourClozeModeChange,
    onTourClozeRevealed,
    onRecordAnswer,
    onTelemetryAnswer,
    onToggleBookmark,
  }) => {
    const [filterMode, setFilterMode] = useState<PracticeFilterMode>('all');
    const [shuffleOrder, setShuffleOrder] = useState(false);
    const [mobileTreeOpen, setMobileTreeOpen] = useState(false);
    const [sprintQuestions, setSprintQuestions] = useState<Question[] | null>(null);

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

    const [practiceBatch, setPracticeBatch] = useState<PracticeBatchSnapshot>(() =>
      createBatchSnapshot(
        sectionQuestions,
        'all',
        false,
        sectionCursors[currentInfo.section.id],
        records,
      ),
    );

    if (practiceBatch.sourceQuestions !== sectionQuestions) {
      setPracticeBatch(
        createBatchSnapshot(
          sectionQuestions,
          filterMode,
          shuffleOrder,
          sectionCursors[currentInfo.section.id],
          records,
        ),
      );
    }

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

    const practiceQuestions = practiceBatch.questions;
    const initialQuestionId = practiceBatch.initialQuestionId;

    const refreshPracticeBatch = (
      nextFilter: PracticeFilterMode = filterMode,
      nextShuffle: boolean = shuffleOrder,
      preferInstant = false,
    ) => {
      setPracticeBatch(
        createBatchSnapshot(
          sectionQuestions,
          nextFilter,
          nextShuffle,
          sectionCursors[currentInfo.section.id],
          records,
          preferInstant,
        ),
      );
    };

    const handleSelectSection = (secId: string) => {
      onSelectSection(secId);
      setSprintQuestions(null);
      onSprintActiveChange?.(false);
      onHighlightPoint(null);
      onChangeViewMode('notes');
      setFilterMode('all');
      setMobileTreeOpen(false);
      const nextSource = questionsBySection.get(secId) ?? [];
      setPracticeBatch(
        createBatchSnapshot(nextSource, 'all', shuffleOrder, sectionCursors[secId], records),
      );
    };

    const handleChangeFilterMode = (nextMode: PracticeFilterMode) => {
      setFilterMode(nextMode);
      refreshPracticeBatch(nextMode, shuffleOrder);
    };

    const handleToggleShuffle = () => {
      const nextShuffle = !shuffleOrder;
      setShuffleOrder(nextShuffle);
      refreshPracticeBatch(filterMode, nextShuffle);
    };

    const handleJumpToNote = (sectionId: string, pointId?: string) => {
      if (sectionId && sectionId !== currentInfo.section.id) {
        onSelectSection(sectionId);
      }
      setSprintQuestions(null);
      onSprintActiveChange?.(false);
      onChangeViewMode('notes');
      onHighlightPoint(pointId ?? null);
    };

    const handleQuickSprint = () => {
      setSprintQuestions(buildQuickSprintQuestions(allQuestions, records));
      onSprintActiveChange?.(true);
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
      <div className="mx-auto max-w-[1380px] space-y-4 px-2.5 py-4 sm:px-6 sm:py-5">
        {!zenMode && (
          <DailyMomentumBar
            stats={dailyStats}
            onCycleGoal={onCycleDailyGoal}
            onQuickSprint={handleQuickSprint}
          />
        )}

        {sprintQuestions ? (
          <div className="mx-auto max-w-3xl">
            <PracticeView
              title="3 分钟智能快刷（精选 10 题）"
              questions={sprintQuestions}
              records={records}
              notesMap={notesMap}
              telemetryMap={telemetryMap}
              source="practice"
              soundEnabled={soundEnabled}
              autoAdvance={autoAdvance}
              onToggleAutoAdvance={onToggleAutoAdvance}
              onJumpToNote={handleJumpToNote}
              onCelebrate={onCelebrate}
              onRecordAnswer={onRecordAnswer}
              onTelemetryAnswer={onTelemetryAnswer}
              onToggleBookmark={onToggleBookmark}
              exitLabel="返回章节学习"
              onExit={() => {
                setSprintQuestions(null);
                onSprintActiveChange?.(false);
              }}
            />
          </div>
        ) : (
          <>
            {zenMode && (
              <div className="mx-auto flex max-w-3xl items-center justify-between gap-3 rounded-full border border-black/[0.1] bg-zinc-50/90 px-3.5 py-1.5 text-xs dark:border-white/[0.12] dark:bg-zinc-900/70">
                <span className="flex min-w-0 items-center gap-2 text-zinc-600 dark:text-zinc-300">
                  <span
                    aria-hidden="true"
                    className="size-1.5 shrink-0 rounded-full bg-[#5b7a4a] dark:bg-[#7fa36b]"
                  />
                  <span className="truncate font-medium">
                    专注模式 · {currentInfo.chapter.title} · {currentInfo.section.title}
                  </span>
                </span>
                {onExitZenMode && (
                  <button
                    type="button"
                    onClick={onExitZenMode}
                    className={cn(
                      'inline-flex shrink-0 items-center gap-1 rounded-full border border-zinc-200 bg-white px-2.5 py-0.5 text-[11px] font-medium text-zinc-700 transition-colors hover:border-zinc-300 hover:text-zinc-950 dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-300 dark:hover:border-zinc-600 dark:hover:text-white',
                      FOCUS_RING,
                    )}
                  >
                    <Minimize2 aria-hidden="true" className="size-3" />
                    <span>退出专注</span>
                  </button>
                )}
              </div>
            )}

            {/* Mobile Drawer Trigger */}
            {!zenMode && (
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
            )}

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

            <div
              className={
                zenMode
                  ? 'mx-auto max-w-3xl'
                  : 'grid grid-cols-1 gap-5 lg:grid-cols-[264px_minmax(0,1fr)] min-[1380px]:grid-cols-[272px_minmax(0,1fr)]'
              }
            >
              {/* Desktop Sidebar */}
              {!zenMode && (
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
              )}

              {/* Main Focus Area: 1 Mode at a Time */}
              <div className="min-w-0 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2.5">
                  <SmoothTabs
                    items={modeTabs}
                    value={activeViewMode}
                    label="学习模式"
                    onChange={(id) => {
                      const nextView = id as 'notes' | 'practice';
                      onHighlightPoint(null);
                      if (nextView === 'practice' && activeViewMode !== 'practice') {
                        refreshPracticeBatch(filterMode, shuffleOrder);
                      }
                      onChangeViewMode(nextView);
                    }}
                  />

                  {activeViewMode === 'practice' && sectionQuestions.length > 0 && (
                    <div className="no-scrollbar flex w-full flex-nowrap items-center gap-1.5 overflow-x-auto pb-0.5 sm:w-auto sm:flex-wrap sm:overflow-visible sm:pb-0">
                      {filterChips.map((chip) => {
                        const active = filterMode === chip.id;
                        return (
                          <button
                            key={chip.id}
                            type="button"
                            aria-pressed={active}
                            onClick={() => handleChangeFilterMode(chip.id)}
                            className={cn(
                              'shrink-0 rounded-full px-3 py-1 text-xs font-medium tabular-nums transition-colors duration-150',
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
                        onClick={handleToggleShuffle}
                        className="h-7 shrink-0 gap-1 px-2.5 text-xs"
                      >
                        <Shuffle aria-hidden="true" className="size-3" />
                        <span>随机</span>
                      </Button>
                    </div>
                  )}
                </div>

                {activeViewMode === 'notes' ? (
                  <NotesCard
                    key={`${currentInfo.section.id}-${tourResetNonce}`}
                    chapterTitle={currentInfo.chapter.title}
                    section={currentInfo.section}
                    note={notesMap[currentInfo.section.id]}
                    totalQuestions={sectionQuestions.length}
                    masteredPoints={masteredPoints}
                    soundEnabled={soundEnabled}
                    highlightPointId={highlightPointId}
                    onToggleMasteredPoint={onToggleMasteredPoint}
                    onClozeModeChange={onTourClozeModeChange}
                    onClozeRevealed={onTourClozeRevealed}
                    onStartPractice={() => {
                      setFilterMode('all');
                      refreshPracticeBatch('all', tourActive ? false : shuffleOrder, tourActive);
                      onHighlightPoint(null);
                      onChangeViewMode('practice');
                    }}
                  />
                ) : (
                  <PracticeView
                    key={`study-practice-${tourResetNonce}`}
                    title={`${currentInfo.chapter.title} · ${currentInfo.section.title}`}
                    questions={practiceQuestions}
                    records={records}
                    notesMap={notesMap}
                    telemetryMap={telemetryMap}
                    source="practice"
                    wrongBookMode={filterMode === 'wrong'}
                    soundEnabled={soundEnabled}
                    autoAdvance={autoAdvance && !tourActive}
                    onToggleAutoAdvance={onToggleAutoAdvance}
                    initialQuestionId={initialQuestionId}
                    onIndexChange={(qid) => {
                      if (!tourActive) onUpdateSectionCursor(currentInfo.section.id, qid);
                    }}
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
                    onTelemetryAnswer={onTelemetryAnswer}
                    onToggleBookmark={onToggleBookmark}
                    exitLabel="回看笔记"
                    onExit={() => onChangeViewMode('notes')}
                  />
                )}
              </div>
            </div>
          </>
        )}
      </div>
    );
  },
);
