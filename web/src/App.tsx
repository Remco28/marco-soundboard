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
import { MarcoCodeSection } from './components/MarcoCodeSection';
import { MichelinStarIcon } from './components/MarcoIcons';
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

// Local-only curation mode: completely hidden on public GitHub Pages builds
const IS_LOCAL_DEV = import.meta.env.DEV;

interface LocalCurationEntry extends CurationOverride {
  phraseLabel?: string;
  updatedAt?: string;
}

const PAN_QUIPS = [
  'I did not make Gordon Ramsay cry. He made himself cry. That was his choice.',
  'If you cannot fry an onion, how can you begin to cook?',
  'There is nothing worse than meanness in the world of gastronomy.',
  'No technical ability required. Just a little bit of understanding.',
  'Touch every dish with your eyes. Think about the job in hand.',
];

export default function App() {
  const [manifest, setManifest] = useState<SoundboardManifest | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [scrolled, setScrolled] = useState<boolean>(false);

  // Pure Marco interactive lore state
  const [starsReturned, setStarsReturned] = useState<boolean>(false);
  const [panTossCount, setPanTossCount] = useState<number>(0);
  const [panTossToken, setPanTossToken] = useState<number>(0);
  const [serviceRemark, setServiceRemark] = useState<string>(
    'Three Michelin stars earned at thirty-three. Click the stars above to hand them back.'
  );

  // Playback settings
  const [playbackMode, setPlaybackMode] = useState<PlaybackMode>('video');
  const [variationMode, setVariationMode] = useState<VariationMode>('cycle');
  const [overlapAudio, setOverlapAudio] = useState<boolean>(false);

  // Active selection
  const [activePhrase, setActivePhrase] = useState<PhraseGroup | null>(null);
  const [activeVariation, setActiveVariation] = useState<ClipVariation | null>(null);
  const [playToken, setPlayToken] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);

  // Filters & local-only curate state
  const [search, setSearch] = useState<string>('');
  const [category, setCategory] = useState<string>('All');
  const [curateMode, setCurateMode] = useState<boolean>(false);
  const [overrides, setOverrides] = useState<Record<string, LocalCurationEntry>>({});
  const [saveStatus, setSaveStatus] = useState<string>('');
  const [downloadTarget, setDownloadTarget] = useState<{
    phrase: PhraseGroup;
    variation: ClipVariation;
  } | null>(null);

  const cycleIndexRef = useRef<Record<string, number>>({});
  const activeAudiosRef = useRef<Set<HTMLAudioElement>>(new Set());
  const saveTimerRef = useRef<number | null>(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    fetch('./data/soundboard.json')
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json() as Promise<SoundboardManifest>;
      })
      .then((data) => setManifest(data))
      .catch((err: unknown) => {
        setError(
          err instanceof Error
            ? err.message
            : 'Failed to load soundboard data. Run uv run marco export first.'
        );
      });
  }, []);

  // Load existing local curation log on startup (local dev only)
  useEffect(() => {
    if (!IS_LOCAL_DEV) return;
    fetch('/__local/curation')
      .then((res) => (res.ok ? res.json() : null))
      .then((data: { entries?: Record<string, LocalCurationEntry> } | null) => {
        if (data && data.entries) {
          setOverrides(data.entries);
          const count = Object.keys(data.entries).length;
          if (count > 0) {
            setSaveStatus(`Loaded ${count} saved edits from data/curation_log.json`);
          }
        }
      })
      .catch(() => {
        // Ignore if dev middleware unavailable
      });
  }, []);

  const persistLocalCuration = useCallback((nextEntries: Record<string, LocalCurationEntry>) => {
    if (!IS_LOCAL_DEV) return;
    if (saveTimerRef.current) {
      window.clearTimeout(saveTimerRef.current);
    }
    setSaveStatus('Saving to data/curation_log.json...');
    saveTimerRef.current = window.setTimeout(() => {
      const payload = {
        updatedAt: new Date().toISOString(),
        instructions:
          'Edited locally via Curate studio. Run `uv run marco apply-curation` to apply to data/clips.json and re-export.',
        entries: nextEntries,
      };
      fetch('/__local/curation', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
        .then((res) => {
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          setSaveStatus(
            `Saved ${Object.keys(nextEntries).length} decisions to data/curation_log.json`
          );
        })
        .catch(() => {
          setSaveStatus('Could not write data/curation_log.json');
        });
    }, 180);
  }, []);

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

  const playFromIds = useCallback(
    (preferredIds: string[]) => {
      if (!manifest || manifest.phrases.length === 0) return;
      const pool = manifest.phrases.filter((p) => preferredIds.includes(p.id));
      const list = pool.length > 0 ? pool : manifest.phrases;
      const chosen = list[Math.floor(Math.random() * list.length)];
      handlePlayPhrase(chosen);
    },
    [manifest, handlePlayPhrase]
  );

  const handleToggleStars = useCallback(() => {
    setStarsReturned((prev) => {
      const next = !prev;
      if (next) {
        setServiceRemark(
          'December 1999: all three Michelin stars handed back. Cooking for yourself now.'
        );
        playFromIds(['think-about-it', 'its-your-choice', 'its-as-simple-as-that']);
      } else {
        setServiceRemark(
          'Three Michelin stars reclaimed at The Oak Room. Back on the solid top.'
        );
        playFromIds(['perfection-little-things', 'and-there-we-have-it']);
      }
      return next;
    });
  }, [playFromIds]);

  const handleThrowPan = useCallback(() => {
    setPanTossCount((c) => {
      const next = c + 1;
      setServiceRemark(PAN_QUIPS[(next - 1) % PAN_QUIPS.length]);
      return next;
    });
    setPanTossToken((t) => t + 1);
    playFromIds([
      'think-about-it',
      'dont-be-mean',
      'think-about-the-job-at-hand',
      'its-as-simple-as-that',
      'season-to-the-max',
    ]);
  }, [playFromIds]);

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

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (downloadTarget) return;
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
      if (e.key.toLowerCase() === 'r' && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault();
        handleRandomMarco();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [handleRandomMarco, downloadTarget]);

  const handleUpdateOverride = useCallback(
    (clipId: string, phraseLabel: string, patch: Partial<CurationOverride>) => {
      setOverrides((prev) => {
        const next: Record<string, LocalCurationEntry> = {
          ...prev,
          [clipId]: {
            ...prev[clipId],
            ...patch,
            phraseLabel,
            updatedAt: new Date().toISOString(),
          },
        };
        persistLocalCuration(next);
        return next;
      });
    },
    [persistLocalCuration]
  );

  const handleResetOverrides = useCallback(() => {
    setOverrides({});
    persistLocalCuration({});
  }, [persistLocalCuration]);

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
        'Exported from Marco Soundboard Local Curation Studio. Place at data/clips.json and run uv run marco export.',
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
    <>
      <header className={`masthead ${scrolled ? 'scrolled' : ''}`}>
        <div className="masthead-inner">
          <div className="wordmark-group">
            <h1 className="wordmark">Marco Pierre White</h1>
            <button
              type="button"
              className={`michelin-btn ${starsReturned ? 'returned' : ''}`}
              onClick={handleToggleStars}
              title={
                starsReturned
                  ? 'Click to reclaim the 3 Michelin stars'
                  : 'Click to hand back the 3 Michelin stars (1999)'
              }
            >
              <span className="michelin-stars">
                <MichelinStarIcon filled={!starsReturned} />
                <MichelinStarIcon filled={!starsReturned} />
                <MichelinStarIcon filled={!starsReturned} />
              </span>
              <span>{starsReturned ? 'Stars returned' : '3 stars'}</span>
            </button>
          </div>

          <div className="nav-controls">
            <div className="segmented" role="group" aria-label="Playback mode">
              <button
                type="button"
                className={playbackMode === 'video' ? 'active' : ''}
                onClick={() => {
                  stopAllAudio();
                  setPlaybackMode('video');
                }}
              >
                <Video size={14} /> Video
              </button>
              <button
                type="button"
                className={playbackMode === 'audio' ? 'active' : ''}
                onClick={() => setPlaybackMode('audio')}
              >
                <Volume2 size={14} /> Audio
              </button>
            </div>

            {IS_LOCAL_DEV && (
              <button
                type="button"
                className={`btn ${curateMode ? 'btn-active' : ''}`}
                onClick={() => setCurateMode((m) => !m)}
              >
                <SlidersHorizontal size={14} /> {curateMode ? 'Board' : 'Curate (local)'}
              </button>
            )}

            <button
              type="button"
              className="btn btn-primary"
              onClick={handleRandomMarco}
              title="Play a random Marco clip (Shortcut: R)"
            >
              <Shuffle size={14} /> Random Marco
            </button>
          </div>
        </div>
      </header>

      <div className="page-shell">
        {starsReturned && (
          <div className="stars-notice" role="status">
            <span>
              Three Michelin stars returned (1999). You are no longer being judged by inspectors who
              know less than you.
            </span>
            <button type="button" className="btn" onClick={handleToggleStars}>
              Reclaim stars
            </button>
          </div>
        )}

        {error && (
          <div className="stars-notice" role="alert">
            <span>Could not load soundboard manifest: {error}</span>
          </div>
        )}

        {!manifest && !error && (
          <div style={{ padding: '48px 0', color: '#52545a', textAlign: 'center' }}>
            Preparing the solid top...
          </div>
        )}

        {manifest && (
          <>
            <div className="workspace-grid">
              <VideoStage
                phrase={activePhrase}
                variation={activeVariation}
                playbackMode={playbackMode}
                playToken={playToken}
                isPlaying={isPlaying}
                panTossCount={panTossCount}
                panTossToken={panTossToken}
                serviceRemark={serviceRemark}
                onPlayingChange={setIsPlaying}
                onReplay={handleReplay}
                onNextVariation={handleNextVariation}
                onOpenDownload={(phrase, variation) => setDownloadTarget({ phrase, variation })}
                onThrowPan={handleThrowPan}
              />

              <main className="board-column">
                <div className="board-intro">
                  <h2 className="board-heading">Soundboard menu</h2>
                  <p className="board-summary tabular">
                    {manifest.stats.phraseCount} sayings · {manifest.stats.clipCount} curated takes
                    · {manifest.stats.sourceVideoCount} videos
                  </p>
                </div>

                <div className="toolbar">
                  <div className="toolbar-row">
                    <div className="search-wrap">
                      <Search size={16} />
                      <input
                        className="search-input"
                        type="search"
                        placeholder="Search sayings, quotes, or videos..."
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                      />
                    </div>

                    <select
                      className="select-control"
                      value={variationMode}
                      onChange={(e) => setVariationMode(e.target.value as VariationMode)}
                      aria-label="Variation selection mode"
                    >
                      <option value="cycle">Takes: cycle each click</option>
                      <option value="random">Takes: random take</option>
                      <option value="best">Takes: best take only</option>
                    </select>

                    {playbackMode === 'audio' && (
                      <button
                        type="button"
                        className={`btn ${overlapAudio ? 'btn-active' : ''}`}
                        onClick={() => setOverlapAudio((v) => !v)}
                        title="Allow overlapping soundbites when rapidly clicking buttons"
                      >
                        <Layers size={14} /> Overlap {overlapAudio ? 'on' : 'off'}
                      </button>
                    )}
                  </div>

                  <div className="course-tabs" role="tablist" aria-label="Courses">
                    {['All', ...manifest.categories].map((cat) => (
                      <button
                        key={cat}
                        type="button"
                        className={`course-tab ${category === cat ? 'active' : ''}`}
                        onClick={() => setCategory(cat)}
                      >
                        {cat === 'All' ? 'All courses' : cat}
                      </button>
                    ))}
                  </div>
                </div>

                {IS_LOCAL_DEV && curateMode ? (
                  <CuratePanel
                    phrases={filteredPhrases}
                    overrides={overrides}
                    activeVariationId={activeVariation?.id ?? null}
                    saveStatus={saveStatus}
                    onPlayVariation={triggerPlay}
                    onUpdateOverride={handleUpdateOverride}
                    onResetOverrides={handleResetOverrides}
                    onExportClipsJson={handleExportClipsJson}
                  />
                ) : filteredPhrases.length === 0 ? (
                  <div style={{ padding: '48px 16px', textAlign: 'center', color: '#52545a' }}>
                    No sayings match “{search}”.
                  </div>
                ) : (
                  <div className="phrase-grid">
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

            {!(IS_LOCAL_DEV && curateMode) && (
              <MarcoCodeSection phrases={manifest.phrases} onPlayPhrase={handlePlayPhrase} />
            )}

            <footer className="site-footer">
              <span>Press R anywhere for a random Marco delivery.</span>
              <div className="sources-links">
                <span>Sources:</span>
                {manifest.sources.map((src) => (
                  <a key={src.id} href={src.url} target="_blank" rel="noreferrer">
                    {src.title}
                  </a>
                ))}
              </div>
            </footer>
          </>
        )}
      </div>

      {downloadTarget && (
        <DownloadModal
          phrase={downloadTarget.phrase}
          variation={downloadTarget.variation}
          onClose={() => setDownloadTarget(null)}
        />
      )}
    </>
  );
}
