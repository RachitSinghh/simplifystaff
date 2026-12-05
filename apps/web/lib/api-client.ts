import { redirect } from "next/navigation"

import { API_URL, refreshAccessToken } from "@/lib/auth"
import { getSessionTokens, saveAccessToken } from "@/lib/session"

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string
  ) {
    super(message)
  }
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {}
): Promise<T> {
  const { accessToken, refreshToken } = await getSessionTokens()
  if (!refreshToken) redirect("/login")

  let response = accessToken ? await send(path, init, accessToken) : null
  if (!response || response.status === 401) {
    const freshToken = await refreshAccessToken(refreshToken)
    if (!freshToken) redirect("/login")
    await saveAccessToken(freshToken)
    response = await send(path, init, freshToken)
    if (response.status === 401) redirect("/login")
  }

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      detail?: unknown
    } | null
    const message =
      typeof body?.detail === "string" ? body.detail : response.statusText
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

function send(path: string, init: RequestInit, accessToken: string) {
  const headers = new Headers(init.headers)
  headers.set("Authorization", `Bearer ${accessToken}`)
  if (
    init.body &&
    !headers.has("Content-Type") &&
    !(init.body instanceof FormData)
  ) {
    headers.set("Content-Type", "application/json")
  }
  return fetch(`${API_URL}/api/v1${path}`, {
    cache: "no-store",
    ...init,
    headers,
  })
}
