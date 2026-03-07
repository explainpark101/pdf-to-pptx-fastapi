import { AlertCircle } from "lucide-react";

interface ErrorAlertProps {
  message: string;
}

export function ErrorAlert({ message }: ErrorAlertProps) {
  return (
    <div className="flex items-start gap-3 p-4 rounded-xl bg-zinc-100 dark:bg-gray-600/80 border border-zinc-200 dark:border-gray-500">
      <AlertCircle className="size-5 text-zinc-600 dark:text-red-400 shrink-0 mt-0.5" />
      <p className="text-sm text-zinc-700 dark:text-gray-300">{message}</p>
    </div>
  );
}
