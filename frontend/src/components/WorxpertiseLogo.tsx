import React from 'react';

interface WorxpertiseLogoProps {
  variant?: 'dark' | 'light';
  subtitle?: string;
}

/**
 * Recreates the authentic worxpertise® brand lockup:
 * lowercase wordmark, crimson right V-stroke on 'w', extended crimson '/' slash through bold 'x',
 * and "Execute. Enable. Excel." tagline.
 */
export const WorxpertiseLogo: React.FC<WorxpertiseLogoProps> = ({
  variant = 'dark',
  subtitle = 'AI Mail Assistant',
}) => {
  const baseText = variant === 'dark' ? '#ffffff' : '#4d504d';
  const taglineText = variant === 'dark' ? '#d3d3d3' : '#666d6b';

  return (
    <div className="flex flex-col select-none">
      <svg
        viewBox="0 0 218 46"
        className="h-9 w-auto"
        role="img"
        aria-label="worxpertise"
      >
        {/* Custom stylized 'w' with right V-stroke in Worxpertise crimson red */}
        <path
          d="M4 13 L11 31 L17 17"
          fill="none"
          stroke={baseText}
          strokeWidth="2.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M17 17 L23 31 L30 13"
          fill="none"
          stroke="#e92435"
          strokeWidth="2.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* 'or' */}
        <text
          x="33"
          y="31"
          fill={baseText}
          fontFamily="Montserrat, sans-serif"
          fontSize="26"
          fontWeight="400"
          letterSpacing="-0.6"
        >
          or
        </text>

        {/* Bold 'x' backslash stroke */}
        <line
          x1="64"
          y1="14"
          x2="80"
          y2="31"
          stroke={baseText}
          strokeWidth="3.6"
          strokeLinecap="round"
        />

        {/* Signature extended crimson forward slash '/' */}
        <line
          x1="61"
          y1="40"
          x2="85"
          y2="4"
          stroke="#e92435"
          strokeWidth="3.8"
          strokeLinecap="round"
        />

        {/* 'pertise' */}
        <text
          x="84"
          y="31"
          fill={baseText}
          fontFamily="Montserrat, sans-serif"
          fontSize="26"
          fontWeight="400"
          letterSpacing="-0.5"
        >
          pertise
        </text>

        {/* Registered symbol */}
        <text
          x="176"
          y="16"
          fill={baseText}
          fontFamily="Montserrat, sans-serif"
          fontSize="9"
          fontWeight="500"
        >
          ®
        </text>

        {/* Tagline positioned right of the extended lower crimson slash */}
        <text
          x="74"
          y="42.5"
          fill={taglineText}
          fontFamily="Montserrat, sans-serif"
          fontSize="7.4"
          fontWeight="600"
          letterSpacing="0.35"
        >
          Execute. Enable. Excel.
        </text>
      </svg>
      {subtitle && (
        <span
          className={`mt-1 text-[10px] font-semibold uppercase tracking-[0.14em] ${
            variant === 'dark' ? 'text-white/65' : 'text-wx-charcoalMuted'
          }`}
        >
          {subtitle}
        </span>
      )}
    </div>
  );
};
