import { cookies } from "next/headers"
import { redirect } from "next/navigation"

import { isRole, type Role } from "@/lib/roles"

export type SessionUser = { name: string; role: Role }

export type SessionTokens = { accessToken: string; refreshToken: string }

const USER_COOKIE = "simplystaff_user"
const ACCESS_TOKEN_COOKIE = "simplystaff_access_token"
const REFRESH_TOKEN_COOKIE = "simplystaff_refresh_token"

const ACCESS_TOKEN_MAX_AGE_SECONDS = 30 * 60
const REFRESH_TOKEN_MAX_AGE_SECONDS = 30 * 24 * 60 * 60

export const DEMO_USERS: Record<Role, SessionUser> = {
  owner: { name: "Maria Garcia", role: "owner" },
  branch_manager: { name: "James Smith", role: "branch_manager" },
  shift_supervisor: { name: "Robert Martinez", role: "shift_supervisor" },
  staff: { name: "Michael Davis", role: "staff" },
}

const cookieOptions = {
  httpOnly: true,
  sameSite: "lax",
  secure: process.env.NODE_ENV === "production",
  path: "/",
} as const

export async function startSession(user: SessionUser, tokens?: SessionTokens) {
  const jar = await cookies()
  jar.set(USER_COOKIE, JSON.stringify(user), {
    ...cookieOptions,
    maxAge: REFRESH_TOKEN_MAX_AGE_SECONDS,
  })
  if (!tokens) return
  jar.set(ACCESS_TOKEN_COOKIE, tokens.accessToken, {
    ...cookieOptions,
    maxAge: ACCESS_TOKEN_MAX_AGE_SECONDS,
  })
  jar.set(REFRESH_TOKEN_COOKIE, tokens.refreshToken, {
    ...cookieOptions,
    maxAge: REFRESH_TOKEN_MAX_AGE_SECONDS,
  })
}

export async function getSessionTokens() {
  const jar = await cookies()
  return {
    accessToken: jar.get(ACCESS_TOKEN_COOKIE)?.value,
    refreshToken: jar.get(REFRESH_TOKEN_COOKIE)?.value,
  }
}

export async function saveAccessToken(accessToken: string) {
  try {
    ;(await cookies()).set(ACCESS_TOKEN_COOKIE, accessToken, {
      ...cookieOptions,
      maxAge: ACCESS_TOKEN_MAX_AGE_SECONDS,
    })
  } catch {
    return
  }
}

export async function endSession() {
  const jar = await cookies()
  for (const name of [USER_COOKIE, ACCESS_TOKEN_COOKIE, REFRESH_TOKEN_COOKIE]) {
    jar.delete(name)
  }
}

function parseUser(raw: string | undefined): SessionUser | null {
  try {
    const user = JSON.parse(raw ?? "")
    return typeof user?.name === "string" && isRole(user.role) ? user : null
  } catch {
    return null
  }
}

export async function getSessionUser(): Promise<SessionUser> {
  const user = parseUser((await cookies()).get(USER_COOKIE)?.value)
  if (!user) redirect("/login")
  return user
}
