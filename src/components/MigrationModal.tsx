import { ArrowUpRight, Check, Clock, CloudUpload, Copy, FileJson, Sparkles } from 'lucide-react';
import React, { useEffect, useState } from 'react';
import { cn } from '../lib/utils';
import type { MockExamRecord, QuestionRecord, SectionNote } from '../types';
import {
  CloudSyncError,
  type CloudSyncUploadResult,
  formatSyncCountdown,
  uploadCloudSync,
} from '../utils/cloudSync';
import { NEW_SITE_HOST, NEW_SITE_URL, buildBackupPayload } from '../utils/storage';
import { Badge, Button, Dialog, InlineAlert, type InlineAlertTone, buttonVariants } from './bui';

interface MigrationModalProps {
  open: boolean;
  records: Record<string, QuestionRecord>;
  examHistory: MockExamRecord[];
  customNotesMap: Record<string, SectionNote>;
  examDate: string;
  onClose: () => void;
  onOpenBackupModal: () => void;
  onNotify: (msg: string) => void;
}

interface MigrationAlert {
  tone: InlineAlertTone;
  title: string;
  description?: string;
}

function fallbackCopyText(text: string): boolean {
  try {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', 'true');
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    textarea.style.pointerEvents = 'none';
    document.body.appendChild(textarea);
    textarea.select();
    textarea.setSelectionRange(0, text.length);
    const ok = document.execCommand('copy');
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
}

export const MigrationModal: React.FC<MigrationModalProps> = ({
  open,
  records,
  examHistory,
  customNotesMap,
  examDate,
  onClose,
  onOpenBackupModal,
  onNotify,
}) => {
  const [busy, setBusy] = useState(false);
  const [alert, setAlert] = useState<MigrationAlert | null>(null);
  const [uploadResult, setUploadResult] = useState<CloudSyncUploadResult | null>(null);
  const [copied, setCopied] = useState(false);
  const [cooldownUntil, setCooldownUntil] = useState<number | null>(null);
  const [nowTs, setNowTs] = useState(() => Date.now());

  const recordCount = Object.keys(records).length;
  const wrongCount = Object.values(records).filter((r) => r.inWrongBook).length;

  useEffect(() => {
    const activeTimer =
      (uploadResult && uploadResult.expiresAt > nowTs) ||
      (cooldownUntil !== null && cooldownUntil > nowTs);
    if (!activeTimer) return;
    const id = window.setInterval(() => setNowTs(Date.now()), 250);
    return () => window.clearInterval(id);
  }, [uploadResult, cooldownUntil, nowTs]);

  const cooldownSec =
    cooldownUntil && cooldownUntil > nowTs ? Math.ceil((cooldownUntil - nowTs) / 1000) : 0;

  const remainingSec = uploadResult
    ? Math.max(0, Math.ceil((uploadResult.expiresAt - nowTs) / 1000))
    : 0;
  const uploadExpired = Boolean(uploadResult && remainingSec <= 0);
  const progressPct = uploadResult
    ? Math.max(0, Math.min(100, (remainingSec / Math.max(1, uploadResult.ttlSec)) * 100))
    : 0;

  const handleGenerateTransferCode = async () => {
    if (busy || cooldownSec > 0) return;
    setBusy(true);
    setAlert(null);
    setCopied(false);
    try {
      const payload = buildBackupPayload({
        examDate,
        records,
        examHistory,
        customNotes: customNotesMap,
      });
      const result = await uploadCloudSync(payload);
      setNowTs(Date.now());
      setUploadResult(result);
      onNotify(`已生成 6 位转移码 ${result.code}，10 分钟内有效`);
    } catch (err) {
      if (err instanceof CloudSyncError) {
        if (err.retryAfterSec && err.retryAfterSec > 0) {
          setNowTs(Date.now());
          setCooldownUntil(Date.now() + err.retryAfterSec * 1000);
        }
        setAlert({
          tone: err.retryAfterSec ? 'warning' : 'danger',
          title: err.message,
          description: err.retryAfterSec
            ? `请等待 ${err.retryAfterSec} 秒后重试，或点击下方改用 JSON 文件手动导出。`
            : '也可以点击下方改用 JSON 文件手动导出并导入到新站。',
        });
      } else {
        setAlert({
          tone: 'danger',
          title: '生成转移码失败，请稍后重试',
          description: '也可以改用 JSON 文件手动导出并导入到新站。',
        });
      }
    } finally {
      setBusy(false);
    }
  };

  const handleCopyCode = async () => {
    if (!uploadResult || uploadExpired) return;
    let ok = false;
    try {
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(uploadResult.code);
        ok = true;
      }
    } catch {
      ok = false;
    }
    if (!ok) {
      ok = fallbackCopyText(uploadResult.code);
    }
    setCopied(true);
    onNotify(ok ? `转移码 ${uploadResult.code} 已复制` : `请手动复制转移码：${uploadResult.code}`);
    window.setTimeout(() => setCopied(false), 1800);
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      size="md"
      title={
        <span className="inline-flex items-center gap-2 whitespace-nowrap">
          <Sparkles
            aria-hidden="true"
            className="size-4 shrink-0 text-zinc-700 dark:text-zinc-300"
          />
          <span>站点已合并升级</span>
        </span>
      }
      description={`马原与思政备考现已整合至 ${NEW_SITE_HOST}，欢迎迁移至新站继续备考`}
      headerExtra={
        <Badge variant="warning" size="sm">
          旧站停止更新
        </Badge>
      }
    >
      <div className="space-y-3.5 p-3.5 sm:space-y-4 sm:p-5">
        <InlineAlert
          tone="warning"
          title="本独立站保留可用，但今后不再更新"
          description="后续题库校对、功能升级与维护将全部集中在思政整合新站。你仍可继续留在旧版马原站刷题，也可以一键生成 10 分钟有效的转移码迁往新站。"
        />

        {alert && (
          <InlineAlert
            tone={alert.tone}
            title={alert.title}
            description={
              cooldownSec > 0 && alert.tone === 'warning'
                ? `防滥用冷却中：还需等待 ${cooldownSec} 秒。`
                : alert.description
            }
            onDismiss={() => setAlert(null)}
          />
        )}

        <div className="space-y-3 rounded-2xl border border-zinc-200 bg-zinc-50/70 p-3.5 sm:p-4 dark:border-zinc-800 dark:bg-zinc-900/50">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
                一键生成进度转移码
              </div>
              <div className="mt-0.5 text-[11px] text-zinc-500 tabular-nums dark:text-zinc-400">
                本机记录：{recordCount} 题 · 错题 {wrongCount} · 模考 {examHistory.length} 次
              </div>
            </div>
            <Badge variant="outline" size="sm">
              10 分钟有效
            </Badge>
          </div>

          {uploadResult && (
            <div className="rounded-[22px] bg-[#efefef] p-1 text-neutral-900 dark:bg-[#1c1c1c] dark:text-neutral-50">
              <div className="flex h-9 items-center justify-between gap-2 pr-2 pl-3 text-xs sm:h-10">
                <span className="truncate font-medium text-neutral-700 dark:text-neutral-300">
                  {uploadExpired ? '转移码已过期销毁' : '请在新站输入此 6 位转移码'}
                </span>
                <span
                  className={cn(
                    'bui-mono inline-flex shrink-0 items-center gap-1 font-semibold tabular-nums',
                    uploadExpired
                      ? 'text-red-600 dark:text-red-400'
                      : remainingSec <= 60
                        ? 'text-amber-600 dark:text-amber-400'
                        : 'text-emerald-600 dark:text-emerald-400',
                  )}
                >
                  <Clock aria-hidden="true" className="size-3.5" />
                  {uploadExpired ? '已销毁 0s' : `剩余 ${formatSyncCountdown(remainingSec)}`}
                </span>
              </div>

              <div className="flex h-[74px] flex-col items-center justify-center rounded-[18px] bg-white px-3 ring-1 ring-black/[0.08] shadow-[0_1px_2px_rgb(0_0_0/0.04),0_6px_20px_-10px_rgb(0_0_0/0.12)] min-[360px]:h-[80px] sm:px-4 dark:bg-neutral-900 dark:ring-white/10">
                <div
                  className="flex items-center justify-center"
                  aria-label={`转移码 ${uploadResult.code}`}
                >
                  {uploadResult.code.split('').map((digit, idx) => (
                    <React.Fragment key={idx}>
                      {idx === 3 && (
                        <span
                          aria-hidden="true"
                          className="ml-1 flex w-3 items-center justify-center min-[360px]:ml-[5px] min-[360px]:w-3.5"
                        >
                          <span className="h-px w-2.5 bg-neutral-300 dark:bg-neutral-600" />
                        </span>
                      )}
                      <span
                        className={cn(
                          'flex h-[42px] w-[32px] items-center justify-center rounded-[12px] text-[20px] font-medium tabular-nums min-[360px]:h-[46px] min-[360px]:w-[35px] min-[420px]:h-[50px] min-[420px]:w-[42px]',
                          idx > 0 && 'ml-1 min-[360px]:ml-[5px]',
                          uploadExpired
                            ? 'bg-neutral-900/[0.04] text-neutral-400 line-through dark:bg-white/[0.04] dark:text-neutral-600'
                            : 'bg-neutral-900/[0.055] text-neutral-950 ring-1 ring-neutral-900/[0.08] dark:bg-white/[0.08] dark:text-neutral-50 dark:ring-white/10',
                        )}
                      >
                        {digit}
                      </span>
                    </React.Fragment>
                  ))}
                </div>
              </div>

              <div className="flex h-9 items-center justify-between gap-2 pr-1.5 pl-3 text-[11px] text-neutral-500 dark:text-neutral-400">
                <div className="flex min-w-0 flex-1 items-center gap-2">
                  <span className="truncate">
                    {(uploadResult.compressedBytes / 1024).toFixed(1)} KiB · 阅后即焚
                  </span>
                  <div className="h-1 max-w-[90px] flex-1 overflow-hidden rounded-full bg-black/10 dark:bg-white/10">
                    <div
                      className={cn(
                        'h-full rounded-full transition-all duration-200',
                        uploadExpired
                          ? 'bg-red-500'
                          : remainingSec <= 60
                            ? 'bg-amber-500'
                            : 'bg-emerald-500',
                      )}
                      style={{ width: `${progressPct}%` }}
                    />
                  </div>
                </div>
                {!uploadExpired && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => void handleCopyCode()}
                    className="h-7 shrink-0 px-2 text-xs text-neutral-800 dark:text-neutral-200"
                  >
                    {copied ? (
                      <>
                        <Check aria-hidden="true" className="size-3.5 text-emerald-600" />
                        <span>已复制</span>
                      </>
                    ) : (
                      <>
                        <Copy aria-hidden="true" className="size-3.5" />
                        <span>复制转移码</span>
                      </>
                    )}
                  </Button>
                )}
              </div>
            </div>
          )}

          {uploadResult && !uploadExpired && (
            <p className="text-[11px] leading-relaxed text-zinc-600 dark:text-zinc-400">
              迁移步骤：打开新站{' '}
              <span className="font-medium text-zinc-900 dark:text-zinc-100">{NEW_SITE_HOST}</span>{' '}
              → 备份与设置 → 云端同步 → 接收端，输入上方 6
              位转移码即可恢复全部进度（接收后自动销毁）。
            </p>
          )}

          <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
            <Button
              size="sm"
              className="w-full gap-1.5 sm:w-auto sm:flex-1"
              disabled={busy || cooldownSec > 0 || Boolean(uploadResult && !uploadExpired)}
              onClick={() => void handleGenerateTransferCode()}
            >
              <CloudUpload aria-hidden="true" className="size-3.5" />
              <span>
                {busy
                  ? '正在生成转移码…'
                  : cooldownSec > 0
                    ? `冷却中 (${cooldownSec}s)`
                    : uploadResult && !uploadExpired
                      ? `转移码生效中（${formatSyncCountdown(remainingSec)}）`
                      : uploadExpired
                        ? '重新生成 6 位转移码'
                        : '一键生成 6 位转移码（10 分钟有效）'}
              </span>
            </Button>

            <Button
              variant="ghost"
              size="sm"
              onClick={onOpenBackupModal}
              className="shrink-0 gap-1.5 text-xs text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100"
            >
              <FileJson aria-hidden="true" className="size-3.5" />
              <span>改用 JSON 导出</span>
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <a
            href={NEW_SITE_URL}
            target="_blank"
            rel="noopener noreferrer"
            className={cn(buttonVariants({ variant: 'default', size: 'sm' }), 'w-full gap-1.5')}
          >
            <span>前往新站 {NEW_SITE_HOST}</span>
            <ArrowUpRight aria-hidden="true" className="size-3.5" />
          </a>
          <Button variant="outline" size="sm" onClick={onClose} className="w-full">
            继续留在旧版马原站
          </Button>
        </div>
      </div>
    </Dialog>
  );
};
