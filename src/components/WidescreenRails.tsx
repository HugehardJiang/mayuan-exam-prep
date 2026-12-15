import {
  ArrowUp,
  BarChart3,
  BookOpen,
  Calendar,
  Clock,
  Database,
  Flame,
  Keyboard,
  Moon,
  PanelRightClose,
  PanelRightOpen,
  RotateCcw,
  Search,
  Sun,
  Volume2,
  VolumeX,
  Zap,
  type LucideIcon,
} from 'lucide-react';
import { AnimatePresence, motion } from 'motion/react';
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { EASE_OUT, FOCUS_RING, prefersReducedMotion } from '../lib/motion';
import { cn } from '../lib/utils';
import type { ActiveTab, SectionNote, ThemeMode } from '../types';
import {
  type DailyStats,
  STORAGE_KEYS,
  loadSideIslandOpen,
  saveSideIslandOpen,
} from '../utils/storage';
import { ProgressRing, RollingNumber } from './bui';

export type StudySubMode = 'notes' | 'practice' | 'sprint';

export interface WidescreenRailsProps {
  activeTab: ActiveTab;
  isSearchDrill: boolean;
  studySubMode: StudySubMode;
  theme: ThemeMode;
  soundEnabled: boolean;
  dailyStats: DailyStats;
  masteredQuestionsCount: number;
  totalQuestionsCount: number;
  wrongBookCount: number;
  dueReviewCount: number;
  redListCount: number;
  bookmarkCount: number;
  daysLeft: number | null;
  examDate: string;
  currentNote: SectionNote | undefined;
  masteredPoints: Record<string, boolean>;
  onOpenSearchModal: () => void;
  onQuickSprint: () => void;
  onSelectTab: (tab: ActiveTab) => void;
  onToggleSound: () => void;
  onToggleTheme: () => void;
  onOpenBackupModal: () => void;
  onSelectNotePoint: (pointId: string) => void;
}

interface DockButtonProps {
  icon: LucideIcon;
  label: string;
  shortcut?: string;
  active?: boolean;
  isMode?: boolean;
  pressed?: boolean;
  badgeDot?: boolean;
  onClick: () => void;
}

const DockButton: React.FC<DockButtonProps> = ({
  icon: Icon,
  label,
  shortcut,
  active = false,
  isMode = false,
  pressed,
  badgeDot = false,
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
        title={shortcut ? `${label} (${shortcut})` : label}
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
              active ? 'bg-rose-400 dark:bg-rose-600' : 'bg-rose-500',
            )}
          />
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
            {shortcut && (
              <kbd className="bui-mono rounded border border-white/20 px-1 text-[10px] leading-4 opacity-80 dark:border-zinc-950/20">
                {shortcut}
              </kbd>
            )}
          </motion.span>
        )}
      </AnimatePresence>
    </div>
  );
};

const SHORTCUT_ITEMS: { keys: string; desc: string }[] = [
  { keys: '1–5', desc: '选择答案' },
  { keys: 'Enter', desc: '提交 / 下一题' },
  { keys: '← / →', desc: '切换题目' },
  { keys: 'S / F', desc: '收藏或标疑难' },
  { keys: '⌘K', desc: '全局搜题' },
];

