import { useEffect, useRef } from 'react';
import {
  Download,
  ExternalLink,
  Flame,
  RotateCcw,
  SkipForward,
  UtensilsCrossed,
} from 'lucide-react';
import type { ClipVariation, PhraseGroup, PlaybackMode } from '../types';
import { FryingPanIcon } from './MarcoIcons';

interface VideoStageProps {
  phrase: PhraseGroup | null;
  variation: ClipVariation | null;
  playbackMode: PlaybackMode;
  playToken: number;
  isPlaying: boolean;
  panTossCount: number;
  panTossToken: number;
  stockPotCount: number;
  serviceRemark: string;
  onPlayingChange: (playing: boolean) => void;
  onReplay: () => void;
  onNextVariation: () => void;
  onOpenDownload: (phrase: PhraseGroup, variation: ClipVariation) => void;
  onThrowPan: () => void;
  onAddStockPot: () => void;
}

export function VideoStage({
  phrase,
  variation,
  playbackMode,
  playToken,
  isPlaying,
  panTossCount,
  panTossToken,
  stockPotCount,
  serviceRemark,
  onPlayingChange,
  onReplay,
  onNextVariation,
  onOpenDownload,
  onThrowPan,
  onAddStockPot,
}: VideoStageProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);

  useEffect(() => {
    const el = videoRef.current;
    if (!el || !variation || playbackMode !== 'video') return;

    el.currentTime = 0;
    const playPromise = el.play();
    if (playPromise) {
      playPromise.catch(() => {
        onPlayingChange(false);
      });
    }
  }, [variation?.id, playToken, playbackMode, onPlayingChange]);

  return (
    <aside className="pass-column" aria-label="The Pass video stage">
      <div className="pass-stage">
        <div className="pass-topbar">
          <span>The Pass</span>
          <span className="pass-mode-note">
            {playbackMode === 'video'
              ? isPlaying
                ? 'Playing video'
                : 'Video and audio'
              : isPlaying
                ? 'Playing audio'
                : 'Audio only'}
          </span>
        </div>

        <div className="pass-screen">
          {panTossToken > 0 && (
            <div key={panTossToken} className="flying-pan active" aria-hidden="true">
              <FryingPanIcon size={54} />
            </div>
          )}

          {!variation || !phrase ? (
            <div className="pass-idle">
              <p className="pass-idle-quote">“The choice is yours.”</p>
              <p className="pass-idle-sub">
                Select any saying on the board to summon Marco at the pass.
              </p>
            </div>
          ) : playbackMode === 'video' ? (
            <>
              <video
                key={variation.id}
                ref={videoRef}
                className="pass-media"
                src={variation.media.video}
                poster={variation.media.poster}
                playsInline
                preload="auto"
                onPlay={() => onPlayingChange(true)}
                onEnded={() => onPlayingChange(false)}
                onPause={() => onPlayingChange(false)}
              />
              <div className="pass-caption">
                <p className="pass-caption-text">“{variation.spokenText}”</p>
              </div>
            </>
          ) : (
            <>
              <img
                className="pass-media"
                src={variation.media.poster}
                alt={phrase.label}
              />
              <div className="pass-caption">
                <p className="pass-caption-text">“{variation.spokenText}”</p>
              </div>
            </>
          )}
        </div>

        {variation && phrase && (
          <div className="pass-details">
            <div className="pass-meta tabular">
              <span>
                Take {variation.takeNumber} of {phrase.variationCount} ·{' '}
                {(variation.audioDuration ?? variation.duration).toFixed(1)}s
                {variation.notificationReady ? ' · Phone tone ready' : ''}
              </span>
              <span>Score {variation.qualityScore.toFixed(0)}</span>
            </div>

            {variation.contextText && (
              <p className="pass-context">“{variation.contextText}”</p>
            )}

            <div className="pass-actions">
              <button type="button" className="btn btn-primary" onClick={onReplay}>
                <RotateCcw size={14} /> Replay
              </button>
              {phrase.variationCount > 1 && (
                <button type="button" className="btn" onClick={onNextVariation}>
                  <SkipForward size={14} /> Next take
                </button>
              )}
              <button
                type="button"
                className="btn"
                onClick={() => onOpenDownload(phrase, variation)}
              >
                <Download size={14} /> Download
              </button>
            </div>

            <a
              className="pass-source tabular"
              href={variation.youtubeUrl}
              target="_blank"
              rel="noreferrer"
              title={variation.videoTitle}
            >
              <ExternalLink size={13} />
              <span>
                {variation.videoTitle} ({Math.floor(variation.start / 60)}:
                {String(Math.floor(variation.start % 60)).padStart(2, '0')})
              </span>
            </a>
          </div>
        )}
      </div>

      <section className="service-strip" aria-label="Kitchen service interactions">
        <h2 className="service-heading">Kitchen service</h2>
        <p className="service-line">{serviceRemark}</p>
        <div className="service-buttons">
          <button type="button" className="btn" onClick={onThrowPan}>
            <UtensilsCrossed size={14} /> Throw pan at Gordon
          </button>
          <button type="button" className="btn" onClick={onAddStockPot}>
            <Flame size={14} /> Add Knorr stock pot
          </button>
        </div>
        {(panTossCount > 0 || stockPotCount > 0) && (
          <div className="service-counters tabular">
            <span>
              Pans thrown at Ramsay: <strong>{panTossCount}</strong>
            </span>
            <span>
              Stock pots in pan: <strong>{stockPotCount}</strong>
            </span>
          </div>
        )}
      </section>
    </aside>
  );
}
