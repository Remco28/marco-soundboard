import { useEffect } from 'react';
import { Download, Film, Music, Smartphone, X } from 'lucide-react';
import type { ClipVariation, PhraseGroup } from '../types';

interface DownloadModalProps {
  phrase: PhraseGroup;
  variation: ClipVariation;
  onClose: () => void;
}

function makeFilename(label: string, take: number, ext: string): string {
  const slug = label
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 42);
  return `marco-${slug}-take${take}.${ext}`;
}

export function DownloadModal({ phrase, variation, onClose }: DownloadModalProps) {
  const dur = (variation.audioDuration ?? variation.duration).toFixed(1);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="download-modal-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <div>
            <h3 id="download-modal-title" className="modal-title">“{phrase.label}”</h3>
            <div className="phrase-meta tabular">
              Take {variation.takeNumber} · {dur}s · {variation.cleanupPreset} audio cleanup
            </div>
          </div>
          <button type="button" className="btn btn-ghost" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>

        <div className="download-list">
          <a
            className="download-row"
            href={variation.media.audio}
            download={makeFilename(phrase.label, variation.takeNumber, 'mp3')}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Music size={18} color="var(--accent)" />
              <div>
                <div className="download-title">Audio and Android notification (.mp3)</div>
                <div className="download-sub">
                  Cleaned and loudness-normalized 128k MP3 for any device.
                </div>
              </div>
            </div>
            <Download size={16} />
          </a>

          <a
            className="download-row"
            href={variation.media.ringtone}
            download={makeFilename(phrase.label, variation.takeNumber, 'm4r')}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Smartphone size={18} color="var(--accent)" />
              <div>
                <div className="download-title">iPhone ringtone and text tone (.m4r)</div>
                <div className="download-sub">
                  Ready-to-import iOS notification format (AAC in .m4r).
                </div>
              </div>
            </div>
            <Download size={16} />
          </a>

          <a
            className="download-row"
            href={variation.media.video}
            download={makeFilename(phrase.label, variation.takeNumber, 'mp4')}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Film size={18} color="var(--accent)" />
              <div>
                <div className="download-title">Video clip with stare (.mp4)</div>
                <div className="download-sub">
                  H.264 video paired with cleaned audio and silent stare finish.
                </div>
              </div>
            </div>
            <Download size={16} />
          </a>
        </div>

        <p className="phone-note">
          On Android, save the .mp3 file to your Notifications folder and select it in Sound
          settings. On iPhone, drag the .m4r file onto your device in Finder or import it via
          GarageBand.
        </p>
      </div>
    </div>
  );
}
