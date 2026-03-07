import { useCallback, useState } from "react";
import { showConversionCompleteNotification } from "@/utils/notifications";

type ConvertStatus = "idle" | "converting" | "done" | "failed";

interface ConvertState {
  status: ConvertStatus;
  progress: number;
  message: string;
  downloadUrl: string | null;
  filename: string | null;
  error: string | null;
}

export function useConvert() {
  const [state, setState] = useState<ConvertState>({
    status: "idle",
    progress: 0,
    message: "",
    downloadUrl: null,
    filename: null,
    error: null,
  });

  const convert = useCallback(async (file: File) => {
    const baseUrl = window.location.origin;
    const originalFilename = (file.name || "document").replace(/\.pdf$/i, ".pptx");

    setState({
      status: "converting",
      progress: 0,
      message: "",
      downloadUrl: null,
      filename: null,
      error: null,
    });

    try {
      const formData = new FormData();
      formData.append("file", file);

      const res = await fetch(`${baseUrl}/convert`, {
        method: "POST",
        body: formData,
      });

      const { job_id } = (await res.json()) as { job_id: string };
      const evtSource = new EventSource(`${baseUrl}/convert/${job_id}/events`);

      evtSource.onmessage = (ev) => {
        const data = JSON.parse(ev.data) as {
          progress?: number;
          message?: string;
          status?: string;
          download_url?: string;
          error?: string;
        };

        setState((prev) => ({
          ...prev,
          progress: data.progress ?? prev.progress,
          message: data.message ?? prev.message,
        }));

        if (data.status === "done" && data.download_url) {
          evtSource.close();
          showConversionCompleteNotification(originalFilename);
          setState((prev) => ({
            ...prev,
            status: "done",
            downloadUrl: baseUrl + data.download_url,
            filename: originalFilename,
          }));
        } else if (data.status === "failed") {
          evtSource.close();
          setState((prev) => ({
            ...prev,
            status: "failed",
            error: data.error ?? "변환 실패",
          }));
        }
      };

      evtSource.onerror = () => {
        evtSource.close();
        setState((prev) => ({
          ...prev,
          status: "failed",
          error: "연결 오류",
        }));
      };
    } catch (err) {
      setState((prev) => ({
        ...prev,
        status: "failed",
        error: err instanceof Error ? err.message : "요청 실패",
      }));
    }
  }, []);

  const reset = useCallback(() => {
    setState({
      status: "idle",
      progress: 0,
      message: "",
      downloadUrl: null,
      filename: null,
      error: null,
    });
  }, []);

  return { ...state, convert, reset };
}
