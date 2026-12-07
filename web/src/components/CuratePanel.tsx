import { Check, Download, Play, RotateCcw, Star, Trash2 } from 'lucide-react';
import type {
  CleanupPreset,
  ClipStatus,
  ClipVariation,
  CurationOverride,
  PhraseGroup,
} from '../types';

interface CuratePanelProps {
  phrases: PhraseGroup[];
  overrides: Record<string, CurationOverride>;
  activeVariationId: string | null;
  onPlayVariation: (phrase: PhraseGroup, variation: ClipVariation) => void;
  onUpdateOverride: (clipId: string, patch: Partial<CurationOverride>) => void;
  onResetOverrides: () => void;
  onExportClipsJson: () => void;
}

const PRESETS: CleanupPreset[] = ['gentle', 'standard', 'kitchen_heavy', 'raw'];

export function CuratePanel({
  phrases,
  overrides,
  activeVariationId,
  onPlayVariation,
  onUpdateOverride,
  onResetOverrides,
  onExportClipsJson,
}: CuratePanelProps) {
  let starredCount = 0;
  let keepCount = 0;
  let cutCount = 0;

  for (const p of phrases) {
    for (const v of p.variations) {
      const st = overrides[v.id]?.status ?? v.status;
      if (st === 'starred') starredCount += 1;
      else if (st === 'cut') cutCount += 1;
      else keepCount += 1;
    }
  }

  return (
    <section aria-label="Audition and prune studio">
      <div className="curate-bar">
        <div>
          <h2 className="curate-heading">Audition and prune studio</h2>
          <p className="curate-desc">
            Compare takes side by side, star the strongest deliveries, mark weak takes as Cut, or
            switch audio cleanup presets. Export clips.json, place it at data/clips.json, and run
            uv run marco export.
          </p>
          <p className="phrase-meta tabular" style={{ margin: '6px 0 0' }}>
            Starred: <strong>{starredCount}</strong> · Keep: <strong>{keepCount}</strong> · Cut:{' '}
            <strong>{cutCount}</strong>
          </p>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn" onClick={onResetOverrides}>
            <RotateCcw size={14} /> Reset local edits
          </button>
          <button type="button" className="btn btn-primary" onClick={onExportClipsJson}>
            <Download size={14} /> Download clips.json
          </button>
        </div>
      </div>

      <div className="curate-groups">
        {phrases.map((phrase) => (
          <div key={phrase.id} className="curate-group">
            <div className="curate-group-head">
              <div>
                <h3 className="curate-group-title">“{phrase.label}”</h3>
                <span className="phrase-meta tabular">
                  {phrase.category} · {phrase.variationCount}{' '}
                  {phrase.variationCount === 1 ? 'active take' : 'active takes'}
                  {phrase.reserveCount ? ` · ${phrase.reserveCount} in reserve` : ''}
                </span>
              </div>
              <span className="phrase-meta tabular">
                Top score <strong>{phrase.bestQualityScore.toFixed(0)}</strong>
              </span>
            </div>

            {phrase.variations.map((v) => {
              const effStatus: ClipStatus = overrides[v.id]?.status ?? v.status;
              const effPreset: CleanupPreset = overrides[v.id]?.cleanupPreset ?? v.cleanupPreset;
              const isCurrent = activeVariationId === v.id;

              return (
                <div
                  key={v.id}
                  className={`curate-row ${effStatus === 'cut' ? 'cut' : ''} ${
                    isCurrent ? 'playing' : ''
                  }`}
                >
                  <button
                    type="button"
                    className="btn btn-primary"
                    onClick={() => onPlayVariation(phrase, v)}
                  >
                    <Play size={13} fill="currentColor" /> Take {v.takeNumber}
                  </button>

                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontWeight: 600 }}>
                      “{v.spokenText}”{' '}
                      <span className="phrase-meta tabular" style={{ fontWeight: 400 }}>
                        ({(v.audioDuration ?? v.duration).toFixed(1)}s audio /{' '}
                        {v.duration.toFixed(1)}s video · Score {v.qualityScore.toFixed(0)})
                      </span>
                    </div>
                    {v.audit && (
                      <div className="phrase-meta tabular" style={{ marginTop: 2 }}>
                        Clarity {v.audit.clarity.toFixed(0)} · Loop{' '}
                        {v.audit.loopability.toFixed(0)} · Meme {v.audit.memeability.toFixed(0)} ·
                        Visual {v.audit.visual.toFixed(0)}
                        {v.audit.issues.length > 0 ? ` · ${v.audit.issues.join(', ')}` : ''}
                      </div>
                    )}
                    <div
                      className="phrase-meta"
                      style={{
                        marginTop: 2,
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                      }}
                      title={v.contextText}
                    >
                      {v.audioNotes} · {v.videoTitle}
                    </div>
                  </div>

                  <div className="curate-actions">
                    <select
                      className="select-control"
                      value={effPreset}
                      onChange={(e) =>
                        onUpdateOverride(v.id, {
                          cleanupPreset: e.target.value as CleanupPreset,
                        })
                      }
                      aria-label="Audio cleanup preset"
                    >
                      {PRESETS.map((p) => (
                        <option key={p} value={p}>
                          {p}
                        </option>
                      ))}
                    </select>

                    <button
                      type="button"
                      className={`state-btn ${effStatus === 'starred' ? 'starred' : ''}`}
                      onClick={() => onUpdateOverride(v.id, { status: 'starred' })}
                      title="Star as best take"
                    >
                      <Star size={12} fill={effStatus === 'starred' ? 'currentColor' : 'none'} />
                      Best
                    </button>

                    <button
                      type="button"
                      className={`state-btn ${effStatus === 'keep' ? 'keep' : ''}`}
                      onClick={() => onUpdateOverride(v.id, { status: 'keep' })}
                      title="Keep variation"
                    >
                      <Check size={12} /> Keep
                    </button>

                    <button
                      type="button"
                      className={`state-btn ${effStatus === 'cut' ? 'cut' : ''}`}
                      onClick={() => onUpdateOverride(v.id, { status: 'cut' })}
                      title="Cut from board"
                    >
                      <Trash2 size={12} /> Cut
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </section>
  );
}
