import { Input as InputPrimitive } from "@base-ui/react/input"
import { cn } from "cn"

const fieldClasses =
  "h-10 w-full rounded-md border border-hairline bg-canvas px-3.5 text-base text-ink"

function Input({ className, ...props }: InputPrimitive.Props) {
  return (
    <InputPrimitive
      data-slot="input"
      className={cn(
        fieldClasses,
        "outline-none focus-visible:border-ink aria-invalid:border-error disabled:bg-surface-strong",
        className
      )}
      {...props}
    />
  )
}

export { Input, fieldClasses }
