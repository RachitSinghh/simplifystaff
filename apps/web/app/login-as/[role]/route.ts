import { cookies } from "next/headers"
import { notFound, redirect } from "next/navigation"

import { isRole } from "@/lib/roles"
import { DEMO_ROLE_COOKIE } from "@/lib/session"

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ role: string }> }
) {
  const { role } = await params
  if (process.env.NODE_ENV === "production" || !isRole(role)) notFound()
  ;(await cookies()).set(DEMO_ROLE_COOKIE, role)
  redirect("/")
}