export const WidescreenRails: React.FC<WidescreenRailsProps> = ({
  activeTab,
  isSearchDrill,
  studySubMode,
  theme,
  soundEnabled,
  dailyStats,
  masteredQuestionsCount,
  totalQuestionsCount,
  wrongBookCount,
  dueReviewCount,
  redListCount,
  bookmarkCount,
  daysLeft,
  examDate,
  currentNote,
  masteredPoints,
  onOpenSearchModal,
  onQuickSprint,
  onSelectTab,
  onToggleSound,
  onToggleTheme,
  onOpenBackupModal,
  onSelectNotePoint,
}) => {
  const [islandOpen, setIslandOpen] = useState<boolean>(() => loadSideIslandOpen());
  const [showScrollTop, setShowScrollTop] = useState<boolean>(
    () => typeof window !== 'undefined' && window.scrollY > 240,
  );
  const [observedPointId, setObservedPointId] = useState<string | null>(null);

  useEffect(() => {
    const onScroll = () => setShowScrollTop(window.scrollY > 240);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEYS.SIDE_ISLAND) {
        setIslandOpen(loadSideIslandOpen());
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

  const showNotesIndex =
    !isSearchDrill &&
    activeTab === 'study' &&
    studySubMode === 'notes' &&
    Boolean(currentNote && currentNote.points.length > 0);

  // Track which note point is closest to the reading band (scroll-index style)
  useEffect(() => {
    if (!showNotesIndex || !currentNote || currentNote.points.length === 0) return;

    const points = currentNote.points;
    const elements = points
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

  const dailyPct = Math.min(100, Math.round((dailyStats.answered / dailyStats.dailyGoal) * 100));
  const goalDone = dailyStats.answered >= dailyStats.dailyGoal;
  const masteryPct =
    totalQuestionsCount > 0 ? Math.round((masteredQuestionsCount / totalQuestionsCount) * 100) : 0;

  const masteredNoteCount = useMemo(() => {
    if (!currentNote) return 0;
    return currentNote.points.filter((pt) => masteredPoints[pt.id]).length;
  }, [currentNote, masteredPoints]);

  const countdownText =
    daysLeft === null
      ? '考期未设'
      : daysLeft > 0
        ? `距机考 ${daysLeft} 天`
        : daysLeft === 0
          ? '今日机考'
          : '考期已过';

  const modeButtons: { id: ActiveTab; label: string; icon: LucideIcon; badgeDot?: boolean }[] = [
    { id: 'study', label: '学习刷题', icon: BookOpen },
    { id: 'mock', label: '全真模考', icon: Clock },
    { id: 'review', label: '错题复习', icon: RotateCcw, badgeDot: dueReviewCount > 0 },
  ];

  const isReviewMode = !isSearchDrill && activeTab === 'review';

  return (
    <>
      {/* Left Widescreen Quick Tool Dock */}
      <aside
        aria-label="快捷工具栏"
        className="fixed top-1/2 left-5 z-20 hidden -translate-y-1/2 flex-col items-center gap-1 rounded-2xl border border-zinc-200 bg-white/95 p-1.5 shadow-sm backdrop-blur min-[1380px]:flex dark:border-zinc-800 dark:bg-zinc-950/95"
      >
        <DockButton icon={Search} label="全局搜题" shortcut="⌘K" onClick={onOpenSearchModal} />
        <DockButton icon={Zap} label="3 分钟快刷" onClick={onQuickSprint} />

        <div
          aria-hidden="true"
          className="my-0.5 w-6 border-t border-zinc-200 dark:border-zinc-800"
        />

        {modeButtons.map((item) => (
          <DockButton
            key={item.id}
            icon={item.icon}
            label={item.label}
            isMode
            active={!isSearchDrill && activeTab === item.id}
            badgeDot={item.badgeDot}
            onClick={() => onSelectTab(item.id)}
          />
        ))}

        <div
          aria-hidden="true"
          className="my-0.5 w-6 border-t border-zinc-200 dark:border-zinc-800"
        />

        <DockButton
          icon={soundEnabled ? Volume2 : VolumeX}
          label={soundEnabled ? '关闭答题音效' : '开启答题音效'}
          pressed={soundEnabled}
          onClick={onToggleSound}
        />
        <DockButton
          icon={theme === 'dark' ? Sun : Moon}
          label={theme === 'dark' ? '切换浅色模式' : '切换深色模式'}
          onClick={onToggleTheme}
        />
        <DockButton icon={Database} label="备份与设置" onClick={onOpenBackupModal} />

        <AnimatePresence>
          {showScrollTop && (
            <motion.div
              initial={{ opacity: 0, height: 0, scale: 0.9, overflow: 'hidden' }}
              animate={{
                opacity: 1,
                height: 45,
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

      {/* Right Widescreen Dynamic Study Island */}
      <aside
        aria-label="备考动态岛"
        className="fixed top-20 right-5 z-20 hidden flex-col items-end min-[1600px]:flex"
      >
        <AnimatePresence mode="wait" initial={false}>
          {!islandOpen ? (
            <motion.button
              key="island-collapsed"
              type="button"
              onClick={toggleIsland}
              aria-label="展开备考动态岛"
              title="展开右侧备考动态岛"
              initial={{ opacity: 0, y: -4, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -4, scale: 0.96 }}
              transition={{ duration: 0.2, ease: EASE_OUT }}
              className={cn(
                'inline-flex items-center gap-2 rounded-full border border-zinc-200 bg-white/95 px-3 py-1.5 text-xs font-medium text-zinc-700 shadow-sm backdrop-blur transition-colors duration-150 hover:border-zinc-300 hover:text-zinc-950 dark:border-zinc-800 dark:bg-zinc-950/95 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:text-zinc-50',
                FOCUS_RING,
              )}
            >
              <PanelRightOpen
                aria-hidden="true"
                className="size-3.5 text-zinc-500 dark:text-zinc-400"
              />
              <span>备考动态</span>
              <span className="rounded-full bg-zinc-100 px-1.5 py-0.5 text-[10px] font-semibold text-zinc-900 tabular-nums dark:bg-zinc-900 dark:text-zinc-100">
                {dailyStats.answered}/{dailyStats.dailyGoal}
              </span>
            </motion.button>
          ) : (
            <motion.div
              key="island-expanded"
              initial={{ opacity: 0, y: -6, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -6, scale: 0.98 }}
              transition={{ duration: 0.22, ease: EASE_OUT }}
              className="flex w-[196px] flex-col gap-3 min-[1760px]:w-[220px]"
            >
              {/* Card 1: 备考动态岛 (StatusIsland style) */}
              <div className="rounded-2xl border border-zinc-200 bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/95">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <span
                      aria-hidden="true"
                      className={cn(
                        'size-1.5 rounded-full',
                        goalDone
                          ? 'bg-emerald-500 dark:bg-emerald-400'
                          : 'bg-zinc-900 dark:bg-zinc-100',
                      )}
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      备考动态
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={toggleIsland}
                    aria-label="收起备考动态岛"
                    title="收起右侧动态岛"
                    className={cn(
                      'flex size-6 items-center justify-center rounded-md text-zinc-400 transition-colors duration-150 hover:bg-zinc-100 hover:text-zinc-900 dark:text-zinc-500 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
                      FOCUS_RING,
                    )}
                  >
                    <PanelRightClose aria-hidden="true" className="size-3.5" />
                  </button>
                </div>

                <div className="mt-3 flex items-center gap-3">
                  <ProgressRing
                    size={44}
                    strokeWidth={4}
                    percent={dailyPct}
                    tone={goalDone ? 'success' : 'default'}
                  >
                    <span className="text-[10px] font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                      <RollingNumber value={dailyPct} />%
                    </span>
                  </ProgressRing>

                  <div className="min-w-0">
                    <div className="text-[11px] text-zinc-500 dark:text-zinc-400">今日刷题</div>
                    <div className="text-sm font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                      <RollingNumber value={dailyStats.answered} />
                      <span className="text-xs font-normal text-zinc-400 dark:text-zinc-500">
                        {' '}
                        / {dailyStats.dailyGoal}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="mt-3 space-y-1.5 border-t border-zinc-200 pt-3 text-xs dark:border-zinc-800">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 text-zinc-500 dark:text-zinc-400">
                      <Flame
                        aria-hidden="true"
                        className={cn(
                          'size-3',
                          dailyStats.streakDays > 0
                            ? 'text-orange-500 dark:text-orange-400'
                            : 'text-zinc-400 dark:text-zinc-500',
                        )}
                      />
                      连续打卡
                    </span>
                    <span className="font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                      <RollingNumber value={dailyStats.streakDays} /> 天
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <span className="text-zinc-500 dark:text-zinc-400">总掌握度</span>
                    <span className="font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                      <RollingNumber value={masteredQuestionsCount} />
                      <span className="text-[11px] font-normal text-zinc-400 dark:text-zinc-500">
                        /{totalQuestionsCount} · {masteryPct}%
                      </span>
                    </span>
                  </div>

                  <button
                    type="button"
                    onClick={() => onSelectTab('review')}
                    className={cn(
                      '-mx-1.5 flex w-[calc(100%+0.75rem)] items-center justify-between rounded-lg px-1.5 py-1 text-left transition-colors duration-150 hover:bg-zinc-100 dark:hover:bg-zinc-900',
                      FOCUS_RING,
                    )}
                  >
                    <span className="text-zinc-500 dark:text-zinc-400">
                      {dueReviewCount > 0 ? '待复习' : '错题本'}
                    </span>
                    <span
                      className={cn(
                        'rounded-full px-1.5 py-0.2 text-[11px] font-semibold tabular-nums',
                        dueReviewCount > 0
                          ? 'bg-rose-50 text-rose-700 dark:bg-rose-500/15 dark:text-rose-300'
                          : wrongBookCount > 0
                            ? 'bg-orange-50 text-orange-700 dark:bg-orange-500/15 dark:text-orange-300'
                            : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-900 dark:text-zinc-400',
                      )}
                    >
                      <RollingNumber value={dueReviewCount > 0 ? dueReviewCount : wrongBookCount} />
                    </span>
                  </button>
                </div>
              </div>

              {/* Card 2: 场景感知辅助岛 */}
              {showNotesIndex && currentNote ? (
                <div className="rounded-2xl border border-zinc-200 bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/95">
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
                                ? 'bg-emerald-500 dark:bg-emerald-400'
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
              ) : isReviewMode ? (
                <div className="rounded-2xl border border-zinc-200 bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/95">
                  <div className="flex items-center gap-1.5">
                    <BarChart3
                      aria-hidden="true"
                      className="size-3.5 text-zinc-500 dark:text-zinc-400"
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      薄弱诊断速览
                    </span>
                  </div>

                  <div className="mt-2.5 grid grid-cols-2 gap-2">
                    <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-2 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <div className="text-[10.5px] text-zinc-500 dark:text-zinc-400">错题本</div>
                      <div className="mt-0.5 text-sm font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                        <RollingNumber value={wrongBookCount} />
                      </div>
                    </div>

                    <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-2.5 py-2 dark:border-zinc-800 dark:bg-zinc-900/50">
                      <div className="text-[10.5px] text-zinc-500 dark:text-zinc-400">待复习</div>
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
                      <div className="text-[10.5px] text-zinc-500 dark:text-zinc-400">考前红榜</div>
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
                      <div className="text-[10.5px] text-zinc-500 dark:text-zinc-400">收藏数</div>
                      <div className="mt-0.5 text-sm font-semibold tabular-nums text-zinc-950 dark:text-zinc-50">
                        <RollingNumber value={bookmarkCount} />
                      </div>
                    </div>
                  </div>

                  <div className="mt-2.5 flex items-center justify-between border-t border-zinc-200 pt-2.5 text-[11px] text-zinc-500 dark:border-zinc-800 dark:text-zinc-400">
                    <span className="inline-flex items-center gap-1">
                      <Calendar aria-hidden="true" className="size-3" />
                      {countdownText}
                    </span>
                    <span className="tabular-nums">{examDate.slice(5)}</span>
                  </div>
                </div>
              ) : (
                <div className="rounded-2xl border border-zinc-200 bg-white/95 p-3.5 shadow-sm backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/95">
                  <div className="flex items-center gap-1.5">
                    <Keyboard
                      aria-hidden="true"
                      className="size-3.5 text-zinc-500 dark:text-zinc-400"
                    />
                    <span className="text-xs font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                      快捷键速查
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

                  <div className="mt-3 flex items-center justify-between border-t border-zinc-200 pt-2.5 text-[11px] text-zinc-500 dark:border-zinc-800 dark:text-zinc-400">
                    <span className="inline-flex items-center gap-1 font-medium text-zinc-700 dark:text-zinc-300">
                      <Calendar aria-hidden="true" className="size-3" />
                      {countdownText}
                    </span>
                    <span className="tabular-nums">{examDate.slice(5)}</span>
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
