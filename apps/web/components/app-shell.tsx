"use client"

import { useRef } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { IconMenu2 } from "@tabler/icons-react"

import { cn } from "@workspace/ui/lib/utils"

import {
  NAV_ITEMS,
  ROLE_BADGES,
  STAFF_ROUTES,
  TAB_BAR_ROUTES,
  navItemsFor,
  type NavItem,
} from "@/lib/roles"
import type { SessionUser } from "@/lib/session"

type AppShellProps = {
  user: SessionUser
  logOut: () => Promise<void>
  children: React.ReactNode
}

export function AppShell({ user, logOut, children }: AppShellProps) {
  const pathname = usePathname()
  const drawerRef = useRef<HTMLDialogElement>(null)
  const items = navItemsFor(user.role)
  const tabItems = items.filter((item) => TAB_BAR_ROUTES.includes(item.href))
  const title = NAV_ITEMS.find((item) => item.href === pathname)?.label ?? ""

  const isStaff = user.role === "staff"
  const onStaffRoute = STAFF_ROUTES.includes(pathname)
  const staffOnDirectory = isStaff && pathname === "/directory"
  const showSidebar = !onStaffRoute
  const showTabBar = onStaffRoute || staffOnDirectory
  const closeDrawer = () => drawerRef.current?.close()

  return (
    <div className="flex min-h-svh bg-canvas">
      {showSidebar && (
        <aside className="sticky top-0 hidden h-svh w-60 shrink-0 border-r border-hairline bg-canvas lg:block">
          <SidebarNav items={items} pathname={pathname} />
        </aside>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-10 flex h-16 items-center gap-3 border-b border-hairline bg-canvas px-4 md:px-6">
          {!isStaff && (
            <button
              type="button"
              aria-label="Open menu"
              onClick={() => drawerRef.current?.showModal()}
              className={cn(
                "-ml-2 flex size-10 items-center justify-center rounded-md text-ink hover:bg-surface-card",
                showSidebar && "lg:hidden"
              )}
            >
              <IconMenu2 className="size-5" />
            </button>
          )}
          <h1 className="min-w-0 flex-1 truncate text-lg font-semibold text-ink">
            {title}
          </h1>
          <RoleBadge user={user} />
          <UserMenu user={user} logOut={logOut} />
        </header>

        <main
          className={cn(
            "flex-1 p-4 md:p-6",
            showTabBar && "pb-22 md:pb-22",
            staffOnDirectory && "lg:pb-6"
          )}
        >
          {children}
        </main>
      </div>

      {showTabBar && (
        <TabBar
          items={tabItems}
          pathname={pathname}
          className={staffOnDirectory ? "lg:hidden" : undefined}
        />
      )}

      {!isStaff && (
        <dialog
          ref={drawerRef}
          aria-label="Menu"
          onClick={(event) =>
            event.target === event.currentTarget && closeDrawer()
          }
          className="m-0 h-dvh max-h-none w-60 max-w-none border-r border-hairline bg-canvas backdrop:bg-ink/40"
        >
          <SidebarNav
            items={items}
            pathname={pathname}
            onNavigate={closeDrawer}
          />
        </dialog>
      )}
    </div>
  )
}

function SidebarNav({
  items,
  pathname,
  onNavigate,
}: {
  items: NavItem[]
  pathname: string
  onNavigate?: () => void
}) {
  return (
    <nav aria-label="Main" className="flex h-full flex-col gap-1 p-4">
      <p className="px-3 pb-4 text-base font-semibold text-ink">SimplyStaff</p>
      {items.map((item) => {
        const active = item.href === pathname
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex h-10 items-center gap-3 rounded-md px-3 text-sm font-medium text-body hover:text-ink",
              active && "bg-surface-card text-ink"
            )}
          >
            <item.icon className="size-5" />
            {item.label}
          </Link>
        )
      })}
    </nav>
  )
}

function TabBar({
  items,
  pathname,
  className,
}: {
  items: NavItem[]
  pathname: string
  className?: string
}) {
  return (
    <nav
      aria-label="Tabs"
      className={cn(
        "fixed inset-x-0 bottom-0 z-10 flex border-t border-hairline bg-canvas pb-[env(safe-area-inset-bottom)]",
        className
      )}
    >
      {items.map((item) => {
        const active = item.href === pathname
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex h-16 flex-1 flex-col items-center justify-center gap-1 text-xs font-medium",
              active ? "text-primary" : "text-muted-foreground"
            )}
          >
            <item.icon className="size-6" stroke={active ? 2.25 : 1.75} />
            {item.label}
          </Link>
        )
      })}
    </nav>
  )
}

function RoleBadge({ user }: { user: SessionUser }) {
  const badge = ROLE_BADGES[user.role]
  return (
    <span
      className={cn(
        "rounded-full px-2.5 py-1 text-xs font-semibold whitespace-nowrap text-ink",
        badge.className
      )}
    >
      {badge.label}
    </span>
  )
}

function UserMenu({
  user,
  logOut,
}: {
  user: SessionUser
  logOut: () => Promise<void>
}) {
  const initials = user.name
    .split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
  const hideMenu = (event: React.MouseEvent<HTMLElement>) =>
    event.currentTarget.closest<HTMLElement>("[popover]")?.hidePopover()

  return (
    <>
      <button
        type="button"
        popoverTarget="user-menu"
        aria-label={`Account menu for ${user.name}`}
        className="flex size-9 shrink-0 items-center justify-center rounded-full bg-surface-strong text-sm font-semibold text-ink"
      >
        {initials}
      </button>
      <div
        id="user-menu"
        popover="auto"
        className="fixed inset-auto top-16 right-4 m-0 w-56 rounded-md border border-hairline bg-canvas p-1 shadow-card"
      >
        <div className="px-3 py-2">
          <p className="truncate text-sm font-semibold text-ink">{user.name}</p>
          <p className="text-xs text-muted-foreground">
            {ROLE_BADGES[user.role].label}
          </p>
        </div>
        <Link
          href="/my-profile"
          onClick={hideMenu}
          className="flex h-9 items-center rounded-sm px-3 text-sm text-body hover:bg-surface-card"
        >
          My Profile
        </Link>
        <form action={logOut}>
          <button
            type="submit"
            className="flex h-9 w-full items-center rounded-sm px-3 text-sm text-body hover:bg-surface-card"
          >
            Log out
          </button>
        </form>
      </div>
    </>
  )
}
