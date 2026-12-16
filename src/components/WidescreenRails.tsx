import {
  AlertTriangle,
  ArrowUp,
  Check,
  Clock,
  Compass,
  Copy,
  Keyboard,
  Maximize2,
  Minimize2,
  PanelRightClose,
  PanelRightOpen,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
  StickyNote,
  Timer,
  Trash2,
  Type,
  X,
  Zap,
  type LucideIcon,
} from 'lucide-react';
import { AnimatePresence, motion } from 'motion/react';
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { EASE_OUT, FOCUS_RING, prefersReducedMotion } from '../lib/motion';
import { cn } from '../lib/utils';
import type { ActiveTab, ChapterMeta, Question, QuestionRecord, SectionNote } from '../types';
import { playMilestoneSound, playSoftClick } from '../utils/sound';
import {
  type FontScale,
  STORAGE_KEYS,
  loadScratchpad,
  loadSideIslandOpen,
  saveScratchpad,
  saveSideIslandOpen,
} from '../utils/storage';
import { BuugooLogo, RollingNumber } from './bui';

export type StudySubMode = 'notes' | 'practice' | 'sprint';

export interface SessionStats {
  answered: number;
  correct: number;
  streak: number;
}

export interface WidescreenRailsProps {
  activeTab: ActiveTab;
  isSearchDrill: boolean;
  studySubMode: StudySubMode;
  soundEnabled: boolean;
  zenMode: boolean;
  fontScale: FontScale;
  sessionStats: SessionStats;
  chapters: ChapterMeta[];
  questions: Question[];
  records: Record<string, QuestionRecord>;
  masteredQuestionsCount: number;
  totalQuestionsCount: number;
  wrongBookCount: number;
  dueReviewCount: number;
  redListCount: number;
  bookmarkCount: number;
  currentNote: SectionNote | undefined;
  masteredPoints: Record<string, boolean>;
  onToggleZenMode: () => void;
  onCycleFontScale: () => void;
  onQuickSprint: () => void;
  onJumpToWeakSection: (sectionId: string) => void;
  onSelectNotePoint: (pointId: string) => void;
  onNotify: (msg: string) => void;
}

const FONT_SCALE_LABELS: Record<FontScale, { short: string; label: string }> = {
  normal: { short: 'A', label: '标准 (A)' },
  large: { short: 'A+', label: '偏大 (A+)' },
  xlarge: { short: 'A++', label: '大号 (A++)' },
};

const POMODORO_PRESETS: { minutes: 25 | 15 | 5; label: string }[] = [
  { minutes: 25, label: '25 分钟专注' },
  { minutes: 15, label: '15 分钟速刷' },
  { minutes: 5, label: '5 分钟休息' },
];

const SHORTCUT_ITEMS: { keys: string; desc: string }[] = [
  { keys: '1–5', desc: '选择答案' },
  { keys: 'Enter', desc: '提交 / 下一题' },
  { keys: '← / →', desc: '切换题目' },
  { keys: 'S', desc: '收藏本题' },
  { keys: '⌘K', desc: '全局搜题' },
];

function formatMmSs(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const mm = String(Math.floor(safe / 60)).padStart(2, '0');
  const ss = String(safe % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

interface DockButtonProps {
  icon: LucideIcon;
  label: string;
  active?: boolean;
  isMode?: boolean;
  pressed?: boolean;
  badgeDot?: boolean;
  cornerTag?: string;
  expanded?: boolean;
  onClick: () => void;
}

const DockButton: React.FC<DockButtonProps> = ({
  icon: Icon,
  label,
  active = false,
  isMode = false,
  pressed,
  badgeDot = false,
  cornerTag,
  expanded,
  onClick,
}) => {
  const [tipOpen, setTipOpen] = useState(false);

  return (
    <div className="relative flex size-9 shrink-0 items-center justify-center">
      <AnimatePresence initial={false}>
        {active && (
          <motion.span
            aria-hidden="true"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.9 }}
            transition={{ duration: 0.16, ease: EASE_OUT }}
            className="absolute inset-0 rounded-[10px] bg-zinc-900 dark:bg-zinc-100"
          />
        )}
      </AnimatePresence>

      <button
        type="button"
        aria-label={label}
        aria-pressed={pressed ?? (isMode ? active : undefined)}
        aria-expanded={expanded}
        title={label}
        onClick={onClick}
        onPointerEnter={() => setTipOpen(true)}
        onPointerLeave={() => setTipOpen(false)}
        onFocus={(e) => {
          if (e.currentTarget.matches(':focus-visible')) {
            setTipOpen(true);
          }
        }}
        onBlur={() => setTipOpen(false)}
        className={cn(
          'relative flex size-9 items-center justify-center rounded-[10px] transition-colors duration-150 ease-out',
          active
            ? 'text-white dark:text-zinc-900'
            : 'text-zinc-500 hover:bg-zinc-100 hover:text-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900 dark:hover:text-zinc-50',
          FOCUS_RING,
        )}
      >
        <Icon aria-hidden="true" className="size-[17px]" strokeWidth={1.75} />
        {badgeDot && (
          <span
            aria-hidden="true"
            className={cn(
              'absolute top-1.5 right-1.5 size-1.5 rounded-full',
              active ? 'bg-[#7fa36b] dark:bg-[#5b7a4a]' : 'bg-[#5b7a4a] dark:bg-[#7fa36b]',
            )}
          />
        )}
        {cornerTag && (
          <span
            aria-hidden="true"
            className={cn(
              'bui-mono absolute -right-0.5 -bottom-0.5 rounded px-1 text-[9px] leading-3 font-semibold',
              active
                ? 'bg-white text-zinc-950 dark:bg-zinc-900 dark:text-white'
                : 'bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-950',
            )}
          >
            {cornerTag}
          </span>
        )}
      </button>

      <AnimatePresence>
        {tipOpen && (
          <motion.span
            role="tooltip"
            initial={{ opacity: 0, x: -4 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -4 }}
            transition={{ duration: 0.14, ease: EASE_OUT }}
            className="pointer-events-none absolute top-1/2 left-full z-30 ml-2.5 flex -translate-y-1/2 items-center gap-1.5 rounded-lg border border-zinc-200 bg-zinc-950 px-2.5 py-1 text-[11px] font-medium whitespace-nowrap text-white shadow-md dark:border-zinc-700 dark:bg-zinc-100 dark:text-zinc-950"
          >
            <span>{label}</span>
          </motion.span>
        )}
      </AnimatePresence>
    </div>
  );
};

