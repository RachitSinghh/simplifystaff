import {
  IconAddressBook,
  IconBuildingStore,
  IconCalendarEvent,
  IconCalendarTime,
  IconChartBar,
  IconChartLine,
  IconClipboardCheck,
  IconClockHour4,
  IconHome,
  IconLayoutDashboard,
  IconTargetArrow,
  IconUser,
  IconUsers,
  IconUsersGroup,
  IconListCheck,
  type Icon,
} from "@tabler/icons-react"

export type Role = "owner" | "branch_manager" | "shift_supervisor" | "staff"

export type NavItem = {
  href: string
  label: string
  icon: Icon
  minRole: Role
}

const ROLE_RANK: Role[] = [
  "staff",
  "shift_supervisor",
  "branch_manager",
  "owner",
]

export const NAV_ITEMS: NavItem[] = [
  { href: "/home", label: "Home", icon: IconHome, minRole: "staff" },
  {
    href: "/my-shifts",
    label: "My Shifts",
    icon: IconCalendarEvent,
    minRole: "staff",
  },
  {
    href: "/my-profile",
    label: "My Profile",
    icon: IconUser,
    minRole: "staff",
  },
  {
    href: "/my-performance",
    label: "My Performance",
    icon: IconChartLine,
    minRole: "staff",
  },
  {
    href: "/directory",
    label: "Directory",
    icon: IconAddressBook,
    minRole: "staff",
  },
  {
    href: "/today",
    label: "Today's Shift",
    icon: IconClockHour4,
    minRole: "shift_supervisor",
  },
  {
    href: "/attendance",
    label: "Attendance",
    icon: IconClipboardCheck,
    minRole: "shift_supervisor",
  },
  {
    href: "/my-team",
    label: "My Team",
    icon: IconUsersGroup,
    minRole: "branch_manager",
  },
  {
    href: "/schedule",
    label: "Schedule",
    icon: IconCalendarTime,
    minRole: "branch_manager",
  },
  {
    href: "/targets",
    label: "Targets",
    icon: IconTargetArrow,
    minRole: "branch_manager",
  },
  {
    href: "/team-dashboard",
    label: "Team Dashboard",
    icon: IconLayoutDashboard,
    minRole: "branch_manager",
  },
  { href: "/people", label: "People", icon: IconUsers, minRole: "owner" },
  {
    href: "/locations",
    label: "Locations",
    icon: IconBuildingStore,
    minRole: "owner",
  },
  {
    href: "/kpi-library",
    label: "KPI Library",
    icon: IconListCheck,
    minRole: "owner",
  },
  { href: "/reports", label: "Reports", icon: IconChartBar, minRole: "owner" },
]

export const STAFF_ROUTES = [
  "/home",
  "/my-shifts",
  "/my-profile",
  "/my-performance",
]

export const TAB_BAR_ROUTES = [
  "/home",
  "/my-shifts",
  "/my-performance",
  "/directory",
]

export const ROLE_BADGES: Record<Role, { label: string; className: string }> = {
  owner: { label: "Owner", className: "bg-badge-violet/20" },
  branch_manager: { label: "Branch manager", className: "bg-brand-accent/20" },
  shift_supervisor: {
    label: "Shift supervisor",
    className: "bg-badge-orange/25",
  },
  staff: { label: "Staff", className: "bg-surface-strong" },
}

export function navItemsFor(role: Role) {
  return NAV_ITEMS.filter(
    (item) => ROLE_RANK.indexOf(role) >= ROLE_RANK.indexOf(item.minRole)
  )
}

export function isRole(value: string | undefined): value is Role {
  return ROLE_RANK.includes(value as Role)
}
