import { AppShell } from "@/components/app-shell"
import { getSessionUser } from "@/lib/session"

import { logOut } from "./actions"

export default async function AppLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const user = await getSessionUser()
  return (
    <AppShell user={user} logOut={logOut}>
      {children}
    </AppShell>
  )
}
