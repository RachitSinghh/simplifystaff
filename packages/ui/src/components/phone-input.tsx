import { Input as InputPrimitive } from "@base-ui/react/input"
import { cn } from "cn"

import { fieldClasses } from "@workspace/ui/components/input"

function PhoneInput({
  countryCode,
  className,
  ...props
}: InputPrimitive.Props & { countryCode: string }) {
  return (
    <div
      className={cn(
        fieldClasses,
        "flex items-center gap-2 focus-within:border-ink has-aria-invalid:border-error",
        className
      )}
    >
      <span className="text-muted-foreground">{countryCode}</span>
      <InputPrimitive
        type="tel"
        inputMode="tel"
        autoComplete="tel-national"
        className="h-full min-w-0 flex-1 bg-transparent outline-none"
        {...props}
      />
    </div>
  )
}

export { PhoneInput }
