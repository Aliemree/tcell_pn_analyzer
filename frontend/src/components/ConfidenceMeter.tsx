"use client";

interface Props {
  score: number;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
}

export default function ConfidenceMeter({ score, size = "md", showLabel = true }: Props) {
  const clampedScore = Math.max(0, Math.min(100, score));
  
  const getColor = (s: number) => {
    if (s >= 80) return { bar: "bg-emerald-500", text: "text-emerald-400", ring: "ring-emerald-500/30" };
    if (s >= 60) return { bar: "bg-yellow-500", text: "text-yellow-400", ring: "ring-yellow-500/30" };
    if (s >= 40) return { bar: "bg-orange-500", text: "text-orange-400", ring: "ring-orange-500/30" };
    return { bar: "bg-red-500", text: "text-red-400", ring: "ring-red-500/30" };
  };

  const colors = getColor(clampedScore);
  const sizeClasses = {
    sm: "h-1.5 text-xs",
    md: "h-2 text-sm",
    lg: "h-3 text-base",
  };

  return (
    <div className="flex items-center gap-2">
      <div className={`flex-1 bg-gray-800 rounded-full overflow-hidden ${sizeClasses[size].split(" ")[0]}`}>
        <div
          className={`h-full rounded-full transition-all duration-500 ${colors.bar}`}
          style={{ width: `${clampedScore}%` }}
        />
      </div>
      {showLabel && (
        <span className={`font-bold ${colors.text} ${sizeClasses[size].split(" ")[1]} min-w-[3ch] text-right`}>
          {Math.round(clampedScore)}
        </span>
      )}
    </div>
  );
}
