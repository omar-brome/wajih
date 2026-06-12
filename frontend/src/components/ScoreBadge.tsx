import { cn, scoreBg } from "@/lib/utils";

export function ScoreBadge({ score, className }: { score: number; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex h-10 min-w-10 items-center justify-center rounded-full px-2 text-sm font-bold",
        scoreBg(score),
        className,
      )}
    >
      {score}
    </span>
  );
}
