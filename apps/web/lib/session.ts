import { cookies } from "next/headers"

import { isRole, type Role } from "@/lib/roles"

export type SessionUser = { name: string; role: Role }

export const DEMO_ROLE_COOKIE = "simplystaff_demo_role"

const DEMO_USERS: Record<Role, SessionUser> = {
  owner: { name: "Maria Garcia", role: "owner" },
  branch_manager: { name: "James Smith", role: "branch_manager" },
  shift_supervisor: { name: "Robert Martinez", role: "shift_supervisor" },
  staff: { name: "Michael Davis", role: "staff" },
}

export async function getSessionUser(): Promise<SessionUser> {
  const role = (await cookies()).get(DEMO_ROLE_COOKIE)?.value
  return DEMO_USERS[isRole(role) ? role : "owner"]
}
