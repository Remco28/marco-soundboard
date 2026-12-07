import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Layers,
  Search,
  Shuffle,
  SlidersHorizontal,
  Video,
  Volume2,
} from 'lucide-react';
import { CuratePanel } from './components/CuratePanel';
import { DownloadModal } from './components/DownloadModal';
import { PhraseCard } from './components/PhraseCard';
import { VideoStage } from './components/VideoStage';
import type {
  ClipVariation,
  CurationOverride,
  PhraseGroup,
  PlaybackMode,
  SoundboardManifest,
  VariationMode,
} from './types';

const CURATION_STORAGE_KEY = 'marco_soundboard_curation_v1';

export default function App() {
  const [manifest, setManifest] = useState<SoundboardManifest | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Playback settings
  const [playbackMode, setPlaybackMode] = useState<PlaybackMode>('video');
  const [variationMode, setVariationMode] = useState<VariationMode>('cycle');
  const [overlapAudio, setOverlapAudio] = useState<boolean>(false);

  // Active selection
  const [activePhrase, setActivePhrase] = useState<PhraseGroup | null>(null);
  const [activeVariation, setActiveVariation] = useState<ClipVariation | null>(null);
  const [playToken, setPlayToken] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);

  // Filters & view mode
  const [search, setSearch] = useState<string>('');
  const [category, setCategory] = useState<string>('All');
  const [curateMode, setCurateMode] = useState<boolean>(false);
  const [downloadTarget, setDownloadTarget] = useState<{
    phrase: PhraseGroup;
    variation: ClipVariation;
  } | null>(null);

  // Curation overrides persisted in localStorage
  const [overrides, setOverrides] = useState<Record<string, CurationOverride>>(() => {
    try {
      const saved = localStorage.getItem(CURATION_STORAGE_KEY);
      return saved ? (JSON.parse(saved) as Record<string, CurationOverride>) : {};
    } catch {
      return {};
    }
  });

  // Track next variation index per phrase for 'cycle' mode
  const cycleIndexRef = useRef<Record<string, number>>({});
  // Track playing Audio elements for audio-only mode
  const activeAudiosRef = useRef<Set<HTMLAudioElement>>(new Set());

  useEffect(() => {
    fetch('./data/soundboard.json')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<SoundboardManifest>;
      })
      .then((data) => {
        setManifest(data);
      })
      .catch((err: unknown) => {
        setError(
          err instanceof Error
            ? err.message
            : 'Failed to load soundboard data. Run `uv run marco export` first.'
        );
      });
  }, []);

  useEffect(() => {
    try {
      localStorage.setItem(CURATION_STORAGE_KEY, JSON.stringify(overrides));
    } catch {
      // Ignore storage quota errors
    }
  }, [overrides]);

  const stopAllAudio = useCallback(() => {
    activeAudiosRef.current.forEach((a) => {
      a.pause();
      a.currentTime = 0;
    });
    activeAudiosRef.current.clear();
  }, []);

  const triggerPlay = useCallback(
    (phrase: PhraseGroup, variation: ClipVariation) => {
      setActivePhrase(phrase);
      setActiveVariation(variation);
      setPlayToken((t) => t + 1);

      if (playbackMode === 'audio') {
        if (!overlapAudio) {
          stopAllAudio();
        }
        const audio = new Audio(variation.media.audio);
        activeAudiosRef.current.add(audio);
        setIsPlaying(true);

        const cleanup = () => {
          activeAudiosRef.current.delete(audio);
          if (activeAudiosRef.current.size === 0) {
            setIsPlaying(false);
          }
        };
        audio.addEventListener('ended', cleanup);
        audio.addEventListener('pause', cleanup);
        audio.play().catch(cleanup);
      } else {
        // VideoStage handles video+audio playback automatically via playToken
        stopAllAudio();
      }
    },
    [playbackMode, overlapAudio, stopAllAudio]
  );

  const pickVariationForPhrase = useCallback(
    (phrase: PhraseGroup): ClipVariation => {
      const list = phrase.variations;
      if (list.length <= 1 || variationMode === 'best') {
        return list[0];
      }
      if (variationMode === 'random') {
        return list[Math.floor(Math.random() * list.length)];
      }
      const nextIdx = cycleIndexRef.current[phrase.id] ?? 0;
      const chosen = list[nextIdx % list.length];
      cycleIndexRef.current[phrase.id] = (nextIdx + 1) % list.length;
      return chosen;
    },
    [variationMode]
  );

  const handlePlayPhrase = useCallback(
    (phrase: PhraseGroup) => {
      const chosen = pickVariationForPhrase(phrase);
      triggerPlay(phrase, chosen);
    },
    [pickVariationForPhrase, triggerPlay]
  );

  const handleReplay = useCallback(() => {
    if (activePhrase && activeVariation) {
      triggerPlay(activePhrase, activeVariation);
    }
  }, [activePhrase, activeVariation, triggerPlay]);

  const handleNextVariation = useCallback(() => {
    if (!activePhrase || !activeVariation) return;
    const idx = activePhrase.variations.findIndex((v) => v.id === activeVariation.id);
    const next = activePhrase.variations[(idx + 1) % activePhrase.variations.length];
    triggerPlay(activePhrase, next);
  }, [activePhrase, activeVariation, triggerPlay]);

  const filteredPhrases = useMemo(() => {
    if (!manifest) return [];
    const q = search.trim().toLowerCase();
    return manifest.phrases.filter((p) => {
      if (category !== 'All' && p.category !== category) return false;
      if (!q) return true;
      if (p.label.toLowerCase().includes(q)) return true;
      if (p.category.toLowerCase().includes(q)) return true;
      return p.variations.some(
        (v) =>
          v.spokenText.toLowerCase().includes(q) ||
          v.contextText.toLowerCase().includes(q) ||
          v.videoTitle.toLowerCase().includes(q)
      );
    });
  }, [manifest, search, category]);

  const handleRandomMarco = useCallback(() => {
    const pool = filteredPhrases.length > 0 ? filteredPhrases : manifest?.phrases ?? [];
    if (pool.length === 0) return;
    const phrase = pool[Math.floor(Math.random() * pool.length)];
    const variation =
      phrase.variations[Math.floor(Math.random() * phrase.variations.length)];
    triggerPlay(phrase, variation);
  }, [filteredPhrases, manifest, triggerPlay]);

  // Keyboard shortcut: 'r' for Random Marco when not typing in an input
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (e.key.toLowerCase() === 'r' && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        handleRandomMarco();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleRandomMarco]);

  const handleUpdateOverride = useCallback(
    (clipId: string, patch: Partial<CurationOverride>) => {
      setOverrides((prev) => ({
        ...prev,
        [clipId]: { ...prev[clipId], ...patch },
      }));
    },
    []
  );

  const handleExportClipsJson = useCallback(() => {
    if (!manifest) return;
    const flatClips = manifest.phrases.flatMap((p) =>
      p.variations.map((v) => {
        const ov = overrides[v.id];
        return {
          id: v.id,
          phrase_id: p.id,
          phrase_label: p.label,
          category: p.category,
          priority: p.priority,
          video_id: v.videoId,
          video_title: v.videoTitle,
          video_channel: v.videoChannel,
          video_url: `https://www.youtube.com/watch?v=${v.videoId}`,
          start: v.start,
          audio_end: v.audioEnd ?? v.end,
          end: v.end,
          duration: v.duration,
          spoken_text: v.spokenText,
          context_text: v.contextText,
          cleanup_preset: ov?.cleanupPreset ?? v.cleanupPreset,
          status: ov?.status ?? v.status,
          notes: ov?.notes ?? '',
          quality: {
            quality_score: v.qualityScore,
            audio_notes: v.audioNotes,
          },
        };
      })
    );

    const payload = {
      schema_version: 1,
      instructions:
        "Exported from Marco Soundboard Audition Studio. Place at data/clips.json and run `uv run marco export`.",
      clips: flatClips,
    };

    const blob = new Blob([JSON.stringify(payload, null, 2) + '\n'], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'clips.json';
    a.click();
    URL.revokeObjectURL(url);
  }, [manifest, overrides]);

  return (
    <div className="app-shell">
      <header className="top-header">
        <div className="brand">
          <span className="brand-eyebrow">Michelin-Grade Soundboard</span>
          <h1 className="brand-title">Marco Pierre White</h1>
          <p className="brand-subtitle">
            “It&apos;s your choice.”{' '}
            {manifest && (
              <span style={{ fontStyle: 'normal', fontSize: 13, fontFamily: 'var(--font-sans)' }}>
                · {manifest.stats.phraseCount} sayings · {manifest.stats.clipCount} takes ·{' '}
                {manifest.stats.sourceVideoCount} videos
              </span>
            )}
          </p>
        </div>

        <div className="header-controls">
          <div className="segmented" role="group" aria-label="Playback Mode">
            <button
              type="button"
              className={playbackMode === 'video' ? 'active' : ''}
              onClick={() => {
                stopAllAudio();
                setPlaybackMode('video');
              }}
            >
              <Video size={14} /> Video + Audio
            </button>
            <button
              type="button"
              className={playbackMode === 'audio' ? 'active' : ''}
              onClick={() => setPlaybackMode('audio')}
            >
              <Volume2 size={14} /> Audio Only
            </button>
          </div>

          <button
            type="button"
            className="btn btn-gold"
            onClick={handleRandomMarco}
            title="Play a random Marco clip (Shortcut: R)"
          >
            <Shuffle size={14} /> Random Marco
          </button>

          <button
            type="button"
            className={`btn ${curateMode ? 'btn-active' : ''}`}
            onClick={() => setCurateMode((m) => !m)}
            title="Compare all variations, star winners, and prune weak takes"
          >
            <SlidersHorizontal size={14} /> {curateMode ? 'Back to Board' : 'Curate / Prune'}
          </button>
        </div>
      </header>

      {error && (
        <div className="curate-banner" style={{ borderColor: '#d95d5d' }}>
          <div>
            <strong>Could not load soundboard manifest:</strong> {error}
          </div>
        </div>
      )}

      {!manifest && !error && (
        <div style={{ padding: '40px 0', color: '#9e988d', textAlign: 'center' }}>
          Loading Marco&apos;s kitchen...
        </div>
      )}

      {manifest && (
        <div className="workspace-layout">
          <VideoStage
            phrase={activePhrase}
            variation={activeVariation}
            playbackMode={playbackMode}
            playToken={playToken}
            isPlaying={isPlaying}
            onPlayingChange={setIsPlaying}
            onReplay={handleReplay}
            onNextVariation={handleNextVariation}
            onOpenDownload={(phrase, variation) => setDownloadTarget({ phrase, variation })}
          />

          <main>
            <div className="toolbar">
              <div className="toolbar-top">
                <div className="search-box">
                  <Search size={16} />
                  <input
                    className="search-input"
                    type="search"
                    placeholder="Search sayings, quotes, or video titles..."
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                  />
                </div>

                <select
                  className="select-pill"
                  value={variationMode}
                  onChange={(e) => setVariationMode(e.target.value as VariationMode)}
                  aria-label="Variation selection mode"
                  title="How clicking a saying chooses among multiple takes"
                >
                  <option value="cycle">Takes: Cycle Each Click</option>
                  <option value="random">Takes: Random Variation</option>
                  <option value="best">Takes: Best Take Only</option>
                </select>

                {playbackMode === 'audio' && (
                  <button
                    type="button"
                    className={`btn btn-sm ${overlapAudio ? 'btn-active' : ''}`}
                    onClick={() => setOverlapAudio((v) => !v)}
                    title="Allow overlapping soundbites when rapidly clicking buttons"
                  >
                    <Layers size={14} /> Overlap: {overlapAudio ? 'On' : 'Off'}
                  </button>
                )}
              </div>

              <div className="category-pills" role="tablist" aria-label="Categories">
                {['All', ...manifest.categories].map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    className={`pill ${category === cat ? 'active' : ''}`}
                    onClick={() => setCategory(cat)}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>

            {curateMode ? (
              <CuratePanel
                phrases={filteredPhrases}
                overrides={overrides}
                activeVariationId={activeVariation?.id ?? null}
                onPlayVariation={triggerPlay}
                onUpdateOverride={handleUpdateOverride}
                onResetOverrides={() => setOverrides({})}
                onExportClipsJson={handleExportClipsJson}
              />
            ) : filteredPhrases.length === 0 ? (
              <div style={{ padding: '48px 16px', textAlign: 'center', color: '#9e988d' }}>
                No Marco sayings match “{search}”.
              </div>
            ) : (
              <div className="soundboard-grid">
                {filteredPhrases.map((phrase) => (
                  <PhraseCard
                    key={phrase.id}
                    phrase={phrase}
                    activeVariationId={activeVariation?.id ?? null}
                    isPlaying={isPlaying}
                    onPlayPhrase={handlePlayPhrase}
                    onPlaySpecificVariation={triggerPlay}
                    onOpenDownload={(p, v) => setDownloadTarget({ phrase: p, variation: v })}
                  />
                ))}
              </div>
            )}
          </main>
        </div>
      )}

      {manifest && (
        <footer className="site-footer">
          <span>
            Tip: Press <kbd>R</kbd> anytime for a random Marco delivery.
          </span>
          <div className="sources-list">
            <span>Sources:</span>
            {manifest.sources.map((src) => (
              <a key={src.id} href={src.url} target="_blank" rel="noreferrer">
                {src.title}
              </a>
            ))}
          </div>
        </footer>
      )}

      {downloadTarget && (
        <DownloadModal
          phrase={downloadTarget.phrase}
          variation={downloadTarget.variation}
          onClose={() => setDownloadTarget(null)}
        />
      )}
    </div>
  );
}
