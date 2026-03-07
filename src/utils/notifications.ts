/**
 * 브라우저 Notification API를 사용한 알림 유틸리티.
 * Windows에서는 액션 센터에 통합되어 표시됩니다.
 */

const NOTIFICATION_TITLE = "PDF to PPTX 변환";
const NOTIFICATIONS_ENABLED_KEY = "pdf-to-pptx-notifications-enabled";

export function getNotificationPermission(): NotificationPermission | null {
  if (!("Notification" in window)) return null;
  return Notification.permission;
}

export function isNotificationsEnabled(): boolean {
  const stored = localStorage.getItem(NOTIFICATIONS_ENABLED_KEY);
  if (stored === null) return true;
  return stored === "true";
}

export function setNotificationsEnabled(enabled: boolean): void {
  localStorage.setItem(NOTIFICATIONS_ENABLED_KEY, String(enabled));
}

export async function requestNotificationPermission(): Promise<boolean> {
  if (!("Notification" in window)) return false;
  if (Notification.permission === "granted") return true;
  if (Notification.permission === "denied") return false;
  const permission = await Notification.requestPermission();
  return permission === "granted";
}

export function showConversionCompleteNotification(filename: string): void {
  if (!("Notification" in window)) return;
  if (Notification.permission !== "granted") return;
  if (!isNotificationsEnabled()) return;

  const notification = new Notification(NOTIFICATION_TITLE, {
    body: `${filename} 변환이 완료되었습니다. 다운로드할 수 있습니다.`,
    icon: "/vite.svg",
    tag: "pdf-to-pptx-conversion",
  });

  notification.onclick = () => {
    window.focus();
    notification.close();
  };
}
