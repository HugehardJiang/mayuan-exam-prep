import type { MockExamSource } from '../../utils/examGenerator';

export const MOCK_SOURCE_OPTIONS: { id: MockExamSource; label: string; badge?: string }[] = [
  { id: '1jikao', label: '1机考核心库 (推荐)' },
  { id: 'curated', label: '集大成精选库', badge: '新' },
  { id: 'all_dedup', label: '三套合并去重' },
  { id: '103', label: '103综合库' },
];

export function formatCountdown(sec: number): string {
  const s = Math.max(0, sec);
  const mm = Math.floor(s / 60)
    .toString()
    .padStart(2, '0');
  const ss = (s % 60).toString().padStart(2, '0');
  return `${mm}:${ss}`;
}
