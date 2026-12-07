export type ClipStatus = 'starred' | 'keep' | 'cut';
export type CleanupPreset = 'gentle' | 'standard' | 'kitchen_heavy' | 'raw';
export type PlaybackMode = 'video' | 'audio';
export type VariationMode = 'cycle' | 'random' | 'best';

export interface ClipMedia {
  audio: string;
  ringtone: string;
  video: string;
  poster: string;
}

export interface ClipAudit {
  overall: number;
  clarity: number;
  loopability: number;
  memeability: number;
  visual: number;
  heard_text: string;
  issues: string[];
}

export interface ClipVariation {
  id: string;
  takeNumber: number;
  status: ClipStatus;
  spokenText: string;
  contextText: string;
  start: number;
  audioEnd?: number;
  end: number;
  duration: number;
  audioDuration?: number;
  cleanupPreset: CleanupPreset;
  qualityScore: number;
  audioNotes: string;
  notificationReady?: boolean;
  audit?: ClipAudit | null;
  videoId: string;
  videoTitle: string;
  videoChannel: string;
  youtubeUrl: string;
  media: ClipMedia;
}

export interface PhraseGroup {
  id: string;
  label: string;
  category: string;
  priority: 'core' | 'bonus' | 'discovered';
  variationCount: number;
  reserveCount?: number;
  bestQualityScore: number;
  defaultPoster: string;
  variations: ClipVariation[];
}

export interface SourceVideo {
  id: string;
  title: string;
  channel: string;
  url: string;
}

export interface SoundboardManifest {
  title: string;
  subtitle: string;
  stats: {
    phraseCount: number;
    clipCount: number;
    sourceVideoCount: number;
  };
  categories: string[];
  sources: SourceVideo[];
  phrases: PhraseGroup[];
}

export interface CurationOverride {
  status?: ClipStatus;
  cleanupPreset?: CleanupPreset;
  notes?: string;
}
