'use client';

interface ConfidenceIndicatorProps {
  confidence: number;
}

export default function ConfidenceIndicator({ confidence }: ConfidenceIndicatorProps) {
  const percent = Math.round(confidence * 100);
  let barColor = 'bg-green-500';
  let textColor = 'text-green-500';
  if (percent < 50) {
    barColor = 'bg-red-500';
    textColor = 'text-red-500';
  } else if (percent < 80) {
    barColor = 'bg-amber-500';
    textColor = 'text-amber-500';
  }

  return (
    <div className="flex items-center gap-1.5">
      <div className="w-12 h-1 rounded-full bg-white/10 overflow-hidden">
        <div
          className={`h-full rounded-full ${barColor} transition-all duration-500`}
          style={{ width: `${percent}%` }}
        />
      </div>
      <span className={`text-[11px] ${textColor}`}>{percent}%</span>
    </div>
  );
}
