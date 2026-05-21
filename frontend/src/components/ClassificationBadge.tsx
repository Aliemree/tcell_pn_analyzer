import { getClassificationStyle } from "@/lib/classifications";

interface ClassificationBadgeProps {
  classification: string;
}

export default function ClassificationBadge({
  classification,
}: ClassificationBadgeProps) {
  const style = getClassificationStyle(classification);
  return (
    <span
      className={`inline-flex items-center px-3 py-1.5 rounded-lg text-sm font-semibold ${style.bg} ${style.text}`}
    >
      {style.label}
    </span>
  );
}
