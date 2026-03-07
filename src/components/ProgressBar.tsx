import { Loader2 } from "lucide-react";

interface ProgressBarProps {
  progress: number;
  message?: string;
}

export function ProgressBar({ progress, message }: ProgressBarProps) {
  return (
    <div className="p-6 rounded-2xl bg-white dark:bg-gray-600/80 border border-zinc-200 dark:border-gray-500 shadow-sm">
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-zinc-100 dark:bg-gray-500/50">
              <Loader2 className="size-5 animate-spin text-zinc-600 dark:text-blue-400" />
            </div>
            <div>
              <p className="text-sm font-medium text-zinc-800 dark:text-gray-200">
                {message || "처리 중..."}
              </p>
              <p className="text-xs text-zinc-500 dark:text-gray-400 mt-0.5">
                변환이 완료될 때까지 잠시만 기다려 주세요
              </p>
            </div>
          </div>
          <span className="text-lg font-semibold text-zinc-800 dark:text-gray-200 tabular-nums shrink-0">
            {progress}%
          </span>
        </div>
        <div className="space-y-2">
          <div className="w-full h-3 bg-zinc-200 dark:bg-gray-500 rounded-full overflow-hidden">
            <div
              className="h-full bg-zinc-800 dark:bg-blue-500 rounded-full transition-all duration-500 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
