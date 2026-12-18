import { Play } from 'lucide-react';
import React from 'react';
import { FOCUS_RING, enterStyle } from '../../lib/motion';
import { cn } from '../../lib/utils';
import type { MockExamRecord } from '../../types';
import type { MockExamSource } from '../../utils/examGenerator';
import { Badge, Button, Card, CardContent, CardHeader, CardTitle, StatusPill } from '../bui';
import { MOCK_SOURCE_OPTIONS, formatCountdown } from './mockConstants';

interface MockLobbyProps {
  examSource: MockExamSource;
  curatedCount?: number;
  examHistory: MockExamRecord[];
  onChangeSource: (src: MockExamSource) => void;
  onStartExam: () => void;
  onOpenHistory: (rec: MockExamRecord) => void;
}

export const MockLobby: React.FC<MockLobbyProps> = ({
  examSource,
  curatedCount = 0,
  examHistory,
  onChangeSource,
  onStartExam,
  onOpenHistory,
}) => {
  return (
    <div className="mx-auto max-w-2xl space-y-5 px-3 py-6 sm:px-6 sm:py-10">
      <Card radius="3xl" className="bui-enter p-4 text-center sm:p-8" style={enterStyle(0)}>
        <div className="flex justify-center">
          <StatusPill tone="neutral" dot>
            全真机考仿真 · 30 分钟
          </StatusPill>
        </div>

        <h2 className="mt-4 text-2xl font-semibold tracking-tight text-zinc-950 sm:text-3xl dark:text-zinc-50">
          三十分钟 · 全真模考
        </h2>
        <p className="mt-2 text-xs text-zinc-500 dark:text-zinc-400">
          按章节题量分层抽卷 · 仿真考场计时 · 交卷自动同步错题本
        </p>

        {/* 3 Monochrome Stat Columns */}
        <div className="mx-auto mt-6 grid max-w-lg grid-cols-3 divide-x divide-zinc-200 rounded-2xl border border-zinc-200 bg-zinc-50/70 py-3.5 dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900/50">
          <div>
            <div className="text-lg font-semibold tracking-tight text-zinc-950 tabular-nums dark:text-zinc-50">
              50 + 10
            </div>
            <div className="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">单选 · 多选</div>
          </div>
          <div>
            <div className="text-lg font-semibold tracking-tight text-zinc-950 tabular-nums dark:text-zinc-50">
              30:00
            </div>
            <div className="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">考场倒计时</div>
          </div>
          <div>
            <div className="text-lg font-semibold tracking-tight text-zinc-950 tabular-nums dark:text-zinc-50">
              100 分
            </div>
            <div className="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">满分标准</div>
          </div>
        </div>

        <div
          role="radiogroup"
          aria-label="模考抽卷来源"
          className="mx-auto mt-6 grid max-w-lg grid-cols-2 gap-2"
        >
          {MOCK_SOURCE_OPTIONS.map((opt) => {
            const active = examSource === opt.id;
            const disabled = opt.id === 'curated' && curatedCount === 0;
            return (
              <button
                key={opt.id}
                type="button"
                role="radio"
                aria-checked={active}
                disabled={disabled}
                onClick={() => onChangeSource(opt.id)}
                className={cn(
                  'flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl border px-2.5 py-2 text-xs font-medium whitespace-nowrap transition-colors duration-150 sm:px-3.5 sm:text-[13px]',
                  active
                    ? 'border-zinc-900 bg-zinc-900 text-white shadow-xs dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                    : 'border-zinc-200 bg-zinc-50/80 text-zinc-700 hover:border-zinc-300 hover:bg-zinc-100 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
                  disabled && 'cursor-not-allowed opacity-50',
                  FOCUS_RING,
                )}
              >
                <span className="truncate">{opt.label}</span>
                {opt.badge && (
                  <span
                    className={cn(
                      'shrink-0 rounded-full px-1.5 py-0.2 text-[10px] font-semibold',
                      active
                        ? 'bg-emerald-500 text-white dark:bg-emerald-600 dark:text-white'
                        : 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300',
                    )}
                  >
                    {opt.badge}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        <div className="mt-7">
          <Button size="lg" onClick={onStartExam} className="rounded-full px-8 shadow-xs">
            <Play aria-hidden="true" className="size-4 fill-current" />
            <span>开始模拟考试</span>
          </Button>
        </div>
      </Card>

      {examHistory.length > 0 && (
        <Card radius="2xl" className="bui-enter" style={enterStyle(1)}>
          <CardHeader className="flex-row items-center justify-between space-y-0 pb-4">
            <CardTitle className="text-sm">历史模考记录</CardTitle>
            <Badge variant="subtle">{examHistory.length} 次</Badge>
          </CardHeader>
          <CardContent>
            <div className="divide-y divide-zinc-200 dark:divide-zinc-800">
              {examHistory.map((h) => {
                const scoreVariant =
                  h.score >= 80 ? 'success' : h.score >= 60 ? 'warning' : 'danger';
                return (
                  <div
                    key={h.id}
                    className="flex items-center justify-between gap-3 py-3 text-xs first:pt-1 last:pb-1"
                  >
                    <div className="flex min-w-0 flex-wrap items-center gap-2">
                      <Badge variant={scoreVariant} size="md">
                        {h.score} 分
                      </Badge>
                      <Badge variant="outline" size="sm">
                        {h.sourceLabel}
                      </Badge>
                      <span className="text-zinc-500 tabular-nums dark:text-zinc-400">
                        单选 {h.singleCorrect}/{h.singleTotal} · 多选 {h.multipleCorrect}/
                        {h.multipleTotal} · {formatCountdown(h.durationUsedSec)}
                      </span>
                    </div>
                    <Button
                      variant="ghost"
                      size="xs"
                      onClick={() => onOpenHistory(h)}
                      className="shrink-0"
                    >
                      查看复盘
                    </Button>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};