interface WeakSectionItem {
  sectionId: string;
  title: string;
  accuracyPct: number;
  wrongSum: number;
  inWrongCount: number;
  attempted: number;
  total: number;
}

export const WidescreenRails: React.FC<WidescreenRailsProps> = ({
  activeTab,
  isSearchDrill,
  studySubMode,
  soundEnabled,
  zenMode,
  fontScale,
  sessionStats,
  chapters,
  questions,
  records,
  masteredQuestionsCount,
  totalQuestionsCount,
  wrongBookCount,
  dueReviewCount,
  redListCount,
  bookmarkCount,
  currentNote,
  masteredPoints,
  onToggleZenMode,
  onCycleFontScale,
  onQuickSprint,
  onJumpToWeakSection,
  onSelectNotePoint,
  onNotify,
}) => {
  const [islandOpen, setIslandOpen] = useState<boolean>(() => loadSideIslandOpen());
  const [showScrollTop, setShowScrollTop] = useState<boolean>(
    () => typeof window !== 'undefined' && window.scrollY > 240,
  );
  const [observedPointId, setObservedPointId] = useState<string | null>(null);

  // Left Dock: Pomodoro state
  const [pomoOpen, setPomoOpen] = useState(false);
  const [pomoPresetMin, setPomoPresetMin] = useState<25 | 15 | 5>(25);
  const [pomoSecondsLeft, setPomoSecondsLeft] = useState(25 * 60);
  const [pomoRunning, setPomoRunning] = useState(false);

  // Left Dock: Scratchpad state
  const [scratchpadOpen, setScratchpadOpen] = useState(false);
  const [scratchpadText, setScratchpadText] = useState<string>(() => loadScratchpad());
  const [copiedPad, setCopiedPad] = useState(false);

  const leftDockRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    const onScroll = () => setShowScrollTop(window.scrollY > 240);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEYS.SIDE_ISLAND) {
        setIslandOpen(loadSideIslandOpen());
      } else if (e.key === STORAGE_KEYS.SCRATCHPAD) {
        setScratchpadText(loadScratchpad());
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  // Pomodoro tick loop
  useEffect(() => {
    if (!pomoRunning) return;
    const id = window.setInterval(() => {
      setPomoSecondsLeft((prev) => {
        if (prev <= 1) {
          window.clearInterval(id);
          setPomoRunning(false);
          playMilestoneSound(soundEnabled);
          onNotify(
            pomoPresetMin === 5
              ? '休息时间结束，继续高效备考'
              : `已完成 ${pomoPresetMin} 分钟番茄专注，休息一下吧`,
          );
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [pomoRunning, pomoPresetMin, soundEnabled, onNotify]);

  // Dismiss open left-dock popovers on outside click or Escape
  useEffect(() => {
    if (!pomoOpen && !scratchpadOpen) return;

    const onPointerDown = (e: PointerEvent) => {
      if (leftDockRef.current && !leftDockRef.current.contains(e.target as Node)) {
        setPomoOpen(false);
        setScratchpadOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setPomoOpen(false);
        setScratchpadOpen(false);
      }
    };

    document.addEventListener('pointerdown', onPointerDown);
    window.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      window.removeEventListener('keydown', onKeyDown);
    };
  }, [pomoOpen, scratchpadOpen]);

  const showNotesIndex =
    !isSearchDrill &&
    activeTab === 'study' &&
    studySubMode === 'notes' &&
    Boolean(currentNote && currentNote.points.length > 0);

  // Scroll spy for notes points
  useEffect(() => {
    if (!showNotesIndex || !currentNote || currentNote.points.length === 0) return;

    const elements = currentNote.points
      .map((pt) => ({ id: pt.id, el: document.getElementById(`note-point-${pt.id}`) }))
      .filter((item): item is { id: string; el: HTMLElement } => item.el !== null);

    if (elements.length === 0) return;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible.length > 0) {
          const targetId = visible[0].target.id.replace(/^note-point-/, '');
          setObservedPointId(targetId);
        }
      },
      { rootMargin: '-88px 0px -55% 0px', threshold: 0.1 },
    );

    for (const item of elements) {
      observer.observe(item.el);
    }

    return () => observer.disconnect();
  }, [showNotesIndex, currentNote]);

  const activeNotePointId = useMemo(() => {
    if (!currentNote || currentNote.points.length === 0) return null;
    if (observedPointId && currentNote.points.some((pt) => pt.id === observedPointId)) {
      return observedPointId;
    }
    return currentNote.points[0].id;
  }, [currentNote, observedPointId]);

  const toggleIsland = useCallback(() => {
    setIslandOpen((prev) => {
      const next = !prev;
      saveSideIslandOpen(next);
      return next;
    });
  }, []);

  const scrollToTop = useCallback(() => {
    window.scrollTo({
      top: 0,
      behavior: prefersReducedMotion() ? 'auto' : 'smooth',
    });
  }, []);

  const handleSelectPomoPreset = useCallback(
    (minutes: 25 | 15 | 5) => {
      playSoftClick(soundEnabled);
      setPomoRunning(false);
      setPomoPresetMin(minutes);
      setPomoSecondsLeft(minutes * 60);
    },
    [soundEnabled],
  );

  const handleTogglePomoRun = useCallback(() => {
    playSoftClick(soundEnabled);
    if (pomoRunning) {
      setPomoRunning(false);
      return;
    }
    if (pomoSecondsLeft <= 0) {
      setPomoSecondsLeft(pomoPresetMin * 60);
    }
    setPomoRunning(true);
  }, [pomoRunning, pomoSecondsLeft, pomoPresetMin, soundEnabled]);

  const handleResetPomo = useCallback(() => {
    playSoftClick(soundEnabled);
    setPomoRunning(false);
    setPomoSecondsLeft(pomoPresetMin * 60);
  }, [pomoPresetMin, soundEnabled]);

  const handleScratchpadChange = useCallback((value: string) => {
    setScratchpadText(value);
    saveScratchpad(value);
  }, []);

  const handleCopyScratchpad = useCallback(async () => {
    if (!scratchpadText) return;
    try {
      await navigator.clipboard.writeText(scratchpadText);
      setCopiedPad(true);
      onNotify('速记便签已复制到剪贴板');
      window.setTimeout(() => setCopiedPad(false), 1800);
    } catch {
      onNotify('剪贴板不可用，请手动全选复制');
    }
  }, [scratchpadText, onNotify]);

  const handleClearScratchpad = useCallback(() => {
    playSoftClick(soundEnabled);
    setScratchpadText('');
    saveScratchpad('');
  }, [soundEnabled]);

  // Compute weak sections Top 2 (or unstarted core sections when zero wrong records exist)
  const { hasWeakSections, spotlightSections } = useMemo(() => {
    const sectionMap = new Map<
      string,
      {
        sectionId: string;
        title: string;
        total: number;
        attempted: number;
        attemptsSum: number;
        correctSum: number;
        wrongSum: number;
        inWrongCount: number;
      }
    >();

    for (const ch of chapters) {
      for (const sec of ch.sections) {
        sectionMap.set(sec.id, {
          sectionId: sec.id,
          title: sec.title,
          total: 0,
          attempted: 0,
          attemptsSum: 0,
          correctSum: 0,
          wrongSum: 0,
          inWrongCount: 0,
        });
      }
    }

    for (const q of questions) {
      const bucket = sectionMap.get(q.sectionId);
      if (!bucket) continue;
      bucket.total += 1;
      const r = records[q.id];
      if (!r || r.attempts === 0) continue;
      bucket.attempted += 1;
      bucket.attemptsSum += r.attempts;
      bucket.correctSum += r.correctCount;
      bucket.wrongSum += r.wrongCount;
      if (r.inWrongBook) bucket.inWrongCount += 1;
    }

    const allBuckets = Array.from(sectionMap.values()).filter((s) => s.total > 0);
    const weakList: WeakSectionItem[] = allBuckets
      .filter((s) => s.wrongSum > 0 || s.inWrongCount > 0)
      .map((s) => ({
        sectionId: s.sectionId,
        title: s.title,
        accuracyPct: s.attemptsSum > 0 ? Math.round((s.correctSum / s.attemptsSum) * 100) : 0,
        wrongSum: s.wrongSum,
        inWrongCount: s.inWrongCount,
        attempted: s.attempted,
        total: s.total,
      }))
      .sort((a, b) => {
        if (a.accuracyPct !== b.accuracyPct) return a.accuracyPct - b.accuracyPct;
        const aWeight = a.inWrongCount * 2 + a.wrongSum;
        const bWeight = b.inWrongCount * 2 + b.wrongSum;
        return bWeight - aWeight;
      })
      .slice(0, 2);

    if (weakList.length > 0) {
      return { hasWeakSections: true, spotlightSections: weakList };
    }

    const starterList: WeakSectionItem[] = allBuckets
      .slice()
      .sort((a, b) => {
        if (a.attempted === 0 && b.attempted > 0) return -1;
        if (b.attempted === 0 && a.attempted > 0) return 1;
        return b.total - a.total;
      })
      .slice(0, 2)
      .map((s) => ({
        sectionId: s.sectionId,
        title: s.title,
        accuracyPct: s.attemptsSum > 0 ? Math.round((s.correctSum / s.attemptsSum) * 100) : 100,
        wrongSum: 0,
        inWrongCount: 0,
        attempted: s.attempted,
        total: s.total,
      }));

    return { hasWeakSections: false, spotlightSections: starterList };
  }, [chapters, questions, records]);

  const sessionAccuracy =
    sessionStats.answered > 0
      ? Math.round((sessionStats.correct / sessionStats.answered) * 100)
      : 0;

  const masteryPct =
    totalQuestionsCount > 0 ? Math.round((masteredQuestionsCount / totalQuestionsCount) * 100) : 0;

  const masteredNoteCount = useMemo(() => {
    if (!currentNote) return 0;
    return currentNote.points.filter((pt) => masteredPoints[pt.id]).length;
  }, [currentNote, masteredPoints]);

  const fontMeta = FONT_SCALE_LABELS[fontScale];
  const isPracticeContext =
    isSearchDrill ||
    (activeTab === 'study' && (studySubMode === 'practice' || studySubMode === 'sprint'));
  const isMockContext = !isSearchDrill && activeTab === 'mock';
  const isReviewContext = !isSearchDrill && activeTab === 'review';

  return (
    <>
      {/* Left Widescreen Focus Tool Dock (strictly differentiated from Header) */}
      <aside
        ref={leftDockRef}
        aria-label="专注学习工具栏"
        className="fixed top-1/2 left-5 z-20 hidden -translate-y-1/2 flex-col items-center gap-1 rounded-2xl border border-black/[0.12] bg-white/95 p-1.5 shadow-sm backdrop-blur min-[1400px]:flex dark:border-white/[0.14] dark:bg-zinc-950/95"
      >
        {/* 1. Pomodoro Focus Timer */}
        <div className="relative flex flex-col items-center">
          <DockButton
            icon={Timer}
            label={pomoRunning ? `番茄专注中 ${formatMmSs(pomoSecondsLeft)}` : '番茄钟专注计时器'}
            active={pomoOpen}
            expanded={pomoOpen}
            badgeDot={pomoRunning}
            onClick={() => {
              setScratchpadOpen(false);
              setPomoOpen((v) => !v);
            }}
          />

          <AnimatePresence>
            {pomoRunning && (
              <motion.button
                type="button"
                onClick={() => {
                  setScratchpadOpen(false);
                  setPomoOpen(true);
                }}
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 22 }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ duration: 0.16, ease: EASE_OUT }}
                title="点击展开番茄钟控制面板"
                className={cn(
                  'mt-0.5 inline-flex items-center gap-1 overflow-hidden rounded-full border border-zinc-200 bg-zinc-50 px-1.5 text-[10px] font-semibold text-zinc-800 tabular-nums dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-200',
                  FOCUS_RING,
                )}
              >
                <span
                  aria-hidden="true"
                  className="size-1.5 shrink-0 rounded-full bg-[#5b7a4a] dark:bg-[#7fa36b]"
                />
                <span className="bui-mono">{formatMmSs(pomoSecondsLeft)}</span>
              </motion.button>
            )}
          </AnimatePresence>

          <AnimatePresence>
            {pomoOpen && (
              <motion.div
                role="dialog"
                aria-label="番茄钟专注计时器"
                initial={{ opacity: 0, x: -6, scale: 0.98 }}
                animate={{ opacity: 1, x: 0, scale: 1 }}
                exit={{ opacity: 0, x: -6, scale: 0.98 }}
                transition={{ duration: 0.18, ease: EASE_OUT }}
                className="absolute top-0 left-full z-30 ml-3 w-[256px] rounded-2xl border border-black/[0.12] bg-white p-4 shadow-lg dark:border-white/[0.14] dark:bg-zinc-950"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <span
                      aria-hidden="true"
                      className={cn(
                        'size-1.5 rounded-full',
                        pomoRunning
                          ? 'bg-[#5b7a4a] dark:bg-[#7fa36b]'
                          : 'bg-zinc-400 dark:bg-zinc-600',
                      )}
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      番茄钟专注计时
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setPomoOpen(false)}
                    aria-label="关闭番茄钟"
                    className={cn(
                      'flex size-6 items-center justify-center rounded-md text-zinc-400 transition-colors hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-500 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
                      FOCUS_RING,
                    )}
                  >
                    <X aria-hidden="true" className="size-3.5" />
                  </button>
                </div>

                {/* Preset Pills */}
                <div className="mt-3 grid grid-cols-3 gap-1 rounded-xl border border-zinc-200 bg-zinc-50 p-1 dark:border-zinc-800 dark:bg-zinc-900">
                  {POMODORO_PRESETS.map((preset) => {
                    const selected = pomoPresetMin === preset.minutes;
                    return (
                      <button
                        key={preset.minutes}
                        type="button"
                        aria-pressed={selected}
                        onClick={() => handleSelectPomoPreset(preset.minutes)}
                        className={cn(
                          'rounded-lg px-1 py-1 text-[10.5px] font-medium transition-colors duration-150',
                          selected
                            ? 'bg-zinc-900 text-white shadow-2xs dark:bg-zinc-100 dark:text-zinc-950'
                            : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
                          FOCUS_RING,
                        )}
                      >
                        {preset.label}
                      </button>
                    );
                  })}
                </div>

                {/* Countdown Readout */}
                <div className="my-4 flex flex-col items-center justify-center rounded-xl border border-zinc-200/80 bg-zinc-50/70 py-3 dark:border-zinc-800 dark:bg-zinc-900/50">
                  <div className="bui-mono text-3xl font-semibold tracking-tight text-zinc-950 tabular-nums dark:text-white">
                    <RollingNumber value={formatMmSs(pomoSecondsLeft)} />
                  </div>
                  <span className="mt-1 text-[10.5px] text-zinc-500 dark:text-zinc-400">
                    {pomoRunning
                      ? '保持专注，远离干扰'
                      : pomoSecondsLeft === 0
                        ? '本轮专注已结束'
                        : '点击开始进入专注计时'}
                  </span>
                </div>

                {/* Controls */}
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleTogglePomoRun}
                    className={cn(
                      'inline-flex h-8 flex-1 items-center justify-center gap-1.5 rounded-lg bg-zinc-950 px-3 text-xs font-medium text-white transition-colors hover:bg-zinc-800 dark:bg-white dark:text-zinc-950 dark:hover:bg-zinc-200',
                      FOCUS_RING,
                    )}
                  >
                    {pomoRunning ? (
                      <>
                        <Pause aria-hidden="true" className="size-3.5" />
                        <span>暂停</span>
                      </>
                    ) : (
                      <>
                        <Play aria-hidden="true" className="size-3.5" />
                        <span>开始</span>
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={handleResetPomo}
                    className={cn(
                      'inline-flex h-8 items-center justify-center gap-1 rounded-lg border border-zinc-200 bg-white px-2.5 text-xs font-medium text-zinc-700 transition-colors hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-300 dark:hover:bg-zinc-900 dark:hover:text-white',
                      FOCUS_RING,
                    )}
                  >
                    <RotateCcw aria-hidden="true" className="size-3.5" />
                    <span>重置</span>
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* 2. Zen Mode */}
        <DockButton
          icon={zenMode ? Minimize2 : Maximize2}
          label={zenMode ? '退出极简专注模式' : '极简专注模式'}
          isMode
          active={zenMode}
          pressed={zenMode}
          onClick={onToggleZenMode}
        />

        {/* 3. Reading Font Scale */}
        <DockButton
          icon={Type}
          label={`阅读字号：${fontMeta.label}`}
          active={fontScale !== 'normal'}
          cornerTag={fontScale === 'normal' ? undefined : fontMeta.short}
          onClick={onCycleFontScale}
        />

        <div
          aria-hidden="true"
          className="my-0.5 w-6 border-t border-zinc-200 dark:border-zinc-800"
        />

        {/* 4. 3-Minute Quick Sprint */}
        <DockButton
          icon={Zap}
          label="3 分钟智能快刷"
          active={studySubMode === 'sprint'}
          onClick={onQuickSprint}
        />

        {/* 5. Exam Scratchpad */}
        <div className="relative flex flex-col items-center">
          <DockButton
            icon={StickyNote}
            label="考前速记便签"
            active={scratchpadOpen}
            expanded={scratchpadOpen}
            badgeDot={scratchpadText.trim().length > 0}
            onClick={() => {
              setPomoOpen(false);
              setScratchpadOpen((v) => !v);
            }}
          />

          <AnimatePresence>
            {scratchpadOpen && (
              <motion.div
                role="dialog"
                aria-label="考前速记便签"
                initial={{ opacity: 0, x: -6, scale: 0.98 }}
                animate={{ opacity: 1, x: 0, scale: 1 }}
                exit={{ opacity: 0, x: -6, scale: 0.98 }}
                transition={{ duration: 0.18, ease: EASE_OUT }}
                className="absolute top-1/2 left-full z-30 ml-3 w-[272px] -translate-y-1/2 rounded-2xl border border-black/[0.12] bg-white p-4 shadow-lg dark:border-white/[0.14] dark:bg-zinc-950"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                    考前速记便签
                  </span>
                  <button
                    type="button"
                    onClick={() => setScratchpadOpen(false)}
                    aria-label="关闭速记便签"
                    className={cn(
                      'flex size-6 items-center justify-center rounded-md text-zinc-400 transition-colors hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-500 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
                      FOCUS_RING,
                    )}
                  >
                    <X aria-hidden="true" className="size-3.5" />
                  </button>
                </div>

                <textarea
                  value={scratchpadText}
                  onChange={(e) => handleScratchpadChange(e.target.value)}
                  placeholder="随手记下易混考点、背诵口诀或错题规律（自动本地保存）…"
                  aria-label="速记便签内容"
                  rows={5}
                  className={cn(
                    'mt-3 w-full resize-none rounded-xl border border-zinc-200 bg-zinc-50/70 p-2.5 text-xs leading-relaxed text-zinc-900 placeholder:text-zinc-400 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-100 dark:placeholder:text-zinc-500',
                    FOCUS_RING,
                  )}
                />

                <div className="mt-2.5 flex items-center justify-between gap-2">
                  <span className="text-[11px] text-zinc-400 tabular-nums dark:text-zinc-500">
                    {scratchpadText.length} 字 · 本地自动保存
                  </span>

                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={handleCopyScratchpad}
                      disabled={!scratchpadText}
                      className={cn(
                        'inline-flex h-7 items-center gap-1 rounded-md border border-zinc-200 bg-white px-2 text-[11px] font-medium text-zinc-700 transition-colors hover:bg-zinc-50 disabled:cursor-not-allowed disabled:opacity-45 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-300 dark:hover:bg-zinc-900',
                        FOCUS_RING,
                      )}
                    >
                      {copiedPad ? (
                        <Check
                          aria-hidden="true"
                          className="size-3 text-[#5b7a4a] dark:text-[#7fa36b]"
                        />
                      ) : (
                        <Copy aria-hidden="true" className="size-3" />
                      )}
                      <span>{copiedPad ? '已复制' : '复制'}</span>
                    </button>

                    <button
                      type="button"
                      onClick={handleClearScratchpad}
                      disabled={!scratchpadText}
                      className={cn(
                        'inline-flex h-7 items-center gap-1 rounded-md border border-zinc-200 bg-white px-2 text-[11px] font-medium text-zinc-600 transition-colors hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600 disabled:cursor-not-allowed disabled:opacity-45 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-400 dark:hover:border-rose-500/30 dark:hover:bg-rose-500/10 dark:hover:text-rose-400',
                        FOCUS_RING,
                      )}
                    >
                      <Trash2 aria-hidden="true" className="size-3" />
                      <span>清空</span>
                    </button>
                  </div>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* 6. Back to Top (strictly fixed numeric height: 44, never 'auto' or layoutId) */}
        <AnimatePresence>
          {showScrollTop && (
            <motion.div
              initial={{ opacity: 0, height: 0, scale: 0.9, overflow: 'hidden' }}
              animate={{
                opacity: 1,
                height: 44,
                scale: 1,
                transitionEnd: { overflow: 'visible' },
              }}
              exit={{ opacity: 0, height: 0, scale: 0.9, overflow: 'hidden' }}
              transition={{ duration: 0.18, ease: EASE_OUT }}
              className="flex flex-col items-center gap-1"
            >
              <div
                aria-hidden="true"
                className="my-0.5 w-6 border-t border-zinc-200 dark:border-zinc-800"
              />
              <DockButton icon={ArrowUp} label="回到顶部" onClick={scrollToTop} />
            </motion.div>
          )}
        </AnimatePresence>
      </aside>

      {/* Right Widescreen Contextual Intelligence Island */}
      <aside
        aria-label="学习雷达"
        className="fixed top-20 right-5 z-20 hidden w-[204px] flex-col items-end min-[1620px]:flex min-[1760px]:w-[224px]"
      >
        <AnimatePresence mode="wait" initial={false}>
          {!islandOpen ? (
            <motion.button
              key="island-collapsed"
              type="button"
              onClick={toggleIsland}
              aria-label="展开学习雷达"
              title="展开右侧学习雷达"
              initial={{ opacity: 0, y: -4, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -4, scale: 0.96 }}
              transition={{ duration: 0.2, ease: EASE_OUT }}
              className={cn(
                'inline-flex items-center gap-2 rounded-full border border-black/[0.12] bg-white/95 px-3 py-1.5 text-xs font-medium text-zinc-700 shadow-sm backdrop-blur transition-colors duration-150 hover:border-zinc-300 hover:text-zinc-950 dark:border-white/[0.14] dark:bg-zinc-950/95 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:text-zinc-50',
                FOCUS_RING,
              )}
            >
              <BuugooLogo size={14} />
              <span>布谷学习雷达</span>
              {sessionStats.answered > 0 && (
                <span className="rounded-full bg-zinc-100 px-1.5 py-0.5 text-[10px] font-semibold text-[#5b7a4a] tabular-nums dark:bg-zinc-900 dark:text-[#7fa36b]">
                  {sessionAccuracy}%
                </span>
              )}
              <PanelRightOpen
                aria-hidden="true"
                className="size-3.5 text-zinc-400 dark:text-zinc-500"
              />
            </motion.button>
          ) : (
            <motion.div
              key="island-expanded"
              initial={{ opacity: 0, y: -6, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -6, scale: 0.98 }}
              transition={{ duration: 0.22, ease: EASE_OUT }}
              className="flex w-full flex-col gap-3"
            >
              {/* Card 1: Session Pulse & Weak Section Alert */}
              <div className="rounded-2xl border border-black/[0.12] bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-white/[0.14] dark:bg-zinc-950/95">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <BuugooLogo size={14} />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      布谷学习雷达
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={toggleIsland}
                    aria-label="收起学习雷达"
                    title="收起右侧学习雷达"
                    className={cn(
                      'flex size-6 items-center justify-center rounded-md text-zinc-400 transition-colors duration-150 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-500 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
                      FOCUS_RING,
                    )}
                  >
                    <PanelRightClose aria-hidden="true" className="size-3.5" />
                  </button>
                </div>

                {/* Live Session Pulse */}
                <div className="mt-3 rounded-xl border border-zinc-200/80 bg-zinc-50/70 p-2.5 dark:border-zinc-800 dark:bg-zinc-900/50">
                  <div className="flex items-center justify-between text-[10.5px] text-zinc-500 dark:text-zinc-400">
                    <span>本次刷题脉搏</span>
                    {sessionStats.answered > 0 && (
                      <span
                        aria-hidden="true"
                        className="size-1.5 rounded-full bg-[#5b7a4a] dark:bg-[#7fa36b]"
                      />
                    )}
                  </div>

                  {sessionStats.answered === 0 ? (
                    <p className="mt-1.5 text-[11.5px] leading-snug text-zinc-500 dark:text-zinc-400">
                      开始刷题记录本次状态
                    </p>
                  ) : (
                    <div className="mt-2 grid grid-cols-3 gap-1.5 text-center">
                      <div>
                        <div className="text-[10px] text-zinc-500 dark:text-zinc-400">已刷</div>
                        <div className="mt-0.5 text-sm font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                          <RollingNumber value={sessionStats.answered} />
                        </div>
                      </div>
                      <div>
                        <div className="text-[10px] text-zinc-500 dark:text-zinc-400">正确率</div>
                        <div
                          className={cn(
                            'mt-0.5 text-sm font-semibold tabular-nums',
                            sessionAccuracy >= 80
                              ? 'text-[#5b7a4a] dark:text-[#7fa36b]'
                              : 'text-zinc-950 dark:text-zinc-50',
                          )}
                        >
                          <RollingNumber value={sessionAccuracy} />%
                        </div>
                      </div>
                      <div>
                        <div className="text-[10px] text-zinc-500 dark:text-zinc-400">连对</div>
                        <div className="mt-0.5 text-sm font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                          <RollingNumber value={sessionStats.streak} />
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Weak Section Alert Top 2 (or Starter Core Sections) */}
                {spotlightSections.length > 0 && (
                  <div className="mt-3 border-t border-zinc-200 pt-3 dark:border-zinc-800">
                    <div className="flex items-center gap-1.5 text-[11px] font-medium text-zinc-700 dark:text-zinc-300">
                      {hasWeakSections ? (
                        <AlertTriangle
                          aria-hidden="true"
                          className="size-3 text-rose-500 dark:text-rose-400"
                        />
                      ) : (
                        <Sparkles
                          aria-hidden="true"
                          className="size-3 text-[#5b7a4a] dark:text-[#7fa36b]"
                        />
                      )}
                      <span>{hasWeakSections ? '薄弱小节预警' : '核心小节速刷'}</span>
                    </div>

                    <div className="mt-2 space-y-1.5">
                      {spotlightSections.map((sec) => (
                        <button
                          key={sec.sectionId}
                          type="button"
                          onClick={() => onJumpToWeakSection(sec.sectionId)}
                          title={`直达 ${sec.title} 刷题`}
                          className={cn(
                            'group flex w-full items-center justify-between gap-2 rounded-lg border border-zinc-200/80 bg-white px-2.5 py-1.5 text-left transition-colors duration-150 hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-950 dark:hover:border-zinc-700 dark:hover:bg-zinc-900',
                            FOCUS_RING,
                          )}
                        >
                          <span className="min-w-0 flex-1 truncate text-[11px] font-medium text-zinc-800 group-hover:text-zinc-950 dark:text-zinc-200 dark:group-hover:text-white">
                            {sec.title}
                          </span>
                          <span
                            className={cn(
                              'shrink-0 rounded-full px-1.5 py-0.2 text-[10px] font-semibold tabular-nums',
                              hasWeakSections
                                ? 'bg-rose-50 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300'
                                : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-900 dark:text-zinc-400',
                            )}
                          >
                            {hasWeakSections ? `${sec.accuracyPct}%` : `${sec.total}题`}
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Card 2: Context-Aware Helper Card */}
              {showNotesIndex && currentNote ? (
                <div className="rounded-2xl border border-black/[0.12] bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-white/[0.14] dark:bg-zinc-950/95">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      本节考点速跳
                    </span>
                    <span className="text-[11px] font-medium tabular-nums text-zinc-500 dark:text-zinc-400">
                      {masteredNoteCount}/{currentNote.points.length}
                    </span>
                  </div>

                  <nav
                    aria-label="本节考点目录"
                    className="mt-2.5 max-h-[260px] space-y-0.5 overflow-y-auto pr-0.5"
                  >
                    {currentNote.points.map((pt) => {
                      const isMastered = Boolean(masteredPoints[pt.id]);
                      const isCurrent = activeNotePointId === pt.id;
                      return (
                        <button
                          key={pt.id}
                          type="button"
                          onClick={() => {
                            setObservedPointId(pt.id);
                            onSelectNotePoint(pt.id);
                          }}
                          aria-current={isCurrent ? 'location' : undefined}
                          title={pt.heading}
                          className={cn(
                            'flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[11.5px] transition-colors duration-150',
                            isCurrent
                              ? 'bg-zinc-100 font-medium text-zinc-950 dark:bg-zinc-900 dark:text-zinc-50'
                              : 'text-zinc-600 hover:bg-zinc-50 hover:text-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900/60 dark:hover:text-zinc-100',
                            FOCUS_RING,
                          )}
                        >
                          <span
                            aria-hidden="true"
                            className={cn(
                              'size-1.5 shrink-0 rounded-full transition-colors duration-150',
                              isMastered
                                ? 'bg-[#5b7a4a] dark:bg-[#7fa36b]'
                                : isCurrent
                                  ? 'bg-zinc-900 dark:bg-zinc-100'
                                  : 'bg-zinc-300 dark:bg-zinc-700',
                            )}
                          />
                          <span className="min-w-0 flex-1 truncate">{pt.heading}</span>
                        </button>
                      );
                    })}
                  </nav>
                </div>
              ) : isMockContext ? (
                <div className="rounded-2xl border border-black/[0.12] bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-white/[0.14] dark:bg-zinc-950/95">
                  <div className="flex items-center gap-1.5">
                    <Clock
                      aria-hidden="true"
                      className="size-3.5 text-zinc-500 dark:text-zinc-400"
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      实时考场配速建议
                    </span>
                  </div>

                  <div className="mt-2.5 space-y-2 text-[11.5px]">
                    <div className="flex items-center justify-between rounded-lg border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-1.5 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <span className="text-zinc-500 dark:text-zinc-400">总配速</span>
                      <span className="font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                        30分钟/60题 · 30秒/题
                      </span>
                    </div>
                    <div className="flex items-center justify-between px-1">
                      <span className="text-zinc-500 dark:text-zinc-400">单选题</span>
                      <span className="font-medium tabular-nums text-[#5b7a4a] dark:text-[#7fa36b]">
                        ≤20秒 / 题
                      </span>
                    </div>
                    <div className="flex items-center justify-between px-1">
                      <span className="text-zinc-500 dark:text-zinc-400">多选题</span>
                      <span className="font-medium tabular-nums text-zinc-900 dark:text-zinc-100">
                        40秒 / 题
                      </span>
                    </div>
                  </div>

                  <div className="mt-2.5 border-t border-zinc-200 pt-2.5 text-[11px] leading-relaxed text-zinc-500 dark:border-zinc-800 dark:text-zinc-400">
                    按{' '}
                    <kbd className="bui-mono rounded border border-zinc-200 bg-zinc-50 px-1 py-0.2 text-[10px] font-medium text-zinc-700 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-300">
                      F
                    </kbd>{' '}
                    标记疑难，先保单选稳拿分，交卷前集中复查。
                  </div>
                </div>
              ) : isReviewContext ? (
                <div className="rounded-2xl border border-black/[0.12] bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-white/[0.14] dark:bg-zinc-950/95">
                  <div className="flex items-center gap-1.5">
                    <Compass
                      aria-hidden="true"
                      className="size-3.5 text-zinc-500 dark:text-zinc-400"
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      抗遗忘记忆分布
                    </span>
                  </div>

                  <div className="mt-2.5 grid grid-cols-2 gap-2">
                    <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-2 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <div className="text-[10px] text-zinc-500 dark:text-zinc-400">
                        艾宾浩斯待复习
                      </div>
                      <div
                        className={cn(
                          'mt-0.5 text-sm font-semibold tabular-nums',
                          dueReviewCount > 0
                            ? 'text-rose-600 dark:text-rose-400'
                            : 'text-zinc-950 dark:text-zinc-50',
                        )}
                      >
                        <RollingNumber value={dueReviewCount} />
                      </div>
                    </div>

                    <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-2 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <div className="text-[10px] text-zinc-500 dark:text-zinc-400">考前红榜</div>
                      <div
                        className={cn(
                          'mt-0.5 text-sm font-semibold tabular-nums',
                          redListCount > 0
                            ? 'text-orange-600 dark:text-orange-400'
                            : 'text-zinc-950 dark:text-zinc-50',
                        )}
                      >
                        <RollingNumber value={redListCount} />
                      </div>
                    </div>

                    <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-2 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <div className="text-[10px] text-zinc-500 dark:text-zinc-400">收藏夹</div>
                      <div className="mt-0.5 text-sm font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                        <RollingNumber value={bookmarkCount} />
                      </div>
                    </div>

                    <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-2 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <div className="text-[10px] text-zinc-500 dark:text-zinc-400">已掌握</div>
                      <div className="mt-0.5 text-sm font-semibold tabular-nums text-[#5b7a4a] dark:text-[#7fa36b]">
                        <RollingNumber value={masteredQuestionsCount} />
                      </div>
                    </div>
                  </div>

                  <div className="mt-2.5 flex items-center justify-between border-t border-zinc-200 pt-2 text-[10.5px] text-zinc-500 dark:border-zinc-800 dark:text-zinc-400">
                    <span>错题本在练</span>
                    <span className="font-semibold tabular-nums text-zinc-900 dark:text-zinc-100">
                      {wrongBookCount} 题
                    </span>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border border-black/[0.12] bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-white/[0.14] dark:bg-zinc-950/95">
                  <div className="flex items-center gap-1.5">
                    <Keyboard
                      aria-hidden="true"
                      className="size-3.5 text-zinc-500 dark:text-zinc-400"
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      {isPracticeContext ? '刷题快捷键速查' : '快捷键速查'}
                    </span>
                  </div>

                  <ul className="mt-2.5 space-y-1.5 text-[11.5px]">
                    {SHORTCUT_ITEMS.map((sc) => (
                      <li key={sc.keys} className="flex items-center justify-between gap-2">
                        <span className="text-zinc-500 dark:text-zinc-400">{sc.desc}</span>
                        <kbd className="bui-mono rounded border border-zinc-200 bg-zinc-50 px-1.5 py-0.5 text-[10px] font-medium text-zinc-700 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300">
                          {sc.keys}
                        </kbd>
                      </li>
                    ))}
                  </ul>

                  <div className="mt-3 border-t border-zinc-200 pt-2.5 dark:border-zinc-800">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="text-zinc-500 dark:text-zinc-400">全库总掌握度</span>
                      <span className="font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                        {masteredQuestionsCount}/{totalQuestionsCount} · {masteryPct}%
                      </span>
                    </div>
                    <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-900">
                      <div
                        className="h-full rounded-full bg-[#5b7a4a] transition-[width] duration-500 ease-[cubic-bezier(0.23,1,0.32,1)] dark:bg-[#7fa36b]"
                        style={{ width: `${masteryPct}%` }}
                      />
                    </div>
                  </div>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </aside>
    </>
  );
};
