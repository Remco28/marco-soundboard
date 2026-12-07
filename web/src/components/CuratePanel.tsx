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
    <section aria-label="Curate and Prune Studio">
      <div className="curate-banner">
        <div>
          <strong style={{ fontSize: 15, color: '#ecc474' }}>
            Audition &amp; Prune Studio
          </strong>
          <div style={{ fontSize: 13, color: '#cbc4b8', marginTop: 4 }}>
            Compare every take side-by-side, star the best deliveries, mark weak takes as{' '}
            <strong>Cut</strong>, or tweak audio cleanup presets. Then download{' '}
            <code>clips.json</code>, replace <code>data/clips.json</code>, and run{' '}
            <code>uv run marco export</code>.
          </div>
          <div style={{ fontSize: 12, color: '#9e988d', marginTop: 6 }}>
            ★ Starred: <strong>{starredCount}</strong> · Keep: <strong>{keepCount}</strong> · Cut:{' '}
            <strong>{cutCount}</strong>
          </div>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn btn-sm" onClick={onResetOverrides}>
            <RotateCcw size={14} /> Reset Local Edits
          </button>
          <button type="button" className="btn btn-gold btn-sm" onClick={onExportClipsJson}>
            <Download size={14} /> Download Updated clips.json
          </button>
        </div>
      </div>

      <div className="curate-list">
        {phrases.map((phrase) => (
          <div key={phrase.id} className="curate-group">
            <div className="curate-group-header">
              <div>
                <h3 className="curate-group-title">“{phrase.label}”</h3>
                <span style={{ fontSize: 12, color: '#9e988d' }}>
                  {phrase.category} · {phrase.variationCount} variation
                  {phrase.variationCount === 1 ? '' : 's'}
                </span>
              </div>
              <span className="badge badge-gold">
                Top Score {phrase.bestQualityScore.toFixed(0)}
              </span>
            </div>

            {phrase.variations.map((v) => {
              const effStatus: ClipStatus = overrides[v.id]?.status ?? v.status;
              const effPreset: CleanupPreset = overrides[v.id]?.cleanupPreset ?? v.cleanupPreset;
              const isCurrent = activeVariationId === v.id;

              return (
                <div
                  key={v.id}
                  className={`curate-take-row ${effStatus === 'cut' ? 'cut' : ''} ${
                    isCurrent ? 'playing' : ''
                  }`}
                >
                  <button
                    type="button"
                    className="btn btn-gold btn-sm"
                    onClick={() => onPlayVariation(phrase, v)}
                  >
                    <Play size={13} fill="currentColor" /> Take #{v.takeNumber}
                  </button>

                  <div style={{ minWidth: 0 }}>
                    <div style={{ fontSize: 13.5, fontWeight: 500 }}>
                      “{v.spokenText}”{' '}
                      <span style={{ color: '#9e988d', fontSize: 12 }}>
                        ({(v.audioDuration ?? v.duration).toFixed(1)}s audio / {v.duration.toFixed(1)}s video · Score{' '}
                        {v.qualityScore.toFixed(0)})
                      </span>
                    </div>
                    {v.audit && (
                      <div style={{ fontSize: 11.5, color: '#cbc4b8', marginTop: 2 }}>
                        Clarity <strong>{v.audit.clarity.toFixed(0)}</strong> · Loop{' '}
                        <strong>{v.audit.loopability.toFixed(0)}</strong> · Meme{' '}
                        <strong>{v.audit.memeability.toFixed(0)}</strong> · Visual{' '}
                        <strong>{v.audit.visual.toFixed(0)}</strong>
                        {v.audit.issues.length > 0 && (
                          <span style={{ color: '#e8a85a' }}>
                            {' '}
                            · {v.audit.issues.join(', ')}
                          </span>
                        )}
                      </div>
                    )}
                    <div
                      style={{
                        fontSize: 12,
                        color: '#9e988d',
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

                  <div className="curate-controls">
                    <select
                      className="select-pill"
                      style={{ padding: '4px 8px', fontSize: 12 }}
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
                      className={`status-btn ${effStatus === 'starred' ? 'starred' : ''}`}
                      onClick={() => onUpdateOverride(v.id, { status: 'starred' })}
                      title="Star as best take"
                    >
                      <Star size={12} fill={effStatus === 'starred' ? 'currentColor' : 'none'} />
                      Best
                    </button>

                    <button
                      type="button"
                      className={`status-btn ${effStatus === 'keep' ? 'keep' : ''}`}
                      onClick={() => onUpdateOverride(v.id, { status: 'keep' })}
                      title="Keep variation"
                    >
                      <Check size={12} /> Keep
                    </button>

                    <button
                      type="button"
                      className={`status-btn ${effStatus === 'cut' ? 'cut' : ''}`}
                      onClick={() => onUpdateOverride(v.id, { status: 'cut' })}
                      title="Cut (prune from board)"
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
