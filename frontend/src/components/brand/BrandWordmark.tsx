import BrandMark from './BrandMark'

type BrandWordmarkProps = {
  compact?: boolean
  size?: number
}

export default function BrandWordmark({
  compact = false,
  size = 32,
}: BrandWordmarkProps) {
  return (
    <div className="brand-wordmark">
      <BrandMark size={size} />

      {!compact && (
        <span className="brand-name">
          DocuMind
        </span>
      )}
    </div>
  )
}