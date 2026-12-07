import { Bell, Download, Play, Star, Volume2 } from 'lucide-react';
import type { ClipVariation, PhraseGroup } from '../types';

interface PhraseCardProps {
  phrase: PhraseGroup;
  activeVariationId: string | null;
  isPlaying: boolean;
  onPlayPhrase: (phrase: PhraseGroup) => void;
  onPlaySpecificVariation: (phrase: PhraseGroup, variation: ClipVariation) => void;
  onOpenDownload: (phrase: PhraseGroup, variation: ClipVariation) => void;
}

export function PhraseCard({
  phrase,
  activeVariationId,
  isPlaying,
  onPlayPhrase,
  onPlaySpecificVariation,
  onOpenDownload,
}: PhraseCardProps) {
  const activeTake =
    phrase.variations.find((v) => v.id === activeVariationId) ?? phrase.variations[0];
  const isThisCardActive = phrase.variations.some((v) => v.id === activeVariationId);

  return (
    <article className={`phrase-card ${isThisCardActive ? 'active' : ''}`}>
      <button
        type="button"
        className="phrase-card-main"
        onClick={() => onPlayPhrase(phrase)}
        title={`Play "${phrase.label}"`}
      >
        <div className="phrase-thumb-wrap">
          <img
            className="phrase-thumb"
            src={activeTake.media.poster}
            alt={phrase.label}
            loading="lazy"
          />
          <div className="phrase-thumb-overlay">
            <span className="badge">{phrase.category}</span>
            {phrase.variationCount > 1 && (
              <span className="badge badge-gold">{phrase.variationCount} takes</span>
            )}
          </div>
          <span className="play-pill-indicator" aria-hidden="true">
            {isThisCardActive && isPlaying ? <Volume2 size={16} /> : <Play size={16} fill="currentColor" />}
          </span>
        </div>

        <div className="phrase-content">
          <h3 className="phrase-label">“{phrase.label}”</h3>
          <div className="phrase-submeta">
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
              {(activeTake.audioDuration ?? activeTake.duration).toFixed(1)}s
              {activeTake.notificationReady && (
                <span
                  title="Crisp & under 3s — great for phone notifications"
                  style={{ display: 'inline-flex', alignItems: 'center', gap: 2, color: '#ecc474' }}
                >
                  <Bell size={11} /> Tone
                </span>
              )}
            </span>
            <span>Score {phrase.bestQualityScore.toFixed(0)}</span>
          </div>
        </div>
      </button>

      <div className="phrase-footer">
        <div className="take-chips" aria-label="Variations">
          {phrase.variations.slice(0, 6).map((v) => (
            <button
              key={v.id}
              type="button"
              className={`take-chip ${activeVariationId === v.id ? 'active' : ''}`}
              onClick={() => onPlaySpecificVariation(phrase, v)}
              title={`Take #${v.takeNumber} · Score ${v.qualityScore.toFixed(0)} (${v.audioNotes})`}
            >
              {v.status === 'starred' && (
                <Star size={10} fill="currentColor" style={{ marginRight: 2, verticalAlign: -1 }} />
              )}
              #{v.takeNumber}
            </button>
          ))}
          {phrase.variations.length > 6 && (
            <span style={{ fontSize: 11, color: '#9e988d', paddingLeft: 2 }}>
              +{phrase.variations.length - 6}
            </span>
          )}
        </div>

        <button
          type="button"
          className="btn btn-icon"
          onClick={() => onOpenDownload(phrase, activeTake)}
          title="Download MP3, iPhone M4R, or MP4 Video"
          aria-label={`Download ${phrase.label}`}
        >
          <Download size={14} />
        </button>
      </div>
    </article>
  );
}
