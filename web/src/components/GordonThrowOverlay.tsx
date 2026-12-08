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

export function GordonThrowOverlay({ tossToken, tossCount }: GordonThrowOverlayProps) {
  if (tossToken <= 0) return null;
  const reaction = RAMSAY_REACTIONS[(Math.max(1, tossCount) - 1) % RAMSAY_REACTIONS.length];

  return (
    <div key={tossToken} className="gordon-stage-fx" aria-hidden="true">
      <div className="gordon-actor">
        <div className="gordon-portrait-wrap">
          <img
            src="./images/gordon-ramsay.png"
            alt=""
            className="gordon-portrait-img"
            width={112}
            height={181}
          />
          {/* Two comic teardrops rolling from Gordon's eyes right after pan impact */}
          <svg
            className="gordon-tears-overlay"
            viewBox="0 0 112 181"
            fill="none"
            aria-hidden="true"
          >
            <path
              className="gordon-tear"
              d="M40 52 C40 52 35 60 35 63.5 A5 5 0 0 0 45 63.5 C45 60 40 52 40 52 Z"
              fill="#4ea8de"
              stroke="#111214"
              strokeWidth="1.8"
            />
            <path
              className="gordon-tear"
              d="M66 56 C66 56 61 64 61 67.5 A5 5 0 0 0 71 67.5 C71 64 66 56 66 56 Z"
              fill="#4ea8de"
              stroke="#111214"
              strokeWidth="1.8"
            />
          </svg>
        </div>
        <div className="gordon-speech">{reaction}</div>
        <div className="gordon-impact">CLANG!</div>
      </div>
      <div className="flying-pan-arc">
        <FryingPanIcon size={62} />
      </div>
    </div>
  );
}
