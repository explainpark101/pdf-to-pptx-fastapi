import { useRef } from "react";
import { FileUp, FileText } from "lucide-react";

interface FileUploadProps {
  selectedFile: File | null;
  onFileSelect: (file: File | null) => void;
  onUpload: () => void;
  accept?: string;
  disabled?: boolean;
}

export function FileUpload({
  selectedFile,
  onFileSelect,
  onUpload,
  accept = ".pdf",
  disabled = false,
}: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    onFileSelect(file ?? null);
    e.target.value = "";
  };

  const handleClear = (e: React.MouseEvent) => {
    e.stopPropagation();
    onFileSelect(null);
  };

  return (
    <div className="space-y-4">
      <label className="block text-sm font-medium text-zinc-700 dark:text-gray-300">
        PDF 파일 선택
      </label>
      <div
        onClick={() => !disabled && inputRef.current?.click()}
        className="flex items-center gap-3 px-4 py-4 border border-zinc-300 dark:border-gray-500 rounded-xl cursor-pointer transition-colors hover:border-zinc-400 dark:hover:border-gray-400 bg-white dark:bg-gray-600/60 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        <FileUp className="size-5 text-zinc-500 dark:text-gray-400 shrink-0" />
        <div className="flex-1 min-w-0">
          {selectedFile ? (
            <div className="flex items-center gap-2">
              <FileText className="size-4 text-zinc-600 dark:text-gray-400 shrink-0" />
              <span className="text-sm font-medium text-zinc-800 dark:text-gray-200 truncate">
                {selectedFile.name}
              </span>
              <span className="text-xs text-zinc-500 dark:text-gray-400 shrink-0">
                ({(selectedFile.size / 1024).toFixed(1)} KB)
              </span>
              <button
                type="button"
                onClick={handleClear}
                className="ml-auto text-xs text-zinc-500 dark:text-gray-400 hover:text-zinc-700 dark:hover:text-gray-200"
              >
                변경
              </button>
            </div>
          ) : (
            <span className="text-sm text-zinc-500 dark:text-gray-400">
              클릭하여 파일 선택
            </span>
          )}
        </div>
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          onChange={handleChange}
          disabled={disabled}
          className="hidden"
        />
      </div>
      {selectedFile && (
        <button
          type="button"
          onClick={onUpload}
          disabled={disabled}
          className="w-full py-3.5 px-4 bg-zinc-800 dark:bg-blue-600 text-white font-medium rounded-xl transition-colors hover:bg-zinc-700 dark:hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          업로드 및 변환
        </button>
      )}
    </div>
  );
}
