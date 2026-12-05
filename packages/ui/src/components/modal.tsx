"use client"

import { Dialog } from "@base-ui/react/dialog"
import { IconX } from "@tabler/icons-react"
import { cn } from "cn"

import { Button } from "@workspace/ui/components/button"

const sizeClasses = {
  confirm: "md:max-w-[480px]",
  form: "md:max-w-[640px]",
}

type ModalProps = Dialog.Root.Props & {
  title: string
  size?: keyof typeof sizeClasses
  trigger?: React.ReactElement
  footer?: React.ReactNode
  children: React.ReactNode
}

function Modal({
  title,
  size = "confirm",
  trigger,
  footer,
  children,
  ...props
}: ModalProps) {
  return (
    <Dialog.Root {...props}>
      {trigger && <Dialog.Trigger render={trigger} />}
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 bg-ink/40 transition-opacity duration-150 ease-out data-ending-style:opacity-0 data-starting-style:opacity-0 motion-reduce:transition-none" />
        <Dialog.Popup
          className={cn(
            "fixed inset-0 flex flex-col bg-canvas shadow-card outline-none",
            "md:inset-auto md:top-1/2 md:left-1/2 md:max-h-[calc(100dvh-4rem)] md:w-[calc(100%-4rem)] md:-translate-x-1/2 md:-translate-y-1/2 md:rounded-lg",
            "transition-[translate,opacity] duration-150 ease-out motion-reduce:transition-none",
            "max-md:data-ending-style:translate-y-full max-md:data-starting-style:translate-y-full md:data-ending-style:opacity-0 md:data-starting-style:opacity-0",
            sizeClasses[size]
          )}
        >
          <div className="flex items-center justify-between gap-4 p-6">
            <Dialog.Title className="text-[22px] font-semibold text-ink">
              {title}
            </Dialog.Title>
            <Dialog.Close
              aria-label="Close"
              render={
                <Button variant="outline" size="icon" className="rounded-full" />
              }
            >
              <IconX />
            </Dialog.Close>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-6 text-sm text-body">
            {children}
          </div>
          {footer && <div className="flex justify-end gap-3 p-6">{footer}</div>}
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

const ModalClose = Dialog.Close

export { Modal, ModalClose }
