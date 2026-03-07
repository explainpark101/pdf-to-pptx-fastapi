import { Download, CheckCircle } from "lucide-react";

interface DownloadButtonProps {
  href: string;
  filename: string;
}

export function DownloadButton({ href, filename }: DownloadButtonProps) {
  return (
    <a
      href={href}
      download={filename}
      className="block p-6 rounded-2xl bg-white dark:bg-gray-600/80 border-2 border-zinc-200 dark:border-gray-500 shadow-md hover:shadow-lg hover:border-zinc-300 dark:hover:border-gray-400 transition-all group"
    >
      <div className="flex items-center gap-4">
        <div className="p-3 rounded-xl bg-emerald-100 dark:bg-green-900/30 border border-emerald-200 dark:border-green-700/50">
          <CheckCircle className="size-8 text-emerald-600 dark:text-green-400" />
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-zinc-600 dark:text-gray-400">
            변환 완료
          </p>
          <p className="text-lg font-semibold text-zinc-800 dark:text-gray-100 mt-0.5">
            PPTX 다운로드
          </p>
        </div>
        <div className="shrink-0 rounded-xl bg-zinc-800 dark:bg-blue-600 text-white px-5 py-3 font-medium group-hover:bg-zinc-700 dark:group-hover:bg-blue-500 transition-colors">
          <Download className="size-4 inline-block mr-2 align-middle" />
          <span className="align-middle">다운로드</span>
        </div>
      </div>
    </a>
  );
}
