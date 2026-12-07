interface IconProps {
  size?: number;
  filled?: boolean;
}

/** 6-petal Michelin Guide star rosette */
export function MichelinStarIcon({ size = 15, filled = true }: IconProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M12 2.2c1.1 0 1.9 1.3 1.7 3.2 1.7-.9 3.2-.7 3.7.2.6 1-.2 2.3-1.8 3.2 1.8.8 2.6 2 2 3-.6 1-2.1 1.1-3.8.2.2 1.9-.6 3.2-1.8 3.2s-2-1.3-1.8-3.2c-1.7.9-3.2.8-3.8-.2-.6-1 .2-2.2 2-3-1.6-.9-2.4-2.2-1.8-3.2.5-.9 2-1.1 3.7-.2-.2-1.9.6-3.2 1.7-3.2Z"
        transform="translate(0 3.3)"
        fill={filled ? 'currentColor' : 'none'}
        stroke="currentColor"
        strokeWidth={filled ? 1.2 : 1.7}
        strokeLinejoin="round"
      />
      <circle
        cx="12"
        cy="12"
        r="2.1"
        fill={filled ? '#ffffff' : 'none'}
        stroke={filled ? 'none' : 'currentColor'}
        strokeWidth="1.2"
      />
    </svg>
  );
}

/** Cast-iron sauté pan silhouette for the Gordon Ramsay kitchen lore interaction */
export function FryingPanIcon({ size = 44 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      aria-hidden="true"
    >
      <ellipse
        cx="26"
        cy="34"
        rx="18"
        ry="13"
        fill="#1c1e22"
        stroke="#fafaf8"
        strokeWidth="2.5"
      />
      <ellipse cx="26" cy="34" rx="12" ry="8" stroke="#8c9099" strokeWidth="1.5" />
      <path
        d="M42 30 L59 22 C61 21 62 23 60 25 L43 35 Z"
        fill="#b81d24"
        stroke="#fafaf8"
        strokeWidth="1.8"
        strokeLinejoin="round"
      />
    </svg>
  );
}
