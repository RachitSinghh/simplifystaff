"use client"

import { Toast } from "@base-ui/react/toast"
import { cn } from "cn"

const TOAST_DURATION_MS = 4000

const toastManager = Toast.createToastManager()

function showToast(type: "success" | "error", title: string) {
  toastManager.add({
    type,
    title,
    timeout: TOAST_DURATION_MS,
    priority: type === "error" ? "high" : "low",
  })
}

const toast = {
  success: (title: string) => showToast("success", title),
  error: (title: string) => showToast("error", title),
}

function ToastList() {
  const { toasts } = Toast.useToastManager()

  return toasts.map((item) => (
    <Toast.Root
      key={item.id}
      toast={item}
      className="flex items-center gap-3 rounded-md bg-ink px-4 py-3 text-sm text-primary-foreground transition-[translate,opacity] duration-150 ease-out data-ending-style:translate-y-2 data-ending-style:opacity-0 data-limited:hidden data-starting-style:translate-y-2 data-starting-style:opacity-0 motion-reduce:transition-none"
    >
      <span
        aria-hidden
        className={cn(
          "size-2 shrink-0 rounded-full",
          item.type === "error" ? "bg-error" : "bg-success"
        )}
      />
      <Toast.Title />
    </Toast.Root>
  ))
}

function Toaster() {
  return (
    <Toast.Provider toastManager={toastManager}>
      <Toast.Portal>
        <Toast.Viewport className="fixed bottom-4 left-1/2 flex w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 flex-col gap-2 md:right-4 md:left-auto md:translate-x-0">
          <ToastList />
        </Toast.Viewport>
      </Toast.Portal>
    </Toast.Provider>
  )
}

export { Toaster, toast }
