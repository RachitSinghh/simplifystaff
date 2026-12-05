import { cn } from "cn"

function Skeleton({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div
      aria-hidden
      data-slot="skeleton"
      className={cn(
        "animate-pulse rounded-md bg-surface-strong [animation-duration:1.2s] motion-reduce:animate-none",
        className
      )}
      {...props}
    />
  )
}

export { Skeleton }
