import { useCallback, useEffect, useState } from 'react';
import { playMilestoneSound, playSoftClick } from '../utils/sound';
import { type FontScale, STORAGE_KEYS, loadScratchpad, saveScratchpad } from '../utils/storage';

export type PomodoroMinutes = 25 | 15 | 5;

export const POMODORO_PRESETS: { minutes: PomodoroMinutes; label: string }[] = [
  { minutes: 25, label: '25 分钟专注' },
  { minutes: 15, label: '15 分钟速刷' },
  { minutes: 5, label: '5 分钟休息' },
];

export const FONT_SCALE_LABELS: Record<FontScale, { short: string; label: string }> = {
  normal: { short: 'A', label: '标准 (A)' },
  large: { short: 'A+', label: '偏大 (A+)' },
  xlarge: { short: 'A++', label: '大号 (A++)' },
};

export function formatMmSs(totalSeconds: number): string {
  const safe = Math.max(0, Math.floor(totalSeconds));
  const mm = String(Math.floor(safe / 60)).padStart(2, '0');
  const ss = String(safe % 60).padStart(2, '0');
  return `${mm}:${ss}`;
}

export interface UseFocusToolsOptions {
  soundEnabled: boolean;
  onNotify: (msg: string) => void;
}

export interface FocusToolsController {
  pomoPresetMin: PomodoroMinutes;
  pomoSecondsLeft: number;
  pomoRunning: boolean;
  selectPomoPreset: (minutes: PomodoroMinutes) => void;
  togglePomoRun: () => void;
  resetPomo: () => void;
  scratchpadText: string;
  copiedPad: boolean;
  updateScratchpad: (value: string) => void;
  copyScratchpad: () => Promise<void>;
  clearScratchpad: () => void;
}

export function useFocusTools({
  soundEnabled,
  onNotify,
}: UseFocusToolsOptions): FocusToolsController {
  const [pomoPresetMin, setPomoPresetMin] = useState<PomodoroMinutes>(25);
  const [pomoSecondsLeft, setPomoSecondsLeft] = useState(25 * 60);
  const [pomoRunning, setPomoRunning] = useState(false);

  const [scratchpadText, setScratchpadText] = useState<string>(() => loadScratchpad());
  const [copiedPad, setCopiedPad] = useState(false);

  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key === STORAGE_KEYS.SCRATCHPAD) {
        setScratchpadText(loadScratchpad());
      }
    };
    window.addEventListener('storage', onStorage);
    return () => window.removeEventListener('storage', onStorage);
  }, []);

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

  const selectPomoPreset = useCallback(
    (minutes: PomodoroMinutes) => {
      playSoftClick(soundEnabled);
      setPomoRunning(false);
      setPomoPresetMin(minutes);
      setPomoSecondsLeft(minutes * 60);
    },
    [soundEnabled],
  );

  const togglePomoRun = useCallback(() => {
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

  const resetPomo = useCallback(() => {
    playSoftClick(soundEnabled);
    setPomoRunning(false);
    setPomoSecondsLeft(pomoPresetMin * 60);
  }, [pomoPresetMin, soundEnabled]);

  const updateScratchpad = useCallback((value: string) => {
    setScratchpadText(value);
    saveScratchpad(value);
  }, []);

  const copyScratchpad = useCallback(async () => {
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

  const clearScratchpad = useCallback(() => {
    playSoftClick(soundEnabled);
    setScratchpadText('');
    saveScratchpad('');
  }, [soundEnabled]);

  return {
    pomoPresetMin,
    pomoSecondsLeft,
    pomoRunning,
    selectPomoPreset,
    togglePomoRun,
    resetPomo,
    scratchpadText,
    copiedPad,
    updateScratchpad,
    copyScratchpad,
    clearScratchpad,
  };
}
