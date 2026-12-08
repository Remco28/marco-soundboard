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
  saveStatus: string;
  onPlayVariation: (phrase: PhraseGroup, variation: ClipVariation) => void;
  onUpdateOverride: (
    clipId: string,
    phraseLabel: string,
    patch: Partial<CurationOverride>
  ) => void;
  onResetOverrides: () => void;
  onExportClipsJson: () => void;
}

const PRESETS: CleanupPreset[] = ['gentle', 'standard', 'kitchen_heavy', 'raw'];

export function CuratePanel({
  phrases,
  overrides,
  activeVariationId,
  saveStatus,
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
    <section aria-label="Local curation studio">
      <div className="curate-bar">
        <div>
          <h2 className="curate-heading">Local curation studio</h2>
          <p className="curate-desc">
            Visible only in local dev mode. Every decision auto-saves directly to
            data/curation_log.json so you or your agent can review and run uv run marco
            apply-curation to publish changes for all users.
          </p>
          <p className="phrase-meta tabular" style={{ margin: '6px 0 0' }}>
            Starred: <strong>{starredCount}</strong> · Keep: <strong>{keepCount}</strong> · Cut:{' '}
            <strong>{cutCount}</strong>
            {saveStatus ? ` · ${saveStatus}` : ''}
          </p>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button type="button" className="btn" onClick={onResetOverrides}>
            <RotateCcw size={14} /> Clear log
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
              const effNote: string = overrides[v.id]?.notes ?? '';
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
                    <input
                      type="text"
                      className="curate-note-input"
                      placeholder="Optional note for agent (e.g. trim start 0.2s, great stare)..."
                      value={effNote}
                      onChange={(e) =>
                        onUpdateOverride(v.id, phrase.label, { notes: e.target.value })
                      }
                      aria-label={`Curation note for ${phrase.label} take ${v.takeNumber}`}
                    />
                  </div>

                  <div className="curate-actions">
                    <select
                      className="select-control"
                      value={effPreset}
                      onChange={(e) =>
                        onUpdateOverride(v.id, phrase.label, {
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
                      onClick={() => onUpdateOverride(v.id, phrase.label, { status: 'starred' })}
                      title="Star as best take"
                    >
                      <Star size={12} fill={effStatus === 'starred' ? 'currentColor' : 'none'} />
                      Best
                    </button>

                    <button
                      type="button"
                      className={`state-btn ${effStatus === 'keep' ? 'keep' : ''}`}
                      onClick={() => onUpdateOverride(v.id, phrase.label, { status: 'keep' })}
                      title="Keep variation"
                    >
                      <Check size={12} /> Keep
                    </button>

                    <button
                      type="button"
                      className={`state-btn ${effStatus === 'cut' ? 'cut' : ''}`}
                      onClick={() => onUpdateOverride(v.id, phrase.label, { status: 'cut' })}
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
