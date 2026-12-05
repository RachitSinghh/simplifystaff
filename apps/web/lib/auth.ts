import { endSession, getSessionTokens } from "@/lib/session"

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"

export function postAuth(path: string, body: Record<string, string>) {
  return fetch(`${API_URL}/api/v1/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    cache: "no-store",
  })
}

export async function refreshAccessToken(
  refreshToken: string
): Promise<string | null> {
  const response = await postAuth("refresh", { refresh_token: refreshToken })
  if (!response.ok) return null
  const { access_token } = (await response.json()) as { access_token: string }
  return access_token
}

export async function revokeSession() {
  const { refreshToken } = await getSessionTokens()
  if (refreshToken) {
    await postAuth("logout", { refresh_token: refreshToken }).catch(() => null)
  }
  await endSession()
}
