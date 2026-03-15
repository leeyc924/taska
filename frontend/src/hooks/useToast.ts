import { useState, useCallback, useRef } from "react";

export type ToastType = "success" | "error" | "warning";

export interface ToastMessage {
  readonly id: string;
  readonly type: ToastType;
  readonly message: string;
}

const TOAST_DURATION_MS = 3000;

export function useToast() {
  const [toasts, setToasts] = useState<readonly ToastMessage[]>([]);
  const counterRef = useRef(0);

  const addToast = useCallback((type: ToastType, message: string) => {
    counterRef.current += 1;
    const id = `toast-${counterRef.current}`;
    const newToast: ToastMessage = { id, type, message };

    setToasts((prev) => [...prev, newToast]);

    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, TOAST_DURATION_MS);
  }, []);

  const removeToast = useCallback((id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  return { toasts, addToast, removeToast } as const;
}
