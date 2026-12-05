"use client"

import { OTPField } from "@base-ui/react/otp-field"
import { cn } from "cn"
import { useId } from "react"

const OTP_LENGTH = 6

function OtpInput({
  label,
  className,
  ...props
}: Omit<OTPField.Root.Props, "id" | "length" | "children"> & {
  label: string
}) {
  const id = useId()

  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="text-sm font-medium text-ink">
        {label}
      </label>
      <OTPField.Root
        id={id}
        length={OTP_LENGTH}
        className={cn("flex gap-2", className)}
        {...props}
      >
        {Array.from({ length: OTP_LENGTH }, (_, index) => (
          <OTPField.Input
            key={index}
            aria-label={
              index === 0 ? undefined : `Digit ${index + 1} of ${OTP_LENGTH}`
            }
            className="h-12 w-10 rounded-sm border border-hairline bg-canvas text-center text-lg font-semibold text-ink focus:border-ink focus:outline-2 focus:outline-ink aria-invalid:border-error"
          />
        ))}
      </OTPField.Root>
    </div>
  )
}

export { OtpInput }
