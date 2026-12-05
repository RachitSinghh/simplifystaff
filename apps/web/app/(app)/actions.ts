"use server"

import { cookies } from "next/headers"
import { redirect } from "next/navigation"

import { DEMO_ROLE_COOKIE } from "@/lib/session"

export async function logOut() {
  ;(await cookies()).delete(DEMO_ROLE_COOKIE)
  redirect("/")
}
