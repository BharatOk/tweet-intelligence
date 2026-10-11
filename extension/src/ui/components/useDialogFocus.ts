import { useEffect, useRef } from 'react';

/** Keep keyboard navigation inside an open dialog and restore its opener. */
export function useDialogFocus(open: boolean, busy: boolean, onClose: () => void, returnFocus?: HTMLElement | null) {
  const dialogRef = useRef<HTMLDivElement>(null);
  const latest = useRef({ busy, onClose });
  latest.current = { busy, onClose };
  useEffect(() => {
    if (!open) return;
    const opener = returnFocus || document.activeElement as HTMLElement | null;
    const controls = () => Array.from(dialogRef.current?.querySelectorAll<HTMLElement>(
      'button:not([disabled]), a[href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex="0"]'
    ) || []);
    controls()[0]?.focus();
    const keydown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        if (!latest.current.busy) latest.current.onClose();
      } else if (event.key === 'Tab') {
        const items = controls(), first = items[0], last = items[items.length - 1];
        if (!first) { event.preventDefault(); return; }
        if (!dialogRef.current?.contains(document.activeElement) ||
            (event.shiftKey ? document.activeElement === first : document.activeElement === last)) {
          event.preventDefault(); (event.shiftKey ? last : first).focus();
        }
      }
    };
    window.addEventListener('keydown', keydown);
    return () => {
      window.removeEventListener('keydown', keydown);
      if (opener?.isConnected) opener.focus();
    };
  }, [open]);
  return dialogRef;
}
