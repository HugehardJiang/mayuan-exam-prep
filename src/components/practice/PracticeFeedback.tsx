import {
  ArrowUpRight,
  BarChart3,
  BookOpen,
  ChevronDown,
  ChevronUp,
  Info,
  Lightbulb,
} from 'lucide-react';
import React, { useMemo, useState } from 'react';
import type { Question, QuestionTelemetryStat, SectionNote } from '../../types';
import { gradeMultipleChoice } from '../../utils/examGenerator';
import { parseClozeSegments } from '../../utils/notesLoader';
import { getMatchedNotePoints } from '../../utils/questionUtils';
import { Badge, Button, InlineAlert } from '../bui';

export interface GradedState {
  selected: string[];
  isCorrect: boolean;
  durationSec: number;
  removedFromWrongBook?: boolean;
}

interface PracticeFeedbackProps {
  question: Question;
  graded: GradedState;
  sectionNote: SectionNote | undefined;
  telemetryStat?: QuestionTelemetryStat;
  onJumpToNote?: (sectionId: string, pointId?: string) => void;
}

export const PracticeFeedback: React.FC<PracticeFeedbackProps> = ({
  question,
  graded,
  sectionNote,
  telemetryStat,
  onJumpToNote,
}) => {
  const [showNoteDrawer, setShowNoteDrawer] = useState(false);

  const isJudge = question.type === 'judge';
  const isInstant = question.type === 'single' || isJudge;
  const multiResult =
    question.type === 'multiple' ? gradeMultipleChoice(graded.selected, question.answer) : null;

  const optionTextByKey = useMemo(
    () => new Map(question.options.map((o) => [o.key, o.text])),
    [question.options],
  );

  const relevantPoints = useMemo(() => {
    if (!sectionNote) return [];
    return getMatchedNotePoints(question, sectionNote);
  }, [question, sectionNote]);

  const formatSelectedDisplay = (keys: string[]) => {
    if (isJudge) return keys[0] === 'T' ? '对' : keys[0] === 'F' ? '错' : keys.join('');
    return keys.join('');
  };

  const tone = graded.isCorrect
    ? 'success'
    : multiResult?.status === 'missed'
      ? 'warning'
      : 'danger';

  const statusTitle = graded.isCorrect
    ? '回答正确'
    : isInstant
      ? '回答错误'
      : multiResult?.status === 'missed'
        ? `漏选（少选 ${multiResult.missingKeys.join('、')}）`
        : multiResult?.status === 'missed_and_wrong'
          ? `错选 ${multiResult.wrongKeys.join('、')} 且漏选 ${multiResult.missingKeys.join('、')}`
          : `错选（多选 ${multiResult?.wrongKeys.join('、')}）`;

  const targetPointId = relevantPoints[0]?.id;

  return (
    <InlineAlert
      tone={tone}
      className="mt-5"
      title={
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span>{statusTitle}</span>
          <div className="flex items-center gap-2 text-xs font-medium">
            <Badge variant="outline" size="sm">
              参考答案 <span className="bui-mono ml-1 font-semibold">{question.answerStr}</span>
            </Badge>
            <span className="text-zinc-500 dark:text-zinc-400">
              已选{' '}
              <span className="bui-mono font-semibold text-zinc-900 dark:text-zinc-100">
                {formatSelectedDisplay(graded.selected)}
              </span>
            </span>
          </div>
        </div>
      }
      action={
        relevantPoints.length > 0 || onJumpToNote ? (
          <>
            {relevantPoints.length > 0 && (
              <Button
                variant="outline"
                size="xs"
                aria-expanded={showNoteDrawer}
                onClick={() => setShowNoteDrawer((v) => !v)}
                className="gap-1.5"
              >
                <BookOpen aria-hidden="true" className="size-3.5" />
                <span>{showNoteDrawer ? '收起对应背诵点' : '展开对应背诵点'}</span>
                {showNoteDrawer ? (
                  <ChevronUp aria-hidden="true" className="size-3.5" />
                ) : (
                  <ChevronDown aria-hidden="true" className="size-3.5" />
                )}
              </Button>
            )}
            {onJumpToNote && (
              <Button
                variant="secondary"
                size="xs"
                onClick={() => onJumpToNote(question.sectionId, targetPointId)}
                className="gap-1"
              >
                <span>跳转原节背诵</span>
                <ArrowUpRight aria-hidden="true" className="size-3.5" />
              </Button>
            )}
          </>
        ) : undefined
      }
    >
      <div className="mt-2 space-y-2 text-xs leading-relaxed text-zinc-700 dark:text-zinc-300">
        {/* Multiple-choice distractor / missed option breakdown */}
        {multiResult && !multiResult.isCorrect && (
          <div className="space-y-1 border-t border-zinc-200/70 pt-2 dark:border-zinc-800/80">
            {multiResult.missingKeys.length > 0 && (
              <p>
                <span className="font-semibold text-orange-700 dark:text-orange-300">
                  漏选应选：
                </span>
                {multiResult.missingKeys
                  .map((k) => `${k}.${optionTextByKey.get(k) ?? ''}`)
                  .join('；')}
              </p>
            )}
            {multiResult.wrongKeys.length > 0 && (
              <p>
                <span className="font-semibold text-rose-700 dark:text-rose-300">误选排除：</span>
                {multiResult.wrongKeys
                  .map((k) => `${k}.${optionTextByKey.get(k) ?? ''}`)
                  .join('；')}
              </p>
            )}
          </div>
        )}

        {question.explanation && (
          <div className="rounded-xl border border-zinc-200/80 bg-white/75 px-3.5 py-2.5 dark:border-zinc-800/80 dark:bg-zinc-950/60">
            <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-zinc-900 dark:text-zinc-100">
              <Lightbulb aria-hidden="true" className="size-3.5 text-amber-500" />
              <span>题目解析</span>
            </div>
            <p className="text-[13px] leading-6 text-zinc-700 dark:text-zinc-300">
              {question.explanation}
            </p>
          </div>
        )}

        {question.answerNote && (
          <div className="flex items-start gap-1.5">
            <Info aria-hidden="true" className="mt-0.5 size-3.5 shrink-0 text-zinc-500" />
            <span>{question.answerNote}</span>
          </div>
        )}

        {graded.removedFromWrongBook && (
          <p className="font-semibold text-emerald-700 dark:text-emerald-300">
            连续答对 2 次，本题已自动移出错题本。
          </p>
        )}

        {telemetryStat && (
          <div className="rounded-xl border border-zinc-200/80 bg-zinc-50/80 px-3.5 py-2.5 dark:border-zinc-800/80 dark:bg-zinc-900/50">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex flex-wrap items-center gap-1.5">
                <BarChart3
                  aria-hidden="true"
                  className="size-3.5 text-zinc-500 dark:text-zinc-400"
                />
                <span className="font-semibold text-zinc-900 dark:text-zinc-100">全站答题统计</span>
                <Badge
                  variant={
                    telemetryStat.accuracy < 45
                      ? 'danger'
                      : telemetryStat.accuracy < 65
                        ? 'warning'
                        : telemetryStat.accuracy < 82
                          ? 'subtle'
                          : 'success'
                  }
                  size="sm"
                >
                  {telemetryStat.accuracy < 45
                    ? '高危易错'
                    : telemetryStat.accuracy < 65
                      ? '偏难'
                      : telemetryStat.accuracy < 82
                        ? '中等'
                        : '掌握度高'}
                </Badge>
              </div>
              <div className="flex flex-wrap items-center gap-2 text-[11px] text-zinc-500 tabular-nums dark:text-zinc-400">
                <span>
                  正确率{' '}
                  <strong className="font-semibold text-zinc-900 dark:text-zinc-100">
                    {telemetryStat.accuracy}%
                  </strong>
                </span>
                <span aria-hidden="true">·</span>
                <span>{telemetryStat.n} 人首答</span>
                {telemetryStat.avgSec > 0 && (
                  <>
                    <span aria-hidden="true">·</span>
                    <span>均时 {telemetryStat.avgSec}s</span>
                  </>
                )}
              </div>
            </div>

            {telemetryStat.topTrap && (
              <p className="mt-1.5 text-[11px] font-medium text-amber-700 dark:text-amber-300">
                {telemetryStat.topTrap.kind === 'missed'
                  ? `高频漏选：选项 ${telemetryStat.topTrap.key}（${telemetryStat.topTrap.pct}% 同学漏选）`
                  : `最易误选：选项 ${
                      isJudge
                        ? telemetryStat.topTrap.key === 'T'
                          ? '对'
                          : '错'
                        : telemetryStat.topTrap.key
                    }（${telemetryStat.topTrap.pct}% 同学误选）`}
              </p>
            )}

            <div className="mt-2 grid grid-cols-2 gap-x-4 gap-y-1 sm:grid-cols-4">
              {question.options.map((opt) => {
                const pct = telemetryStat.optionDist[opt.key] ?? 0;
                const isAnsOpt = question.answer.includes(opt.key);
                const optLabel = isJudge ? (opt.key === 'T' ? '对' : '错') : opt.key;
                return (
                  <div key={opt.key} className="space-y-0.5 text-[11px] tabular-nums">
                    <div className="flex items-center justify-between text-zinc-600 dark:text-zinc-400">
                      <span
                        className={
                          isAnsOpt ? 'font-semibold text-emerald-700 dark:text-emerald-400' : ''
                        }
                      >
                        {optLabel}
                      </span>
                      <span>{pct}%</span>
                    </div>
                    <div className="h-1 w-full overflow-hidden rounded-full bg-zinc-200 dark:bg-zinc-800">
                      <div
                        className={
                          isAnsOpt
                            ? 'h-full rounded-full bg-emerald-500 dark:bg-emerald-400'
                            : 'h-full rounded-full bg-zinc-400 dark:bg-zinc-600'
                        }
                        style={{ width: `${Math.min(100, pct)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {showNoteDrawer && relevantPoints.length > 0 && (
          <div className="bui-enter space-y-2.5 rounded-xl border border-zinc-200 bg-white p-3.5 text-zinc-800 dark:border-zinc-800 dark:bg-zinc-950 dark:text-zinc-200">
            {relevantPoints.map((pt) => (
              <div key={pt.id}>
                <div className="text-xs font-semibold text-zinc-950 dark:text-zinc-50">
                  {pt.heading}
                </div>
                <p className="mt-1 text-xs leading-6 text-zinc-600 dark:text-zinc-400">
                  {parseClozeSegments(pt.id, pt.content).map((seg) =>
                    seg.type === 'text' ? (
                      <React.Fragment key={seg.key}>{seg.value}</React.Fragment>
                    ) : (
                      <span
                        key={seg.key}
                        className="mx-0.5 inline rounded-[4px] bg-zinc-100 px-1 py-0.5 font-medium text-zinc-950 dark:bg-zinc-800 dark:text-zinc-50"
                      >
                        {seg.value}
                      </span>
                    ),
                  )}
                </p>
              </div>
            ))}
            {sectionNote?.mnemonics && sectionNote.mnemonics.length > 0 && (
              <div className="border-l-2 border-zinc-300 pl-2.5 text-[11px] text-zinc-600 dark:border-zinc-700 dark:text-zinc-400">
                速记：{sectionNote.mnemonics[0]}
              </div>
            )}
          </div>
        )}
      </div>
    </InlineAlert>
  );
};
