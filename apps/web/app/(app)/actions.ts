"use server"

import { redirect } from "next/navigation"

import { revokeSession } from "@/lib/auth"

export async function logOut() {
  await revokeSession()
  redirect("/login")
}
