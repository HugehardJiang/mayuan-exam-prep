import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Calendar,
  CheckCircle2,
  Clock,
  Compass,
  Database,
  Flame,
  PanelRightOpen,
  RotateCcw,
  Search,
  Sparkles,
} from 'lucide-react';
import { AnimatePresence, motion } from 'motion/react';
import React, { useCallback, useEffect, useState } from 'react';
import { useSwipeNavigation } from '../hooks/useSwipeNavigation';
import { EASE_OUT, FOCUS_RING } from '../lib/motion';
import { cn } from '../lib/utils';
import { playSoftClick } from '../utils/sound';
import { Badge, Button, Dialog, Spoiler } from './bui';

interface OnboardingModalProps {
  open: boolean;
  examDate: string;
  soundEnabled: boolean;
  onChangeExamDate: (date: string) => void;
  onClose: () => void;
}

const TOTAL_STEPS = 4;

const STEP_META = [
  { id: 'study', label: '背诵与刷题', icon: BookOpen },
  { id: 'practice', label: '刷题与模考', icon: Clock },
  { id: 'review', label: '错题与遗忘', icon: RotateCcw },
  { id: 'tools', label: '工具与备份', icon: Compass },
] as const;

const OnboardingContent: React.FC<{
  examDate: string;
  soundEnabled: boolean;
  onChangeExamDate: (date: string) => void;
  onClose: () => void;
}> = ({ examDate, soundEnabled, onChangeExamDate, onClose }) => {
  const [step, setStep] = useState(0);
  const [direction, setDirection] = useState(1);
  const [demoRevealed, setDemoRevealed] = useState(false);

  const goToStep = useCallback(
    (target: number) => {
      const clamped = Math.max(0, Math.min(TOTAL_STEPS - 1, target));
      if (clamped === step) return;
      playSoftClick(soundEnabled);
      setDirection(clamped > step ? 1 : -1);
      setStep(clamped);
    },
    [step, soundEnabled],
  );

  const handleNext = useCallback(() => {
    if (step >= TOTAL_STEPS - 1) {
      playSoftClick(soundEnabled);
      onClose();
      return;
    }
    goToStep(step + 1);
  }, [step, soundEnabled, onClose, goToStep]);

  const handlePrev = useCallback(() => {
    if (step > 0) {
      goToStep(step - 1);
    }
  }, [step, goToStep]);

  const { onTouchStart, onTouchEnd } = useSwipeNavigation({
    canGoPrev: step > 0,
    canGoNext: step < TOTAL_STEPS - 1,
    onPrev: handlePrev,
    onNext: handleNext,
  });

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      if (e.key === 'ArrowRight') {
        e.preventDefault();
        handleNext();
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        handlePrev();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleNext, handlePrev]);

  const ActiveIcon = STEP_META[step].icon;

  return (
    <div onTouchStart={onTouchStart} onTouchEnd={onTouchEnd} className="flex flex-col">
      {/* Top Progress Strip */}
      <div className="flex items-center justify-between gap-3 border-b border-zinc-200 px-5 py-3 dark:border-zinc-800">
        <div className="flex items-center gap-1.5">
          {STEP_META.map((item, idx) => {
            const active = idx === step;
            const done = idx < step;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => goToStep(idx)}
                aria-label={`第 ${idx + 1} 步：${item.label}`}
                aria-current={active ? 'step' : undefined}
                className={cn(
                  'h-1.5 rounded-full transition-all duration-200 ease-out',
                  active
                    ? 'w-7 bg-zinc-950 dark:bg-zinc-50'
                    : done
                      ? 'w-3.5 bg-zinc-400 dark:bg-zinc-500'
                      : 'w-3.5 bg-zinc-200 hover:bg-zinc-300 dark:bg-zinc-800 dark:hover:bg-zinc-700',
                  FOCUS_RING,
                )}
              />
            );
          })}
          <span className="ml-2 text-[11px] font-medium text-zinc-500 tabular-nums dark:text-zinc-400">
            {step + 1} / {TOTAL_STEPS}
          </span>
        </div>

        <button
          type="button"
          onClick={() => {
            playSoftClick(soundEnabled);
            onClose();
          }}
          className={cn(
            'rounded-lg px-2 py-1 text-xs font-medium text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900 dark:hover:text-zinc-50',
            FOCUS_RING,
          )}
        >
          跳过引导
        </button>
      </div>

      {/* Animated Step Body */}
      <div className="min-h-[290px] overflow-hidden px-5 py-5 sm:min-h-[300px] sm:px-6 sm:py-6">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={step}
            initial={{ opacity: 0, x: direction * 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: direction * -20 }}
            transition={{ duration: 0.2, ease: EASE_OUT }}
            className="space-y-4"
          >
            <div className="flex items-center gap-2.5">
              <div className="flex size-9 shrink-0 items-center justify-center rounded-xl border border-zinc-200 bg-zinc-50 text-zinc-950 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-50">
                <ActiveIcon aria-hidden="true" className="size-4" />
              </div>
              <div>
                <Badge variant="outline" size="sm">
                  {STEP_META[step].label}
                </Badge>
                <h3 className="mt-1 text-base font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                  {step === 0 && '先背考点，再刷章节题'}
                  {step === 1 && '灵活筛选刷题 & 30 分钟全真模考'}
                  {step === 2 && '错题自动进本，练会才移出'}
                  {step === 3 && '考期倒计时、全局搜题与本地备份'}
                </h3>
              </div>
            </div>

            {step === 0 && (
              <div className="space-y-3.5 text-sm leading-relaxed text-zinc-600 dark:text-zinc-300">
                <p>
                  系统共收录三套题库 1,813 题（智能去重后 1,623 题）与 22 节核心考点。推荐按{' '}
                  <strong className="font-semibold text-zinc-950 dark:text-zinc-50">
                    背诵要点 → 刷题练习
                  </strong>{' '}
                  的顺序推进，手机端可在左上角「目录」切换章节。
                </p>

                <div className="rounded-xl border border-zinc-200 bg-zinc-50/70 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/50">
                  <div className="mb-1.5 flex items-center justify-between text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
                    <span>试试点击下方遮罩体验「挖空自测」</span>
                    {demoRevealed && (
                      <button
                        type="button"
                        onClick={() => setDemoRevealed(false)}
                        className="text-zinc-700 underline underline-offset-2 dark:text-zinc-300"
                      >
                        重新遮盖
                      </button>
                    )}
                  </div>
                  <p className="text-sm leading-7 text-zinc-800 dark:text-zinc-200">
                    唯物辩证法认为，发展的实质是{' '}
                    <Spoiler
                      revealed={demoRevealed}
                      onRevealedChange={(rev) => {
                        playSoftClick(soundEnabled);
                        setDemoRevealed(rev);
                      }}
                      label="点击揭晓示例关键词"
                      className="mx-0.5"
                    >
                      新事物的产生和旧事物的灭亡
                    </Spoiler>
                    。
                  </p>
                </div>
              </div>
            )}

            {step === 1 && (
              <div className="space-y-3 text-sm leading-relaxed text-zinc-600 dark:text-zinc-300">
                <div className="rounded-xl border border-zinc-200 bg-zinc-50/60 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/40">
                  <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                    刷题效率小技巧
                  </div>
                  <ul className="mt-1.5 space-y-1 text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
                    <li>• 刷题页顶部支持筛选「未做 / 多选 / 判断 / 错题」并可开启「随机」顺序；</li>
                    <li>• 手机端支持左右滑动切题、底部栏单手切题；错题下方可一键跳转本节考点；</li>
                    <li>• 时间紧张时可直接点「3 分钟智能快刷」热身 10 道精选高价值题。</li>
                  </ul>
                </div>

                <div className="rounded-xl border border-zinc-200 bg-zinc-50/60 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/40">
                  <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                    全真模考（50 单选 + 10 多选 · 30 分钟）
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
                    按各章题量比例抽卷仿真机考，交卷后自动生成最薄弱 Top 3
                    小节诊断报告，手机端点击底部「答题卡」随时跳题。
                  </p>
                </div>
              </div>
            )}

            {step === 2 && (
              <div className="space-y-3 text-sm leading-relaxed text-zinc-600 dark:text-zinc-300">
                <div className="grid gap-2.5 sm:grid-cols-2">
                  <div className="rounded-xl border border-zinc-200 bg-zinc-50/60 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/40">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                      <CheckCircle2
                        aria-hidden="true"
                        className="size-3.5 text-emerald-600 dark:text-emerald-400"
                      />
                      <span>连对 2 次自动移出</span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
                      刷题和模考答错的题会自动收录进错题本，按艾宾浩斯遗忘曲线提醒复习，连续答对 2
                      次才真正移出。
                    </p>
                  </div>

                  <div className="rounded-xl border border-zinc-200 bg-zinc-50/60 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/40">
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                      <Flame
                        aria-hidden="true"
                        className="size-3.5 text-rose-600 dark:text-rose-400"
                      />
                      <span>考前红榜专攻</span>
                    </div>
                    <p className="mt-1 text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
                      错 ≥ 2
                      次的顽固题会自动进入「考前红榜」，另提供「多选题专项」和「个人收藏夹」集中突破。
                    </p>
                  </div>
                </div>
              </div>
            )}

            {step === 3 && (
              <div className="space-y-3 text-sm leading-relaxed text-zinc-600 dark:text-zinc-300">
                <div className="grid gap-2 text-xs">
                  <div className="flex items-start gap-2.5 rounded-xl border border-zinc-200 bg-zinc-50/60 p-3 dark:border-zinc-800 dark:bg-zinc-900/40">
                    <Search
                      aria-hidden="true"
                      className="mt-0.5 size-3.5 shrink-0 text-zinc-700 dark:text-zinc-300"
                    />
                    <span>
                      <strong className="text-zinc-950 dark:text-zinc-50">全局搜题 (⌘K)</strong>
                      ：遇到模糊概念随时搜关键词定位原题；
                    </span>
                  </div>
                  <div className="flex items-start gap-2.5 rounded-xl border border-zinc-200 bg-zinc-50/60 p-3 dark:border-zinc-800 dark:bg-zinc-900/40">
                    <PanelRightOpen
                      aria-hidden="true"
                      className="mt-0.5 size-3.5 shrink-0 text-zinc-700 dark:text-zinc-300"
                    />
                    <span>
                      <strong className="text-zinc-950 dark:text-zinc-50">学习雷达</strong>
                      ：顶部一键呼出实时进度、薄弱小节与本节考点导航；
                    </span>
                  </div>
                  <div className="flex items-start gap-2.5 rounded-xl border border-zinc-200 bg-zinc-50/60 p-3 dark:border-zinc-800 dark:bg-zinc-900/40">
                    <Database
                      aria-hidden="true"
                      className="mt-0.5 size-3.5 shrink-0 text-zinc-700 dark:text-zinc-300"
                    />
                    <span>
                      <strong className="text-zinc-950 dark:text-zinc-50">本地存储 & 备份</strong>
                      ：所有记录保存在当前浏览器，换设备前记得在「备份与设置」导出
                      JSON（也可随时重看本指引）。
                    </span>
                  </div>
                </div>

                {/* Inline exam date quick setup */}
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-zinc-200 bg-white px-3.5 py-2.5 dark:border-zinc-800 dark:bg-zinc-950">
                  <label
                    htmlFor="onboarding-exam-date"
                    className="flex items-center gap-1.5 text-xs font-medium text-zinc-700 dark:text-zinc-300"
                  >
                    <Calendar aria-hidden="true" className="size-3.5 text-zinc-500" />
                    <span>设置你的马原机考日期（可选）</span>
                  </label>
                  <input
                    id="onboarding-exam-date"
                    type="date"
                    value={examDate}
                    onChange={(e) => {
                      if (e.target.value) onChangeExamDate(e.target.value);
                    }}
                    className={cn(
                      'h-8 rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 text-base text-zinc-900 tabular-nums sm:text-xs dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-100',
                      FOCUS_RING,
                    )}
                  />
                </div>
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      </div>

      {/* Footer Actions */}
      <div className="flex items-center justify-between gap-2 border-t border-zinc-200 px-5 py-3.5 dark:border-zinc-800">
        <Button
          variant="outline"
          size="sm"
          disabled={step === 0}
          onClick={handlePrev}
          className="gap-1"
        >
          <ArrowLeft aria-hidden="true" className="size-3.5" />
          <span>上一步</span>
        </Button>

        <span className="hidden text-[11px] text-zinc-400 sm:inline dark:text-zinc-500">
          ← / → 切换步骤
        </span>

        <Button variant="default" size="sm" onClick={handleNext} className="gap-1.5">
          {step >= TOTAL_STEPS - 1 ? (
            <>
              <Sparkles aria-hidden="true" className="size-3.5" />
              <span>开始备考</span>
            </>
          ) : (
            <>
              <span>下一步</span>
              <ArrowRight aria-hidden="true" className="size-3.5" />
            </>
          )}
        </Button>
      </div>
    </div>
  );
};

export const OnboardingModal: React.FC<OnboardingModalProps> = ({
  open,
  examDate,
  soundEnabled,
  onChangeExamDate,
  onClose,
}) => {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      closeOnBackdropClick={false}
      size="md"
      title={
        <span className="inline-flex items-center gap-2">
          <Compass aria-hidden="true" className="size-4 text-zinc-700 dark:text-zinc-300" />
          <span>欢迎使用马原备考通</span>
        </span>
      }
      description="30 秒了解高效备考路线，之后可在「备份与设置」中随时重看"
    >
      {open && (
        <OnboardingContent
          examDate={examDate}
          soundEnabled={soundEnabled}
          onChangeExamDate={onChangeExamDate}
          onClose={onClose}
        />
      )}
    </Dialog>
  );
};
