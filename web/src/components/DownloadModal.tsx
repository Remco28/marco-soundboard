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
  return (
    <div className="modal-backdrop" onClick={onClose} role="dialog" aria-modal="true">
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h3 className="modal-title">“{phrase.label}”</h3>
            <div style={{ fontSize: 12.5, color: '#9e988d', marginTop: 3 }}>
              Take #{variation.takeNumber} · {variation.duration.toFixed(1)}s ·{' '}
              {variation.cleanupPreset} audio cleanup
            </div>
          </div>
          <button className="btn btn-icon" onClick={onClose} aria-label="Close">
            <X size={16} />
          </button>
        </div>

        <div className="download-options">
          <a
            className="download-option"
            href={variation.media.audio}
            download={makeFilename(phrase.label, variation.takeNumber, 'mp3')}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Music size={20} color="#d4a853" />
              <div>
                <div className="download-option-title">Audio / Android Notification (.mp3)</div>
                <div className="download-option-desc">
                  Cleaned, loudness-normalized 128k MP3 — works anywhere.
                </div>
              </div>
            </div>
            <Download size={16} />
          </a>

          <a
            className="download-option"
            href={variation.media.ringtone}
            download={makeFilename(phrase.label, variation.takeNumber, 'm4r')}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Smartphone size={20} color="#d4a853" />
              <div>
                <div className="download-option-title">iPhone Ringtone / Text Tone (.m4r)</div>
                <div className="download-option-desc">
                  Ready-to-import iOS notification format (AAC in .m4r).
                </div>
              </div>
            </div>
            <Download size={16} />
          </a>

          <a
            className="download-option"
            href={variation.media.video}
            download={makeFilename(phrase.label, variation.takeNumber, 'mp4')}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <Film size={20} color="#d4a853" />
              <div>
                <div className="download-option-title">Video Clip with Stare (.mp4)</div>
                <div className="download-option-desc">
                  H.264 video paired with cleaned audio — ready to text or post.
                </div>
              </div>
            </div>
            <Download size={16} />
          </a>
        </div>

        <div className="tip-box">
          <strong>Phone tips:</strong> On <strong>Android</strong>, save the <code>.mp3</code> to{' '}
          <code>Notifications/</code> and select it in Sound settings. On <strong>iPhone</strong>,
          drag the <code>.m4r</code> onto your phone in Finder/iTunes (or import via GarageBand →
          Share → Ringtone).
        </div>
      </div>
    </div>
  );
}
