import { useState } from "react";
import { FileUpload } from "@/components/FileUpload";
import { ProgressBar } from "@/components/ProgressBar";
import { DownloadButton } from "@/components/DownloadButton";
import { ErrorAlert } from "@/components/ErrorAlert";
import { ThemeToggle } from "@/components/ThemeToggle";
import { NotificationPermissionPrompt } from "@/components/NotificationPermissionPrompt";
import { useConvert } from "@/hooks/useConvert";
import { FileText, RefreshCw } from "lucide-react";

export function ConvertPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const {
    status,
    progress,
    message,
    downloadUrl,
    filename,
    error,
    convert,
    reset,
  } = useConvert();

  const handleUpload = () => {
    if (selectedFile) {
      convert(selectedFile);
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    reset();
  };

  return (
    <div className="min-h-screen bg-zinc-50 dark:bg-gray-700 p-6">
      <div className="max-w-xl mx-auto">
        <header className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-zinc-200/80 dark:bg-gray-600">
              <FileText className="size-6 text-zinc-600 dark:text-gray-300" />
            </div>
            <h1 className="text-xl font-semibold text-zinc-800 dark:text-gray-200">
              PDF to PPTX 변환
            </h1>
          </div>
          <ThemeToggle />
        </header>

        <NotificationPermissionPrompt />

        <main className="space-y-6">
          <div className="p-6 rounded-2xl bg-white dark:bg-gray-600/80 border border-zinc-200 dark:border-gray-500 shadow-sm">
            <FileUpload
              selectedFile={selectedFile}
              onFileSelect={setSelectedFile}
              onUpload={handleUpload}
              accept=".pdf"
              disabled={status === "converting"}
            />
          </div>

          {status === "converting" && (
            <ProgressBar progress={progress} message={message} />
          )}

          {status === "done" && downloadUrl && filename && (
            <div className="space-y-4">
              <DownloadButton href={downloadUrl} filename={filename} />
              <button
                type="button"
                onClick={handleReset}
                className="w-full flex items-center justify-center gap-3 py-4 px-5 rounded-2xl border-2 border-zinc-300 dark:border-gray-500 bg-white dark:bg-gray-600/80 text-zinc-700 dark:text-gray-200 font-medium hover:bg-zinc-50 dark:hover:bg-gray-500/50 transition-colors"
              >
                <RefreshCw className="size-5" />
                다른 파일 변환
              </button>
            </div>
          )}

          {status === "failed" && error && (
            <div className="space-y-4">
              <ErrorAlert message={error} />
              <button
                type="button"
                onClick={handleReset}
                className="w-full flex items-center justify-center gap-3 py-4 px-5 rounded-2xl border-2 border-zinc-300 dark:border-gray-500 bg-white dark:bg-gray-600/80 text-zinc-700 dark:text-gray-200 font-medium hover:bg-zinc-50 dark:hover:bg-gray-500/50 transition-colors"
              >
                <RefreshCw className="size-5" />
                다시 시도
              </button>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
