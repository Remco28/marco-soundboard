import { useEffect, useRef } from 'react';
import {
  Download,
  ExternalLink,
  RotateCcw,
  SkipForward,
  Sparkles,
  Volume2,
  Video,
} from 'lucide-react';
import type { ClipVariation, PhraseGroup, PlaybackMode } from '../types';

interface VideoStageProps {
  phrase: PhraseGroup | null;
  variation: ClipVariation | null;
  playbackMode: PlaybackMode;
  playToken: number;
  isPlaying: boolean;
  onPlayingChange: (playing: boolean) => void;
  onReplay: () => void;
  onNextVariation: () => void;
  onOpenDownload: (phrase: PhraseGroup, variation: ClipVariation) => void;
}

export function VideoStage({
  phrase,
  variation,
  playbackMode,
  playToken,
  isPlaying,
  onPlayingChange,
  onReplay,
  onNextVariation,
  onOpenDownload,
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
    <aside className="stage-panel" aria-label="Marco Pierre White Video Stage">
      <div className="stage-header">
        <span className="stage-status-dot">
          <span className={`live-dot ${isPlaying ? 'playing' : ''}`} />
          Marco Cam
        </span>
        <span>
          {playbackMode === 'video' ? (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
              <Video size={13} /> Video + Audio
            </span>
          ) : (
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 5 }}>
              <Volume2 size={13} /> Audio Only
            </span>
          )}
        </span>
      </div>

      <div className="stage-screen">
        {!variation || !phrase ? (
          <div className="stage-empty">
            <Sparkles size={28} color="#d4a853" />
            <p className="stage-empty-quote">“The choice is yours.”</p>
            <span style={{ fontSize: 13 }}>
              Click any saying on the board to summon Marco&apos;s stare.
            </span>
          </div>
        ) : playbackMode === 'video' ? (
          <>
            <video
              key={variation.id}
              ref={videoRef}
              className="stage-video"
              src={variation.media.video}
              poster={variation.media.poster}
              playsInline
              preload="auto"
              onPlay={() => onPlayingChange(true)}
              onEnded={() => onPlayingChange(false)}
              onPause={() => onPlayingChange(false)}
            />
            <div className="stage-caption-overlay">
              <p className="stage-caption-text">“{variation.spokenText}”</p>
            </div>
          </>
        ) : (
          <>
            <img
              className="stage-poster"
              src={variation.media.poster}
              alt={phrase.label}
            />
            <div className="audio-wave-badge">
              <Volume2 size={13} />
              {isPlaying ? 'Playing Audio' : 'Audio Mode'}
            </div>
            <div className="stage-caption-overlay">
              <p className="stage-caption-text">“{variation.spokenText}”</p>
            </div>
          </>
        )}
      </div>

      {variation && phrase && (
        <div className="stage-body">
          <div className="stage-meta-row">
            <span>
              <strong style={{ color: '#ecc474' }}>
                Take #{variation.takeNumber}
              </strong>{' '}
              of {phrase.variationCount} · {variation.duration.toFixed(1)}s
            </span>
            <span>
              Score <strong>{variation.qualityScore.toFixed(0)}</strong> ·{' '}
              {variation.cleanupPreset}
            </span>
          </div>

          {variation.contextText && (
            <p className="stage-context">“{variation.contextText}”</p>
          )}

          <div className="stage-actions">
            <button className="btn btn-gold btn-sm" onClick={onReplay}>
              <RotateCcw size={14} /> Replay
            </button>
            {phrase.variationCount > 1 && (
              <button className="btn btn-sm" onClick={onNextVariation}>
                <SkipForward size={14} /> Next Take
              </button>
            )}
            <button
              className="btn btn-sm"
              onClick={() => onOpenDownload(phrase, variation)}
            >
              <Download size={14} /> Download
            </button>
          </div>

          <a
            className="stage-source-link"
            href={variation.youtubeUrl}
            target="_blank"
            rel="noreferrer"
            title={variation.videoTitle}
          >
            <ExternalLink size={12} />
            <span>
              {variation.videoTitle} ({Math.floor(variation.start / 60)}:
              {String(Math.floor(variation.start % 60)).padStart(2, '0')})
            </span>
          </a>
        </div>
      )}
    </aside>
  );
}
