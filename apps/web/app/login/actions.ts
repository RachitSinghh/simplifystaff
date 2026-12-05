"use server"

import { redirect } from "next/navigation"

import { startSession } from "@/lib/session"

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"
const COUNTRY_CODE = "+1"
const TOO_MANY_ATTEMPTS_MESSAGE =
  "Too many attempts. Try again in a few minutes."
const UNEXPECTED_ERROR_MESSAGE = "Something went wrong. Try again."

export type RequestCodeState = {
  phone?: string
  simulatedCode?: string | null
  requestedAt?: number
  error?: string
}

export type VerifyCodeState = { error?: string }

function toE164(nationalPhone: string) {
  return `${COUNTRY_CODE}${nationalPhone}`
}

function postAuth(path: string, body: Record<string, string>) {
  return fetch(`${API_URL}/api/v1/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
}

async function errorMessage(response: Response) {
  if (response.status === 429) return TOO_MANY_ATTEMPTS_MESSAGE
  const body = await response.json().catch(() => null)
  return typeof body?.detail === "string"
    ? body.detail
    : UNEXPECTED_ERROR_MESSAGE
}

export async function requestCode(
  _previous: RequestCodeState,
  formData: FormData
): Promise<RequestCodeState> {
  const phone = String(formData.get("phone") ?? "").replace(/\D/g, "")
  const response = await postAuth("otp/request", { phone: toE164(phone) })
  if (!response.ok) return { error: await errorMessage(response) }
  const { code } = await response.json()
  return { phone, simulatedCode: code, requestedAt: Date.now() }
}

export async function verifyCode(
  _previous: VerifyCodeState,
  formData: FormData
): Promise<VerifyCodeState> {
  const response = await postAuth("otp/verify", {
    phone: toE164(String(formData.get("phone") ?? "")),
    code: String(formData.get("code") ?? ""),
  })
  if (!response.ok) return { error: await errorMessage(response) }
  const { access_token, refresh_token, name, role } = await response.json()
  await startSession(
    { name, role },
    { accessToken: access_token, refreshToken: refresh_token }
  )
  redirect("/")
}
