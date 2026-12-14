import { useId } from 'react'

type BrandMarkProps = {
  size?: number
  variant?: 'default' | 'compact' | 'monochrome' | 'favicon'
  className?: string
}

export default function BrandMark({
  size = 48,
  variant = 'default',
  className = '',
}: BrandMarkProps) {
  const uid = useId().replace(/:/g, '')
  const monochrome = variant === 'monochrome'
  const gradId = `documind-mark-${uid}`

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
      focusable="false"
    >
      {!monochrome && (
        <defs>
          <linearGradient id={gradId} x1="4" y1="2" x2="36" y2="38" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#F04438" />
            <stop offset="55%" stopColor="#DC2626" />
            <stop offset="100%" stopColor="#B91C1C" />
          </linearGradient>
        </defs>
      )}

      <rect
        x="2"
        y="2"
        width="36"
        height="36"
        rx="10"
        fill={monochrome ? 'none' : `url(#${gradId})`}
        stroke={monochrome ? 'currentColor' : 'rgba(255, 255, 255, 0.22)'}
        strokeWidth={monochrome ? 2 : 1}
      />

      {/* White page silhouette with folded corner */}
      <path
        d="M12.5 9.5h10.2l5.8 5.8V29a2 2 0 0 1-2 2H12.5a2 2 0 0 1-2-2V11.5a2 2 0 0 1 2-2Z"
        fill={monochrome ? 'none' : '#FFFFFF'}
        stroke={monochrome ? 'currentColor' : 'none'}
        strokeWidth={monochrome ? 2 : 0}
        strokeLinejoin="round"
      />

      {/* Folded page corner */}
      <path
        d="M22.7 9.5v4.3a1.5 1.5 0 0 0 1.5 1.5h4.3"
        fill={monochrome ? 'none' : '#FECACA'}
        stroke={monochrome ? 'currentColor' : 'none'}
        strokeWidth={monochrome ? 1.6 : 0}
        strokeLinejoin="round"
      />

      {/* Subtle document lines on the white page */}
      <path
        d="M14.5 19.5h10M14.5 23.2h10M14.5 26.9h6.5"
        stroke={monochrome ? 'currentColor' : '#DC2626'}
        strokeWidth="1.9"
        strokeLinecap="round"
      />
    </svg>
  )
}
