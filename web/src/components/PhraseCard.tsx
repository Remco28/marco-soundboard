import { Download } from 'lucide-react';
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
  const isThisActive = phrase.variations.some((v) => v.id === activeVariationId);
  const dur = (activeTake.audioDuration ?? activeTake.duration).toFixed(1);

  return (
    <article className={`phrase-tile ${isThisActive && isPlaying ? 'playing' : ''}`}>
      <button
        type="button"
        className="phrase-trigger"
        onClick={() => onPlayPhrase(phrase)}
        title={`Play "${phrase.label}"`}
      >
        <div className="phrase-frame">
          <img
            className="phrase-img"
            src={activeTake.media.poster}
            alt={phrase.label}
            loading="lazy"
          />
        </div>

        <div className="phrase-copy">
          <h3 className="phrase-quote">“{phrase.label}”</h3>
          <div className="phrase-meta tabular">
            {phrase.category} · {phrase.variationCount}{' '}
            {phrase.variationCount === 1 ? 'take' : 'takes'} · {dur}s
            {activeTake.notificationReady && (
              <>
                {' · '}
                <span className="tone-text">Tone ready</span>
              </>
            )}
          </div>
        </div>
      </button>

      <div className="phrase-controls">
        <div className="take-strip tabular" aria-label="Variations">
          {phrase.variations.map((v) => (
            <button
              key={v.id}
              type="button"
              className={`take-btn ${activeVariationId === v.id ? 'active' : ''}`}
              onClick={() => onPlaySpecificVariation(phrase, v)}
              title={`Take ${v.takeNumber} (Score ${v.qualityScore.toFixed(0)})`}
            >
              {v.takeNumber}
            </button>
          ))}
        </div>

        <button
          type="button"
          className="btn btn-ghost"
          onClick={() => onOpenDownload(phrase, activeTake)}
          aria-label={`Download ${phrase.label}`}
        >
          <Download size={14} /> Save
        </button>
      </div>
    </article>
  );
}
