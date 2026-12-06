import type { SVGProps } from "react";

export function BrandLogoSvg({ className = "h-10 w-10", ...props }: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 64 64" fill="none" className={className} aria-hidden="true" {...props}>
      <path
        d="M32 6L54 15V31C54 44.5 44.2 54.5 32 58C19.8 54.5 10 44.5 10 31V15L32 6Z"
        fill="#9ad900"
        stroke="#13231b"
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <path
        d="M32 13L47 19.5V31C47 40.5 40.2 48.1 32 51C23.8 48.1 17 40.5 17 31V19.5L32 13Z"
        fill="#fffef8"
        stroke="#13231b"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <circle cx="32" cy="28" r="5" fill="#ffe27a" stroke="#13231b" strokeWidth="2.5" />
      <circle cx="23" cy="39" r="3.2" fill="#cfe8ff" stroke="#13231b" strokeWidth="2.2" />
      <circle cx="41" cy="39" r="3.2" fill="#ffd9d2" stroke="#13231b" strokeWidth="2.2" />
      <path
        d="M28.5 31.8L25 36.4M35.5 31.8L39 36.4M26.5 39H37.5"
        stroke="#13231b"
        strokeWidth="2.4"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function HeroGuardSvg({ className = "w-full h-auto", ...props }: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 360 320" fill="none" className={className} aria-hidden="true" {...props}>
      {/* Background sparkles & soft aura */}
      <circle cx="176" cy="164" r="118" fill="#edf8d9" stroke="#13231b" strokeWidth="3" strokeDasharray="8 8" />
      <path
        d="M58 76L63 88L75 93L63 98L58 110L53 98L41 93L53 88L58 76Z"
        fill="#ffe27a"
        stroke="#13231b"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <path
        d="M302 222L306 231L315 235L306 239L302 248L298 239L289 235L298 231L302 222Z"
        fill="#cfe8ff"
        stroke="#13231b"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />

      {/* Suspicious trap contract coin trying to sneak in (right side) */}
      <g transform="translate(226, 78) rotate(10)">
        <rect x="0" y="0" width="94" height="94" rx="22" fill="#ffd9d2" stroke="#13231b" strokeWidth="3.2" />
        <circle cx="47" cy="40" r="21" fill="#ffe27a" stroke="#13231b" strokeWidth="2.8" />
        <path d="M47 29V43" stroke="#13231b" strokeWidth="3.5" strokeLinecap="round" />
        <circle cx="47" cy="50" r="2.2" fill="#13231b" />
        <rect x="18" y="68" width="58" height="12" rx="6" fill="#c92a2a" stroke="#13231b" strokeWidth="2.2" />
      </g>

      {/* Main Friendly Shield Guardian */}
      <g>
        {/* Little arms */}
        <path
          d="M92 175C72 175 64 162 72 150C79 139 94 146 98 158"
          fill="#9ad900"
          stroke="#13231b"
          strokeWidth="3.5"
          strokeLinecap="round"
        />
        <path
          d="M234 165L254 148"
          stroke="#13231b"
          strokeWidth="6"
          strokeLinecap="round"
        />
        <circle cx="258" cy="145" r="10" fill="#9ad900" stroke="#13231b" strokeWidth="3" />

        {/* Shield body */}
        <path
          d="M162 46L242 78V154C242 208 206 248 162 264C118 248 82 208 82 154V78L162 46Z"
          fill="#9ad900"
          stroke="#13231b"
          strokeWidth="4"
          strokeLinejoin="round"
        />
        {/* Inner face plate */}
        <path
          d="M162 66L224 91V153C224 196 196 228 162 242C128 228 100 196 100 153V91L162 66Z"
          fill="#fffef8"
          stroke="#13231b"
          strokeWidth="3"
          strokeLinejoin="round"
        />

        {/* Cute guardian eyes & smile */}
        <circle cx="140" cy="138" r="7" fill="#13231b" />
        <circle cx="137.5" cy="135.5" r="2.2" fill="#fffef8" />
        <circle cx="184" cy="138" r="7" fill="#13231b" />
        <circle cx="181.5" cy="135.5" r="2.2" fill="#fffef8" />
        <ellipse cx="128" cy="151" rx="7" ry="4" fill="#ffd9d2" />
        <ellipse cx="196" cy="151" rx="7" ry="4" fill="#ffd9d2" />
        <path
          d="M149 156C153 164 171 164 175 156"
          stroke="#13231b"
          strokeWidth="3.5"
          strokeLinecap="round"
        />

        {/* Check badge on chest */}
        <rect x="136" y="180" width="52" height="32" rx="16" fill="#075e38" stroke="#13231b" strokeWidth="3" />
        <path
          d="M151 196L158.5 203.5L173 189"
          stroke="#fffef8"
          strokeWidth="3.5"
          strokeLinecap="round"
          strokeLinejoin="round"
        />

        {/* Little feet */}
        <rect x="128" y="256" width="24" height="16" rx="8" fill="#ffe27a" stroke="#13231b" strokeWidth="3" />
        <rect x="172" y="256" width="24" height="16" rx="8" fill="#ffe27a" stroke="#13231b" strokeWidth="3" />
      </g>

      {/* Stop hand / barrier line between shield and trap coin */}
      <path
        d="M242 96L266 76M248 118L278 114"
        stroke="#c92a2a"
        strokeWidth="3.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function VaultMascotSvg({ className = "h-24 w-24", ...props }: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 120 120" fill="none" className={className} aria-hidden="true" {...props}>
      <rect x="16" y="26" width="88" height="74" rx="20" fill="#ffe27a" stroke="#13231b" strokeWidth="3.5" />
      <rect x="26" y="36" width="68" height="54" rx="12" fill="#fffef8" stroke="#13231b" strokeWidth="2.8" />
      <circle cx="60" cy="63" r="17" fill="#9ad900" stroke="#13231b" strokeWidth="3" />
      <circle cx="60" cy="63" r="6" fill="#fffef8" stroke="#13231b" strokeWidth="2.5" />
      <path
        d="M60 46V52M60 74V80M43 63H49M71 63H77"
        stroke="#13231b"
        strokeWidth="2.8"
        strokeLinecap="round"
      />
      <rect x="28" y="98" width="16" height="8" rx="4" fill="#13231b" />
      <rect x="76" y="98" width="16" height="8" rx="4" fill="#13231b" />
      <path
        d="M94 12L97 19L104 22L97 25L94 32L91 25L84 22L91 19L94 12Z"
        fill="#cfe8ff"
        stroke="#13231b"
        strokeWidth="2"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function ScanMascotSvg({ className = "h-24 w-24", ...props }: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 120 120" fill="none" className={className} aria-hidden="true" {...props}>
      <rect x="16" y="18" width="68" height="82" rx="16" fill="#cfe8ff" stroke="#13231b" strokeWidth="3.5" />
      <path d="M28 38H58M28 52H52M28 66H46" stroke="#13231b" strokeWidth="3" strokeLinecap="round" />
      <rect x="28" y="78" width="28" height="10" rx="5" fill="#9ad900" stroke="#13231b" strokeWidth="2.2" />
      <circle cx="74" cy="66" r="24" fill="#fffef8" stroke="#13231b" strokeWidth="3.5" />
      <circle cx="74" cy="66" r="15" fill="#edf8d9" stroke="#13231b" strokeWidth="2.5" />
      <path
        d="M67 66L72 71L82 60"
        stroke="#075e38"
        strokeWidth="3.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path d="M91 83L105 97" stroke="#13231b" strokeWidth="7" strokeLinecap="round" />
      <path d="M91 83L105 97" stroke="#ffe27a" strokeWidth="3" strokeLinecap="round" />
    </svg>
  );
}

export function ShieldFooterSvg({ className = "h-24 w-24", ...props }: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 120 120" fill="none" className={className} aria-hidden="true" {...props}>
      <path
        d="M60 12L98 28V58C98 83 81 101 60 108C39 101 22 83 22 58V28L60 12Z"
        fill="#9ad900"
        stroke="#fffef8"
        strokeWidth="3.5"
        strokeLinejoin="round"
      />
      <path
        d="M60 24L86 35V57C86 75 74 88 60 94C46 88 34 75 34 57V35L60 24Z"
        fill="#075e38"
        stroke="#13231b"
        strokeWidth="3"
        strokeLinejoin="round"
      />
      <path
        d="M47 59L56 68L74 49"
        stroke="#fffef8"
        strokeWidth="5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
