import { useState } from "react";
import { Bell } from "lucide-react";
import {
  getNotificationPermission,
  isNotificationsEnabled,
  requestNotificationPermission,
  setNotificationsEnabled,
} from "@/utils/notifications";

export function NotificationPermissionPrompt() {
  const [permission, setPermission] = useState<NotificationPermission | null>(
    () => getNotificationPermission()
  );
  const [enabled, setEnabled] = useState(() => isNotificationsEnabled());

  const handleAllow = async () => {
    const granted = await requestNotificationPermission();
    setPermission(granted ? "granted" : getNotificationPermission());
    if (granted) setEnabled(true);
  };

  const handleDisable = () => {
    setNotificationsEnabled(false);
    setEnabled(false);
  };

  const handleReEnable = () => {
    setNotificationsEnabled(true);
    setEnabled(true);
  };

  if (!("Notification" in window)) return null;

  const permissionGranted = permission === "granted";
  const permissionDenied = permission === "denied";

  return (
    <div
      className="mb-6 flex items-center gap-3 py-3 px-4 rounded-xl bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800"
      role="dialog"
      aria-labelledby="notification-prompt-title"
      aria-describedby="notification-prompt-desc"
    >
      <div className="shrink-0 p-1.5 rounded-lg bg-amber-100 dark:bg-amber-900/50">
        <Bell className="size-4 text-amber-600 dark:text-amber-400" />
      </div>
      <div className="flex-1 min-w-0">
        <p
          id="notification-prompt-desc"
          className="text-sm text-amber-800 dark:text-amber-200"
        >
          {permissionGranted && enabled ? (
            <>
              <span id="notification-prompt-title" className="font-medium">
                완료되면 알려드려요
              </span>{" "}
              ✨
            </>
          ) : permissionGranted && !enabled ? (
            <>
              <span id="notification-prompt-title" className="font-medium">
                알림이 꺼져 있어요
              </span>
            </>
          ) : permissionDenied ? (
            <>
              <span id="notification-prompt-title" className="font-medium">
                알림 권한이 거부되었어요
              </span>
              . 브라우저 설정에서 변경할 수 있어요.
            </>
          ) : (
            <>
              <span id="notification-prompt-title" className="font-medium">
                알림을 허용해주시면
              </span>{" "}
              변환이 완료되었을 때 바로 알려드려요 ✨
            </>
          )}
        </p>
      </div>
      <div className="shrink-0 flex gap-2">
        {permissionGranted && enabled ? (
          <button
            type="button"
            onClick={handleDisable}
            className="py-1.5 px-3 rounded-lg text-amber-700 dark:text-amber-300 text-sm font-medium hover:bg-amber-100 dark:hover:bg-amber-900/40 transition-colors"
          >
            알림 끄기
          </button>
        ) : permissionGranted && !enabled ? (
          <button
            type="button"
            onClick={handleReEnable}
            className="py-1.5 px-3 rounded-lg bg-amber-600 dark:bg-amber-700 text-white text-sm font-medium hover:bg-amber-700 dark:hover:bg-amber-600 transition-colors"
          >
            다시 켜기
          </button>
        ) : !permissionDenied ? (
          <button
            type="button"
            onClick={handleAllow}
            className="py-1.5 px-3 rounded-lg bg-amber-600 dark:bg-amber-700 text-white text-sm font-medium hover:bg-amber-700 dark:hover:bg-amber-600 transition-colors"
          >
            허용
          </button>
        ) : null}
      </div>
    </div>
  );
}
