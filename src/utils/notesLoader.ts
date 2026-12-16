import bundledNotesRaw from '../data/knowledge_notes.json';
import type { KnowledgeNotesFile, NotePoint, SectionNote } from '../types';

export function getBundledNotes(): Record<string, SectionNote> {
  const data = bundledNotesRaw as KnowledgeNotesFile;
  return data?.sections ?? {};
}

let bundledNotesDigest: string | null = null;

function getBundledNotesDigest(): string {
  if (bundledNotesDigest === null) {
    bundledNotesDigest = JSON.stringify(getBundledNotes());
  }
  return bundledNotesDigest;
}

/**
 * When served over http(s), also try loading ./data/knowledge_notes.json so
 * users who edit public/data/knowledge_notes.json externally get live updates.
 * Uses `no-cache` (ETag/304) and skips redundant state updates when identical to bundled notes.
 */
export async function fetchExternalNotes(): Promise<Record<string, SectionNote> | null> {
  if (typeof window === 'undefined') return null;
  if (!window.location.protocol.startsWith('http')) return null;

  try {
    const res = await fetch('./data/knowledge_notes.json', { cache: 'no-cache' });
    if (!res.ok) return null;
    const json = (await res.json()) as KnowledgeNotesFile;
    if (json && json.sections && typeof json.sections === 'object') {
      if (JSON.stringify(json.sections) === getBundledNotesDigest()) {
        return null;
      }
      return json.sections;
    }
  } catch {
    // Fallback quietly to bundled notes
  }
  return null;
}

/**
 * Normalize `==keyword==` into `{{keyword}}` for unified cloze rendering.
 */
export function normalizeClozeSyntax(text: string): string {
  return text.replace(/==([^=\n]+)==/g, '{{$1}}');
}

export interface ClozeSegment {
  type: 'text' | 'cloze';
  value: string;
  key: string;
}

/**
 * Splits note text containing {{关键词}} into renderable segments.
 */
export function parseClozeSegments(pointId: string, content: string): ClozeSegment[] {
  const normalized = normalizeClozeSyntax(content);
  const regex = /\{\{([^}]+)\}\}/g;
  const segments: ClozeSegment[] = [];
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let clozeIndex = 0;

  while ((match = regex.exec(normalized)) !== null) {
    if (match.index > lastIdx) {
      segments.push({
        type: 'text',
        value: normalized.slice(lastIdx, match.index),
        key: `${pointId}-t-${lastIdx}`,
      });
    }
    segments.push({
      type: 'cloze',
      value: match[1],
      key: `${pointId}-c-${clozeIndex++}`,
    });
    lastIdx = regex.lastIndex;
  }

  if (lastIdx < normalized.length) {
    segments.push({
      type: 'text',
      value: normalized.slice(lastIdx),
      key: `${pointId}-t-${lastIdx}`,
    });
  }

  return segments;
}

/**
 * Parse a Markdown string into a SectionNote.
 * Supports:
 * - `> 导语：...` or `> ...` as overview
 * - `## Heading` as separate NotePoint items
 * - `> 口诀：...` as mnemonics
 * - `{{关键词}}` or `==关键词==` for cloze masking
 */
export function parseMarkdownToSectionNote(
  markdown: string,
  sectionId: string,
  fallbackTitle: string,
): SectionNote {
  const lines = markdown.replace(/\r\n/g, '\n').split('\n');
  let title = fallbackTitle;
  let overview = '';
  const mnemonics: string[] = [];
  const points: NotePoint[] = [];

  let currentHeading = '';
  let currentBody: string[] = [];

  const flushPoint = () => {
    const bodyText = currentBody.join('\n').trim();
    if (!currentHeading && !bodyText) return;
    const idx = points.length + 1;
    points.push({
      id: `${sectionId}-custom-${idx}`,
      heading: currentHeading || `要点 ${idx}`,
      content: normalizeClozeSyntax(bodyText),
      tags: ['自定义笔记'],
    });
    currentHeading = '';
    currentBody = [];
  };

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      if (currentBody.length > 0) currentBody.push('');
      continue;
    }

    if (line.startsWith('# ') && !line.startsWith('## ')) {
      title = line.slice(2).trim() || fallbackTitle;
      continue;
    }

    if (line.startsWith('## ') || line.startsWith('### ')) {
      flushPoint();
      currentHeading = line.replace(/^#{2,3}\s+/, '').trim();
      continue;
    }

    if (line.startsWith('>')) {
      const quote = line.slice(1).trim();
      if (/^(口诀|易混|辨析|提示)[：:]/.test(quote)) {
        mnemonics.push(quote.replace(/^(口诀|易混|辨析|提示)[：:]\s*/, ''));
      } else if (/^(导语|概述|摘要)[：:]/.test(quote) || !overview) {
        overview = quote.replace(/^(导语|概述|摘要)[：:]\s*/, '');
      } else {
        currentBody.push(quote);
      }
      continue;
    }

    currentBody.push(rawLine.trimEnd());
  }

  flushPoint();

  if (points.length === 0) {
    points.push({
      id: `${sectionId}-custom-1`,
      heading: '本节背诵要点',
      content: normalizeClozeSyntax(markdown.trim()),
      tags: ['自定义笔记'],
    });
  }

  return {
    sectionId,
    title,
    overview: overview || '自定义背诵知识点（点击挖空词可显示/隐藏）',
    points,
    mnemonics: mnemonics.length > 0 ? mnemonics : undefined,
  };
}
