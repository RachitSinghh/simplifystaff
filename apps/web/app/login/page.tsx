"use client"

import { useActionState } from "react"

import { Button } from "@workspace/ui/components/button"
import { OtpInput } from "@workspace/ui/components/otp-input"
import { PhoneInput } from "@workspace/ui/components/phone-input"

import {
  requestCode,
  verifyCode,
  type RequestCodeState,
  type VerifyCodeState,
} from "./actions"

function ErrorMessage({ message }: { message?: string }) {
  if (!message) return null
  return (
    <p role="alert" className="text-sm text-error">
      {message}
    </p>
  )
}

function DevCodeBanner({ code }: { code?: string | null }) {
  if (!code) return null
  return (
    <p className="rounded-md bg-warning/20 px-3.5 py-2.5 text-sm text-ink">
      Dev mode: your code is <strong className="font-mono">{code}</strong>
    </p>
  )
}

function PhoneStep({
  action,
  pending,
  error,
}: {
  action: (formData: FormData) => void
  pending: boolean
  error?: string
}) {
  return (
    <form action={action} className="flex flex-col gap-4">
      <label className="flex flex-col gap-2 text-sm font-medium text-ink">
        Phone number
        <PhoneInput
          countryCode="+1"
          name="phone"
          required
          autoFocus
          aria-invalid={error ? true : undefined}
        />
      </label>
      <ErrorMessage message={error} />
      <Button type="submit" disabled={pending}>
        Send code
      </Button>
    </form>
  )
}

function CodeStep({
  phone,
  resend,
  resending,
}: {
  phone: string
  resend: (formData: FormData) => void
  resending: boolean
}) {
  const [state, action, pending] = useActionState<VerifyCodeState, FormData>(
    verifyCode,
    {}
  )

  return (
    <div className="flex flex-col gap-4">
      <form action={action} className="flex flex-col gap-4">
        <input type="hidden" name="phone" value={phone} />
        <OtpInput
          label={`Enter the 6-digit code sent to +1 ${phone}`}
          name="code"
          required
          autoSubmit
          autoFocus
        />
        <ErrorMessage message={state.error} />
        <Button type="submit" disabled={pending}>
          Verify
        </Button>
      </form>
      <form action={resend} className="flex items-center justify-between">
        <input type="hidden" name="phone" value={phone} />
        <Button type="submit" variant="link" disabled={resending}>
          Resend code
        </Button>
        <a href="/login" className="text-sm text-muted-foreground underline">
          Use a different number
        </a>
      </form>
    </div>
  )
}

export default function LoginPage() {
  const [requestState, requestAction, requesting] = useActionState<
    RequestCodeState,
    FormData
  >(requestCode, {})

  return (
    <main className="flex min-h-svh items-center justify-center bg-canvas px-4">
      <div className="flex w-full max-w-sm flex-col gap-6">
        <h1 className="text-2xl font-semibold text-ink">Log in to SimplyStaff</h1>
        <DevCodeBanner code={requestState.simulatedCode} />
        {requestState.phone ? (
          <CodeStep
            key={requestState.requestedAt}
            phone={requestState.phone}
            resend={requestAction}
            resending={requesting}
          />
        ) : (
          <PhoneStep
            action={requestAction}
            pending={requesting}
            error={requestState.error}
          />
        )}
      </div>
    </main>
  )
}
