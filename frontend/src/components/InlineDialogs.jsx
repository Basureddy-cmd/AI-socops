/**
 * Small presentational pieces for in-app confirm + toast (no browser alert/confirm).
 */
export function ConfirmModal({
  open,
  title = 'Confirm',
  message,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  onCancel,
  onConfirm,
  danger = false,
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-[100]" role="dialog" aria-modal="true" aria-labelledby="confirm-title">
      <div className="bg-white dark:bg-gray-800 rounded-sm p-4 w-full max-w-md shadow-xl border border-gray-200 dark:border-gray-700">
        <h3 id="confirm-title" className="text-base font-semibold text-gray-900 dark:text-white mb-1.5">
          {title}
        </h3>
        <p className="text-xs text-gray-600 dark:text-gray-400 mb-4 leading-relaxed whitespace-pre-wrap">{message}</p>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onCancel}
            className="case-toolbar-btn flex-1 justify-center min-h-[32px]"
          >
            {cancelLabel}
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className={`flex-1 inline-flex items-center justify-center min-h-[32px] px-3 text-xs font-semibold rounded-sm text-white border transition-colors ${
              danger
                ? 'bg-red-600 hover:bg-red-700 border-red-600'
                : 'bg-blue-600 hover:bg-blue-700 border-blue-600'
            }`}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}

export function ToastStack({ toast }) {
  if (!toast?.message) return null;
  const tone =
    toast.type === 'error'
      ? 'bg-red-600 text-white'
      : toast.type === 'info'
        ? 'bg-blue-600 text-white'
        : 'bg-green-600 text-white';
  return (
    <div className="fixed bottom-4 right-4 z-[100] max-w-sm shadow-lg rounded-sm border border-white/10">
      <div className={`px-3 py-2 text-xs font-medium leading-snug ${tone}`}>{toast.message}</div>
    </div>
  );
}
