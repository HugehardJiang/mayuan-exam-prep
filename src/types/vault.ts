export type VaultRunKind = 'b' | 'g' | 'blue';

export interface VaultRun {
  t: string;
  k?: VaultRunKind;
}

export interface VaultGuideBlock {
  heading: string;
  lines: string[];
}

export interface VaultGuide {
  title: string;
  subtitle?: string;
  blocks: VaultGuideBlock[];
}

export interface VaultComprehensiveSection {
  id: string;
  title: string;
  paragraphs: VaultRun[][];
}

export interface VaultComprehensiveChapter {
  id: string;
  title: string;
  sections: VaultComprehensiveSection[];
}

export interface VaultPredictedItem {
  id: string;
  number: number;
  title: string;
  tips: string[];
  paragraphs: VaultRun[][];
}

export interface VaultPredictedChapter {
  id: string;
  title: string;
  subtitle?: string;
  items: VaultPredictedItem[];
}

export interface VaultSprintPoint {
  id: string;
  title: string;
  lines: string[];
}

export interface VaultSprintChapter {
  id: string;
  title: string;
  mappingNote?: string;
  points: VaultSprintPoint[];
}

export interface VaultPayload {
  version: 1;
  generatedAt: string;
  guide: VaultGuide;
  comprehensive: VaultComprehensiveChapter[];
  predicted: VaultPredictedChapter[];
  sprint: VaultSprintChapter[];
}

export interface VaultEnvelope {
  v: 1;
  alg: 'PBKDF2-SHA256/AES-256-CTR+HMAC-SHA256';
  enc: 'gzip';
  iter: number;
  salt: string;
  iv: string;
  mac: string;
  ct: string;
}
