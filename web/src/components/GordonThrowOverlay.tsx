import { FryingPanIcon } from './MarcoIcons';

interface GordonThrowOverlayProps {
  tossToken: number;
  tossCount: number;
}

const RAMSAY_REACTIONS = [
  'YES, CHEF!',
  'I AM NOT CRYING!',
  'IT IS RAW!',
  'SORRY, MARCO!',
  'DONKEY!',
];

/** Stylized cartoon/editorial Gordon Ramsay SVG with spiky blond hair, furrowed brow, chef coat, and teardrops */
function GordonRamsaySvg() {
  return (
    <svg
      width="112"
      height="126"
      viewBox="0 0 112 126"
      fill="none"
      aria-hidden="true"
    >
      {/* White double-breasted chef jacket */}
      <path
        d="M18 124 C20 96 34 86 56 86 C78 86 92 96 94 124 Z"
        fill="#fafaf8"
        stroke="#111214"
        strokeWidth="3"
        strokeLinejoin="round"
      />
      {/* Red neckerchief / collar accent */}
      <path
        d="M42 86 L56 97 L70 86"
        fill="#b81d24"
        stroke="#111214"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      {/* Jacket buttons */}
      <circle cx="48" cy="107" r="2.3" fill="#111214" />
      <circle cx="64" cy="107" r="2.3" fill="#111214" />
      <circle cx="48" cy="117" r="2.3" fill="#111214" />
      <circle cx="64" cy="117" r="2.3" fill="#111214" />

      {/* Neck */}
      <rect x="47" y="75" width="18" height="14" rx="5" fill="#f3cbb1" stroke="#111214" strokeWidth="2.5" />

      {/* Ears */}
      <ellipse cx="26" cy="56" rx="5.5" ry="7.5" fill="#f3cbb1" stroke="#111214" strokeWidth="2.5" />
      <ellipse cx="86" cy="56" rx="5.5" ry="7.5" fill="#f3cbb1" stroke="#111214" strokeWidth="2.5" />

      {/* Head */}
      <rect
        x="28"
        y="26"
        width="56"
        height="54"
        rx="22"
        fill="#f7d3ba"
        stroke="#111214"
        strokeWidth="3"
      />

      {/* Signature spiky blond hair */}
      <path
        d="M25 46 C22 29 31 15 44 18 L48 8 L58 17 L68 7 L72 19 C83 18 91 31 87 46 C83 36 74 31 56 31 C38 31 29 36 25 46 Z"
        fill="#e9c86b"
        stroke="#111214"
        strokeWidth="2.8"
        strokeLinejoin="round"
      />

      {/* Iconic deep Gordon Ramsay forehead creases */}
      <path d="M40 38 Q56 35 72 38" stroke="#c08866" strokeWidth="2" strokeLinecap="round" />
      <path d="M43 43 Q56 41 69 43" stroke="#c08866" strokeWidth="1.8" strokeLinecap="round" />

      {/* Furrowed angry/wincing eyebrows */}
      <path d="M36 48 L49 52" stroke="#111214" strokeWidth="3" strokeLinecap="round" />
      <path d="M76 48 L63 52" stroke="#111214" strokeWidth="3" strokeLinecap="round" />

      {/* Wincing eyes (> <) on pan impact */}
      <path d="M39 54 L46 57 L39 60" stroke="#111214" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M73 54 L66 57 L73 60" stroke="#111214" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />

      {/* Nose */}
      <path d="M56 54 L53 63 L59 63" stroke="#111214" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />

      {/* Shouting mouth */}
      <path
        d="M44 71 Q56 64 68 71 Q56 79 44 71 Z"
        fill="#b81d24"
        stroke="#111214"
        strokeWidth="2.4"
        strokeLinejoin="round"
      />
      <path d="M48 70 H64" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" />

      {/* Two dramatic teardrops */}
      <path
        className="gordon-tear"
        d="M39 63 C39 63 35 69 35 71.5 A4 4 0 0 0 43 71.5 C43 69 39 63 39 63 Z"
        fill="#4ea8de"
        stroke="#111214"
        strokeWidth="1.5"
      />
      <path
        className="gordon-tear"
        d="M73 63 C73 63 69 69 69 71.5 A4 4 0 0 0 77 71.5 C77 69 73 63 73 63 Z"
        fill="#4ea8de"
        stroke="#111214"
        strokeWidth="1.5"
      />
    </svg>
  );
}

export function GordonThrowOverlay({ tossToken, tossCount }: GordonThrowOverlayProps) {
  if (tossToken <= 0) return null;
  const reaction = RAMSAY_REACTIONS[(Math.max(1, tossCount) - 1) % RAMSAY_REACTIONS.length];

  return (
    <div key={tossToken} className="gordon-stage-fx" aria-hidden="true">
      <div className="gordon-actor">
        <div className="gordon-speech">{reaction}</div>
        <div className="gordon-impact">CLANG!</div>
        <GordonRamsaySvg />
      </div>
      <div className="flying-pan-arc">
        <FryingPanIcon size={60} />
      </div>
    </div>
  );
}
